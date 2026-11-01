"""Academic Intelligence (Slice 5 del Command Center, `docs/COMMAND_CENTER.md`): solo lectura.

Dos preguntas que el dueño no podía contestar con el panel:

* ¿El motor acierta lo que cree? Calibración de BKT y del Elo alumno-pregunta contra las
  respuestas reales (`app.ml.offline_eval`, sin cambios de método): Brier, ECE, AUC y la tabla
  por tramos. Con menos de `CALIBRATION_MIN_RESPONSES` respuestas o `CALIBRATION_MIN_USERS`
  alumnos la cifra va marcada `enough=false` y el panel no la presenta como conclusión (ADR-60).
* ¿Qué preguntas se comportan distinto de lo esperado, y cambió al editar su texto? Por pregunta,
  acierto frente a `expected_p` medio, y el acierto por `question_version`, que se guarda desde
  `20260908_content_versioning` pero hasta hoy nadie leía.

Nada de aquí identifica a una persona: son agregados por pregunta o por tramo. Las respuestas
«no lo sé» (`declared_unknown`) se quedan fuera, igual que en `offline_eval`.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.ml import offline_eval
from app.models.content import Question
from app.models.session import Response, StudySession

# Por debajo de esto el acierto de una pregunta es ruido: con 10 respuestas, un 70 % de acierto
# es compatible con casi cualquier dificultad real. 30 es la regla habitual para una proporción
# aproximadamente normal, no un umbral calibrado con datos de Whetzy.
QUESTION_MIN_RESPONSES = 30
QUESTION_LIMIT = 50


def _evaluation(ev: offline_eval.Evaluation, pairs: list[tuple[float, bool]]) -> dict[str, Any]:
    return {
        "n": ev.n,
        "users": ev.users,
        "brier": ev.brier,
        "ece": ev.ece,
        "auc": ev.auc,
        "enough": ev.enough,
        "bins": offline_eval.reliability_table(pairs),
    }


async def calibration(db: AsyncSession) -> dict[str, Any]:
    bkt_pairs, bkt_users = await offline_eval.bkt_pairs_from_db(db)
    elo_pairs, elo_users = await offline_eval.elo_pairs_from_db(db)
    return {
        "min_responses": settings.CALIBRATION_MIN_RESPONSES,
        "min_users": settings.CALIBRATION_MIN_USERS,
        "bkt": _evaluation(offline_eval.evaluate(bkt_pairs, users=bkt_users), bkt_pairs),
        "elo": _evaluation(offline_eval.evaluate(elo_pairs, users=elo_users), elo_pairs),
    }


async def question_stats(db: AsyncSession) -> dict[str, Any]:
    """Las preguntas con más diferencia entre lo que se esperaba y lo que pasó."""
    correct_int = case((Response.correct.is_(True), 1), else_=0)
    rows = (
        await db.execute(
            select(
                Response.question_id,
                Response.question_version,
                func.count().label("n"),
                func.sum(correct_int).label("k"),
                func.sum(Response.expected_p).label("sum_expected"),
                func.count(Response.expected_p).label("n_expected"),
                func.avg(Response.response_time_ms).label("mean_time"),
            )
            .join(StudySession, StudySession.id == Response.session_id)
            .where(Response.declared_unknown.is_(False), StudySession.mode != "placement")
            .group_by(Response.question_id, Response.question_version)
        )
    ).all()

    per_q: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"n": 0, "k": 0, "sum_expected": 0.0, "n_expected": 0, "time_sum": 0.0, "versions": []}
    )
    for qid, version, n, k, sum_expected, n_expected, mean_time in rows:
        agg = per_q[qid]
        agg["n"] += n
        agg["k"] += int(k or 0)
        agg["sum_expected"] += float(sum_expected or 0.0)
        agg["n_expected"] += n_expected
        agg["time_sum"] += float(mean_time or 0.0) * n
        agg["versions"].append({"version": version, "n": n, "accuracy": round(int(k or 0) / n, 4)})

    eligible = {
        qid: a
        for qid, a in per_q.items()
        if a["n"] >= QUESTION_MIN_RESPONSES and a["n_expected"] >= QUESTION_MIN_RESPONSES
    }

    def gap(a: dict[str, Any]) -> float:
        return float(a["k"] / a["n"] - a["sum_expected"] / a["n_expected"])

    top = sorted(eligible.items(), key=lambda kv: abs(gap(kv[1])), reverse=True)[:QUESTION_LIMIT]
    meta = {}
    if top:
        for q in (
            await db.execute(
                select(Question.id, Question.skill_id, Question.content_version, Question.elo_rating, Question.elo_updates).where(
                    Question.id.in_([qid for qid, _ in top])
                )
            )
        ).all():
            meta[q[0]] = q

    return {
        "min_responses": QUESTION_MIN_RESPONSES,
        "questions_with_responses": len(per_q),
        "questions_eligible": len(eligible),
        # Preguntas con respuestas bajo más de una versión: el caso de «¿cambió al editarla?».
        "questions_multi_version": sum(1 for a in per_q.values() if len(a["versions"]) > 1),
        "questions": [
            {
                "question_id": qid,
                "skill_id": meta[qid][1] if qid in meta else None,
                "content_version": meta[qid][2] if qid in meta else None,
                "elo_rating": round(float(meta[qid][3]), 1) if qid in meta else None,
                "elo_updates": meta[qid][4] if qid in meta else None,
                "n": a["n"],
                "accuracy": round(a["k"] / a["n"], 4),
                "expected": round(a["sum_expected"] / a["n_expected"], 4),
                "gap": round(gap(a), 4),
                "mean_time_ms": round(a["time_sum"] / a["n"]),
                "versions": sorted(a["versions"], key=lambda v: v["version"]),
            }
            for qid, a in top
        ],
    }
