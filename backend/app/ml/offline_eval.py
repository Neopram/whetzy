"""Evaluación del motor fuera de línea (51.5): lo que creía frente a lo que pasó.

Toma pares (probabilidad de acierto que daba el motor antes de la respuesta,
acierto real) y devuelve AUC, ECE y Brier. La traza del simulador usa parámetros
sintéticos explícitos. El camino histórico de `responses` es aproximado: la
tabla no conserva los parámetros BKT efectivos ni el `p_guess` por pregunta
que se usaron al responder, por lo que no representa exactamente producción.

Una cifra con pocos datos no dice nada: `enough` solo es verdadero con
`CALIBRATION_MIN_RESPONSES` respuestas de `CALIBRATION_MIN_USERS` alumnos
(H.10). Hasta entonces la interfaz no enseña porcentajes del modelo (ADR-60).
"""

from __future__ import annotations

import statistics
import uuid
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.content import Question
from app.models.session import Response, StudySession
from app.services.engine.bkt import BKTModel, SkillParams, SkillState

ECE_BINS = 10


@dataclass(frozen=True)
class Evaluation:
    n: int
    users: int
    auc: float | None
    ece: float | None
    brier: float | None
    enough: bool


def _check_probabilities(pairs: list[tuple[float, bool]]) -> None:
    """Una p fuera de [0, 1] o NaN es un fallo de quien la calculó: mejor
    pararse que dar una cifra. Con NaN, `auc` no terminaba (§7 de 51.5) y
    `ece` metía una p negativa en el último tramo."""
    bad = next((p for p, _ in pairs if not 0.0 <= p <= 1.0), None)
    if bad is not None:
        raise ValueError(f"probabilidad fuera de [0, 1]: {bad!r}")


def ece(pairs: list[tuple[float, bool]], bins: int = ECE_BINS) -> float | None:
    """Error de calibración esperado: la distancia media, pesada por tramo,
    entre lo que se predijo y la frecuencia real de aciertos."""
    _check_probabilities(pairs)
    buckets: list[list[tuple[float, bool]]] = [[] for _ in range(bins)]
    for p, c in pairs:
        buckets[min(bins - 1, int(p * bins))].append((p, c))
    total = sum(len(b) for b in buckets)
    if not total:
        return None
    err = sum(
        len(b) / total * abs(statistics.fmean(p for p, _ in b) - statistics.fmean(c for _, c in b))
        for b in buckets
        if b
    )
    return round(err, 4)


def reliability_table(pairs: list[tuple[float, bool]], bins: int = ECE_BINS) -> list[dict[str, float | int]]:
    """Lo que `ece` resume en un número, tramo a tramo: cuántas respuestas hay, lo que
    se predijo de media y la frecuencia real. Mismo reparto en tramos que `ece`; un tramo
    sin respuestas no sale. Con pocas respuestas por tramo la fila es ruido: quien la
    muestre debe decir `n`."""
    _check_probabilities(pairs)
    buckets: list[list[tuple[float, bool]]] = [[] for _ in range(bins)]
    for p, c in pairs:
        buckets[min(bins - 1, int(p * bins))].append((p, c))
    return [
        {
            "lo": round(i / bins, 2),
            "hi": round((i + 1) / bins, 2),
            "n": len(b),
            "predicted": round(statistics.fmean(p for p, _ in b), 4),
            "observed": round(statistics.fmean(c for _, c in b), 4),
        }
        for i, b in enumerate(buckets)
        if b
    ]


def auc(pairs: list[tuple[float, bool]]) -> float | None:
    """Área bajo la curva ROC (Mann-Whitney, empates a medias). None si solo
    hay aciertos o solo fallos: entonces no hay nada que ordenar."""
    _check_probabilities(pairs)
    ranked = sorted(pairs, key=lambda x: x[0])
    pos = sum(1 for _, c in ranked if c)
    neg = len(ranked) - pos
    if not pos or not neg:
        return None
    rank_sum = 0.0
    i = 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and ranked[j][0] == ranked[i][0]:
            j += 1
        mid = (i + 1 + j) / 2  # rango medio (1-based) de los empatados
        rank_sum += mid * sum(1 for _, c in ranked[i:j] if c)
        i = j
    return round((rank_sum - pos * (pos + 1) / 2) / (pos * neg), 4)


def evaluate(pairs: Iterable[tuple[float, bool]], users: int) -> Evaluation:
    data = list(pairs)
    brier = round(statistics.fmean((p - c) ** 2 for p, c in data), 4) if data else None
    return Evaluation(
        n=len(data),
        users=users,
        auc=auc(data),
        ece=ece(data),
        brier=brier,
        enough=len(data) >= settings.CALIBRATION_MIN_RESPONSES and users >= settings.CALIBRATION_MIN_USERS,
    )


def bkt_prediction(
    skill_id: str,
    p_known_before: float,
    params: SkillParams | None = None,
    p_guess: float | None = None,
) -> float:
    """Predict BKT correctness with explicit skill params and per-item guessing.

    Omitting params/p_guess retains legacy defaults for synthetic traces only.
    Database rows currently lack an immutable parameter snapshot, so the
    historical DB evaluator below is approximate and must not be used as an
    exact production-calibration baseline.
    """
    model = BKTModel()
    if params is not None:
        model.set_params(skill_id, params)
    return model.predict_correct(
        SkillState(skill_id=skill_id, p_known=p_known_before),
        p_guess=p_guess,
    )


async def bkt_pairs_from_db(db: AsyncSession) -> tuple[list[tuple[float, bool]], int]:
    """(predicción BKT aproximada, acierto real) y cuántos alumnos las dieron.
    La fila histórica no conserva parámetros/versiones ni p_guess efectivos;
    este camino usa defaults y NO es baseline exacto de producción."""
    rows = (
        await db.execute(
            select(Question.skill_id, Response.p_known_before, Response.correct, StudySession.user_id)
            .join(Response, Response.question_id == Question.id)
            .join(StudySession, StudySession.id == Response.session_id)
            .where(
                Response.p_known_before.is_not(None),
                Response.declared_unknown.is_(False),
                StudySession.mode != "placement",
            )
        )
    ).all()
    users: set[uuid.UUID] = {r[3] for r in rows}
    pairs = [(bkt_prediction(r[0], r[1]), bool(r[2])) for r in rows if r[1] is not None]
    return pairs, len(users)


async def evaluate_bkt_from_db(db: AsyncSession) -> Evaluation:
    """Evaluación histórica aproximada; no equivale al BKT productivo versionado."""
    pairs, users = await bkt_pairs_from_db(db)
    return evaluate(pairs, users=users)


async def elo_pairs_from_db(db: AsyncSession) -> tuple[list[tuple[float, bool]], int]:
    """(`expected_p` del Elo alumno-pregunta que se guardó con la respuesta, acierto real).
    Es otra predicción que la de BKT: la del ajuste de dificultad, no la del dominio."""
    rows = (
        await db.execute(
            select(Response.expected_p, Response.correct, StudySession.user_id)
            .join(StudySession, StudySession.id == Response.session_id)
            .where(
                Response.expected_p.is_not(None),
                Response.declared_unknown.is_(False),
                StudySession.mode != "placement",
            )
        )
    ).all()
    users: set[uuid.UUID] = {r[2] for r in rows}
    return [(float(r[0]), bool(r[1])) for r in rows if r[0] is not None], len(users)
