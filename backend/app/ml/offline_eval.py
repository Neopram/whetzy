"""Evaluación del motor fuera de línea (51.5): lo que creía frente a lo que pasó.

Toma pares (probabilidad de acierto que daba el motor antes de la respuesta,
acierto real) y devuelve AUC, ECE y Brier. La traza del simulador usa parámetros
sintéticos explícitos. El camino de respuestas reales usa únicamente snapshots
inmutables con parámetros efectivos y override de guessing; las filas legacy sin
esa evidencia se excluyen y nunca se reconstruyen con defaults actuales.

Una cifra con pocos datos no dice nada: `enough` solo es verdadero con
`CALIBRATION_MIN_RESPONSES` respuestas de `CALIBRATION_MIN_USERS` alumnos
(H.10). Hasta entonces la interfaz no enseña porcentajes del modelo (ADR-60).
"""

from __future__ import annotations

import math
import statistics
import uuid
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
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


def _check_bins(bins: int) -> None:
    """Reject invalid bucket counts before allocating or dividing by them."""
    if isinstance(bins, bool) or not isinstance(bins, int) or bins < 1:
        raise ValueError("bins must be a positive integer")


def _check_probabilities(pairs: list[tuple[float, bool]]) -> None:
    """Reject malformed predictions and outcomes instead of reporting metrics."""
    for probability, observed in pairs:
        if isinstance(probability, bool) or not isinstance(probability, (int, float)):
            raise ValueError(f"probabilidad no numérica: {probability!r}")
        try:
            numeric_probability = float(probability)
        except (OverflowError, ValueError):
            raise ValueError(f"probabilidad fuera de [0, 1]: {probability!r}") from None
        if not math.isfinite(numeric_probability) or not 0.0 <= numeric_probability <= 1.0:
            raise ValueError(f"probabilidad fuera de [0, 1]: {probability!r}")
        if not isinstance(observed, bool):
            raise ValueError(f"resultado observado debe ser booleano: {observed!r}")


def ece(pairs: list[tuple[float, bool]], bins: int = ECE_BINS) -> float | None:
    """Error de calibración esperado: la distancia media, pesada por tramo,
    entre lo que se predijo y la frecuencia real de aciertos."""
    _check_bins(bins)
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
    _check_bins(bins)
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
    _check_probabilities(data)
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
    Database evaluation uses the immutable per-response snapshot and never
    substitutes current defaults for historical production parameters.
    """
    model = BKTModel()
    if params is not None:
        model.set_params(skill_id, params)
    return model.predict_correct(
        SkillState(skill_id=skill_id, p_known=p_known_before),
        p_guess=p_guess,
    )


def _bkt_pair_from_snapshot(
    snapshot: object,
    response_correct: object,
    response_p_known_before: object,
    response_question_id: object,
) -> tuple[float, bool] | None:
    """Return the exact pre-answer BKT prediction when its immutable event is valid.

    Legacy rows are deliberately excluded: they cannot be reconstructed with
    current defaults without misrepresenting the production model.
    """
    if not isinstance(snapshot, dict):
        return None
    snapshot_version = snapshot.get("snapshot_version")
    if (
        isinstance(snapshot_version, bool)
        or not isinstance(snapshot_version, int)
        or snapshot_version != 1
    ):
        return None
    if snapshot.get("declared_unknown") is not False or not isinstance(response_correct, bool):
        return None
    outcome = snapshot.get("outcome")
    bkt_data = snapshot.get("bkt")
    if (
        not isinstance(outcome, dict)
        or outcome.get("correct") is not response_correct
        or not isinstance(bkt_data, dict)
        or bkt_data.get("version") != "bkt-hmm-v1"
    ):
        return None
    source = snapshot.get("source")
    if source != "practice" or snapshot.get("calibration_eligible") is not True:
        return None
    assistance_context = snapshot.get("assistance_context")
    if (
        not isinstance(assistance_context, dict)
        or set(assistance_context) != {"hints_used", "tutor_used", "solution_seen"}
        or any(value is not False for value in assistance_context.values())
    ):
        return None
    question = snapshot.get("question")
    if (
        not isinstance(question, dict)
        or question.get("id") != str(response_question_id)
        or not isinstance(question.get("skill_id"), str)
        or not question["skill_id"]
    ):
        return None
    params_data = bkt_data.get("params")
    expected_keys = {
        "p_l0", "p_t", "p_g", "p_s", "p_dk_known", "p_dk_unknown"
    }
    if not isinstance(params_data, dict) or set(params_data) != expected_keys:
        return None
    p_known = bkt_data.get("p_known_before")
    if (
        isinstance(p_known, bool)
        or not isinstance(p_known, (int, float))
        or not math.isfinite(float(p_known))
        or not 0.0 <= float(p_known) <= 1.0
        or isinstance(response_p_known_before, bool)
        or not isinstance(response_p_known_before, (int, float))
        or not math.isfinite(float(response_p_known_before))
        or not math.isclose(float(p_known), float(response_p_known_before), rel_tol=1e-9, abs_tol=1e-9)
    ):
        return None
    p_guess = bkt_data.get("p_guess_override")
    if p_guess is not None and (
        isinstance(p_guess, bool)
        or not isinstance(p_guess, (int, float))
        or not math.isfinite(float(p_guess))
        or not 0.0 <= float(p_guess) <= 1.0
    ):
        return None
    try:
        params = SkillParams(**params_data)
        probability = bkt_prediction(
            "snapshot",
            float(p_known),
            params=params,
            p_guess=None if p_guess is None else float(p_guess),
        )
    except (TypeError, ValueError):
        return None
    if not math.isfinite(probability) or not 0.0 <= probability <= 1.0:
        return None
    if not isinstance(response_correct, bool):
        return None
    return probability, response_correct


async def bkt_pairs_from_db(db: AsyncSession) -> tuple[list[tuple[float, bool]], int]:
    """Exact BKT predictions from frozen transition snapshots only.

    Legacy rows without the effective parameters and per-item guess override
    are excluded rather than evaluated with today's defaults. The returned
    sample size therefore measures replayable evidence, not all historical
    responses.
    """
    rows = (
        await db.execute(
            select(
                Response.engine_transition_snapshot,
                Response.correct,
                Response.p_known_before,
                Response.question_id,
                StudySession.user_id,
                StudySession.assistance_audit_version,
            )
            .join(StudySession, StudySession.id == Response.session_id)
            .where(
                Response.engine_transition_snapshot.is_not(None),
                Response.declared_unknown.is_(False),
                StudySession.mode != "placement",
                StudySession.assistance_audit_version == 1,
            )
            .order_by(Response.created_at, Response.id)
        )
    ).all()
    pairs: list[tuple[float, bool]] = []
    users: set[uuid.UUID] = set()
    for snapshot, correct, p_known_before, question_id, user_id, assistance_audit_version in rows:
        if assistance_audit_version != 1:
            continue
        pair = _bkt_pair_from_snapshot(
            snapshot,
            correct,
            p_known_before,
            question_id,
        )
        if pair is None:
            continue
        pairs.append(pair)
        users.add(user_id)
    return pairs, len(users)


async def evaluate_bkt_from_db(db: AsyncSession) -> Evaluation:
    """Evaluate exact, snapshot-backed BKT predictions; legacy rows are excluded."""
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
