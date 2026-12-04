"""Computer-Adaptive Testing (CAT) placement flow.

Because HTTP is stateless, the `PlacementEngine`/`PlacementState` from
`app.services.engine.placement` are rebuilt on every request from the
`Response` rows already persisted for the placement `StudySession`. This
keeps the engine module itself pure/stateless while the API stays
horizontally scalable (no in-memory session affinity required).
"""

from __future__ import annotations

import math
import secrets
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.content import Module, Question, Skill, Track
from app.models.session import Response, StudySession
from app.models.user import User, UserSkillState
from app.schemas.content import QuestionPublic
from app.schemas.placement import (
    ModuleSkipRecommendation,
    PlacementAnswerResponse,
    PlacementResultResponse,
    PlacementStartResponse,
)
from app.services.engine import IRTItem, PlacementEngine, PlacementState
from app.services.engine.placement_replay import cat_rng_index
from app.services.timed_exam_snapshots import build_question_snapshot

ELO_TO_LOGIT_SCALE = 400.0 / 2.302585093  # 400 / ln(10), matches Elo<->IRT equivalence

# Frozen per delivered item so historical EAP replay never inherits future defaults.
PLACEMENT_REPLAY_VERSION = "cat-eap-grid-v1"
PLACEMENT_ENGINE_CONFIG = {
    "min_questions": 20,
    "max_questions": 50,
    "se_threshold": 0.30,
    "skip_threshold": 0.70,
    "skip_min_questions": 8,
}


def _placement_replay_metadata() -> dict[str, Any]:
    return {"version": PLACEMENT_REPLAY_VERSION, "config": dict(PLACEMENT_ENGINE_CONFIG)}


def _now() -> datetime:
    return datetime.now(UTC)


def _elo_to_irt_difficulty(elo_rating: float) -> float:
    return (elo_rating - 1500.0) / ELO_TO_LOGIT_SCALE


#: Tipos que se responden eligiendo una opcion, que es el unico canal que
#: tiene `PlacementAnswerRequest` (`selected_index`). El pool los incluia
#: todos, asi que una sesion podia servir un `sql_exec` sin opciones: el
#: alumno se quedaba sin forma de contestar y la prueba no avanzaba.
#: `multiple_choice` esta aqui porque el banco usa ese nombre en 1.015
#: preguntas ademas de `mcq`; dejarlo fuera vaciaba el pool de los tracks de
#: certificacion enteros.
_TIPOS_RESPONDIBLES = ("mcq", "multiple_choice", "true_false", "code_output")


#: 43.3 (ADR-65 D3): 20 preguntas exactas. Las 15 primeras van estratificadas,
#: 5 por banda y en orden (básica, intermedia, avanzada), repartidas por
#: módulos; las 5 últimas son adaptativas en la banda frontera.
PLACEMENT_LENGTH = 20
PER_BAND = 5
BANDS = ("basic", "intermediate", "advanced")
_STRATIFIED = PER_BAND * len(BANDS)
_TIER_BAND = {"easy": "basic", "medium": "intermediate", "hard": "advanced", "expert": "advanced"}
#: Una banda «se supera» con 3 de 5 o más.
_BAND_PASS = 0.6


@dataclass(frozen=True)
class PoolItem:
    item: IRTItem
    band: str
    module_id: str


async def _track_pool(
    db: AsyncSession, track_id: str, *, include_historical: bool = False
) -> list[PoolItem]:
    """Preguntas respondibles del track con su banda y su módulo.

    La banda es el `difficulty_tier` si el track tiene preguntas de las tres
    bandas, al menos `PER_BAND` de cada una. Si no, es el tercio del módulo
    dentro del track: 16 tracks del banco no traen tier y el loader les pone
    «medium» a todas, así que el tier no distingue nada.

    By default this is the selectable pool: active tracks, active questions,
    non-reserved items with an answer index. include_historical=True builds
    the wider replay lookup so a retired/reserved item already answered is not
    silently dropped from a placement session's reconstructed state.
    """
    query = (
        select(Question, Module.id, Module.order)
        .join(Skill, Skill.id == Question.skill_id)
        .join(Module, Module.id == Skill.module_id)
        .join(Track, Track.id == Module.track_id)
        .where(Module.track_id == track_id)
    )
    if not include_historical:
        query = query.where(
            Track.is_active.is_(True),
            Question.is_active.is_(True),
            Question.type.in_(_TIPOS_RESPONDIBLES),
            Question.correct_index.is_not(None),
            Question.pool != "simulacro",
        )
    result = await db.execute(query)
    rows = result.all()
    module_order = sorted({(order, mid) for _, mid, order in rows})
    third = {mid: BANDS[i * len(BANDS) // len(module_order)] for i, (_, mid) in enumerate(module_order)}
    tier_counts = Counter(_TIER_BAND.get(q.difficulty_tier, "intermediate") for q, _, _ in rows)
    by_tier = all(tier_counts[b] >= PER_BAND for b in BANDS)
    return [
        PoolItem(
            item=IRTItem(
                item_id=q.id,
                difficulty=_elo_to_irt_difficulty(q.elo_rating),
                discrimination=q.discrimination,
                guessing=q.guessing,
                skill_ids=[q.skill_id],
            ),
            band=_TIER_BAND.get(q.difficulty_tier, "intermediate") if by_tier else third[mid],
            module_id=mid,
        )
        for q, mid, _ in rows
    ]


async def _track_item_pool(
    db: AsyncSession, track_id: str, *, include_historical: bool = False
) -> list[IRTItem]:
    return [
        p.item
        for p in await _track_pool(db, track_id, include_historical=include_historical)
    ]


def _frontier_band(pool: dict[str, PoolItem], responses: list[tuple[str, bool]]) -> str:
    """La primera banda que no se supera en las estratificadas; si se superan
    todas, la avanzada."""
    for band in BANDS:
        seen = [ok for qid, ok in responses[:_STRATIFIED] if qid in pool and pool[qid].band == band]
        if seen and sum(seen) / len(seen) < _BAND_PASS:
            return band
    return BANDS[-1]


def _by_band_distance(available: list[PoolItem], band: str) -> list[PoolItem]:
    """Las disponibles de la banda pedida o, si no queda ninguna, de la más cercana."""
    target = BANDS.index(band)
    for distance in range(len(BANDS)):
        near = [p for p in available if abs(BANDS.index(p.band) - target) == distance]
        if near:
            return near
    return []


def _next_item(
    pool: list[PoolItem],
    engine: PlacementEngine,
    state: PlacementState,
    *,
    history_pool: list[PoolItem] | None = None,
    selection_trace: dict[str, Any] | None = None,
) -> IRTItem | None:
    n = len(state.responses)
    available = sorted(
        (p for p in pool if p.item.item_id not in state.administered_ids),
        key=lambda p: p.item.item_id,
    )
    if n >= PLACEMENT_LENGTH or not available:
        return None

    by_id = {p.item.item_id: p for p in (history_pool or pool)}
    used = Counter(by_id[qid].module_id for qid, _ in state.responses if qid in by_id)
    item_data = lambda p: {
        "item_id": p.item.item_id,
        "band": p.band,
        "module_id": p.module_id,
        "difficulty": p.item.difficulty,
        "discrimination": p.item.discrimination,
        "guessing": p.item.guessing,
        "skill_ids": list(p.item.skill_ids),
    }
    frontier_evidence = [
        {
            "question_id": question_id,
            "band": by_id[question_id].band if question_id in by_id else None,
            "correct": correct,
        }
        for question_id, correct in state.responses[:_STRATIFIED]
    ]
    decision: dict[str, Any] = {
        "version": "cat-selection-v1",
        "rng_algorithm": "sha256-rejection-v1",
        "step": n + 1,
        "engine_config": dict(PLACEMENT_ENGINE_CONFIG),
        "module_usage": dict(sorted(used.items())),
        "administered_ids": sorted(state.administered_ids),
        "available_band_counts": dict(sorted(Counter(item.band for item in available).items())),
        "ability_estimate_before": state.ability_estimate,
        "frontier_evidence": frontier_evidence,
    }

    if n < _STRATIFIED:
        requested_band = BANDS[n // PER_BAND]
        candidates = _by_band_distance(available, requested_band)
        decision["available"] = [item_data(p) for p in candidates]
        fewest = min(used[p.module_id] for p in candidates)
        candidates = [p for p in candidates if used[p.module_id] == fewest]
        seed = secrets.randbits(128)
        chosen_index = cat_rng_index(seed, len(candidates))
        chosen = candidates[chosen_index]
        decision.update({
            "policy": "stratified-module-balance",
            "requested_band": requested_band,
            "minimum_module_usage": fewest,
            "candidates": [p.item.item_id for p in candidates],
            "rng_seed": seed,
            "chosen_index": chosen_index,
            "selected_item_id": chosen.item.item_id,
        })
    else:
        requested_band = _frontier_band(by_id, state.responses)
        candidates = _by_band_distance(available, requested_band)
        decision["available"] = [item_data(p) for p in candidates]
        scored = [
            (engine.fisher_information(state.ability_estimate, p.item), p)
            for p in candidates
        ]
        best_score = max(score for score, _ in scored)
        best = [p for score, p in scored if math.isclose(score, best_score, rel_tol=1e-14, abs_tol=1e-14)]
        chosen = best[0]
        decision.update({
            "policy": "fisher-information",
            "requested_band": requested_band,
            "candidate_scores": [
                {"item_id": p.item.item_id, "fisher_information": score}
                for score, p in scored
            ],
            "selected_item_id": chosen.item.item_id,
        })

    if selection_trace is not None:
        selection_trace.clear()
        selection_trace.update(decision)
    return chosen.item


async def _questions_by_id(db: AsyncSession, question_ids: list[str]) -> dict[str, Question]:
    if not question_ids:
        return {}
    result = await db.execute(select(Question).where(Question.id.in_(question_ids)))
    return {q.id: q for q in result.scalars().all()}


async def _session_history_pool(
    db: AsyncSession, track_id: str, session_id: uuid.UUID
) -> list[PoolItem]:
    """Current historical pool with delivered items replaced by their frozen CAT parameters."""
    by_id = {
        item.item.item_id: item
        for item in await _track_pool(db, track_id, include_historical=True)
    }
    responses = (
        await db.scalars(
            select(Response).where(Response.session_id == session_id).order_by(Response.selection_policy, Response.created_at, Response.id)
        )
    ).all()
    for response in responses:
        snapshot = response.question_snapshot
        if not snapshot or snapshot.get("snapshot_version") != 1:
            continue
        evidence = snapshot["evidence"]
        placement = snapshot.get("placement") or {}
        if not evidence.get("module_id") or not placement.get("band"):
            continue
        frozen_item = IRTItem(
            item_id=response.question_id,
            difficulty=_elo_to_irt_difficulty(evidence["elo_rating"]),
            discrimination=evidence["discrimination"],
            guessing=evidence["guessing"],
            skill_ids=[evidence["skill_id"]],
        )
        by_id[response.question_id] = PoolItem(
            item=frozen_item,
            band=placement["band"],
            module_id=evidence["module_id"],
        )
    return list(by_id.values())


async def _rebuild_state(
    db: AsyncSession, engine: PlacementEngine, session_id: uuid.UUID
) -> PlacementState:
    """Replay all persisted responses for this placement session through the
    engine to reconstruct ability_estimate/ability_se/skill_estimates."""
    result = await db.execute(
        select(Response).where(Response.session_id == session_id).order_by(
            Response.selection_policy, Response.created_at, Response.id
        )
    )
    responses = result.scalars().all()

    state = PlacementState()
    for resp in responses:
        item = engine.items.get(resp.question_id)
        if item is None:
            continue
        engine.update_ability(state, item, resp.correct)
    return state


async def _get_track_or_404(db: AsyncSession, track_id: str) -> Track:
    result = await db.execute(select(Track).where(Track.id == track_id))
    track = result.scalar_one_or_none()
    if track is None or not track.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Track not found")
    return track


async def _get_session_or_404(
    db: AsyncSession, user: User, session_id: uuid.UUID, *, lock: bool = False
) -> StudySession:
    query = select(StudySession).where(
        StudySession.id == session_id,
        StudySession.user_id == user.id,
        StudySession.mode == "placement",
    )
    if lock:
        query = query.with_for_update()
    result = await db.execute(query)
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Placement session not found")
    return session


async def _session_track_id(db: AsyncSession, session: StudySession) -> str | None:
    # New placement sessions persist their requested scope. The response join
    # remains a compatibility fallback for sessions created before this field
    # was populated.
    if session.track_id is not None:
        return session.track_id
    result = await db.execute(
        select(Module.track_id)
        .join(Skill, Skill.module_id == Module.id)
        .join(Question, Question.skill_id == Skill.id)
        .join(Response, Response.question_id == Question.id)
        .where(Response.session_id == session.id)
        .limit(1)
    )
    row = result.first()
    return row[0] if row else None


async def start_placement(db: AsyncSession, user: User, track_id: str) -> PlacementStartResponse:
    await _get_track_or_404(db, track_id)

    session = StudySession(user_id=user.id, mode="placement", track_id=track_id)
    db.add(session)
    await db.flush()

    pool = await _track_pool(db, track_id)
    if not pool:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Track {track_id} has no questions that can be answered by choosing "
            f"an option, so no placement test can be built from it",
        )
    # Un pool mas corto que `min_questions` NO es un error: el motor se queda
    # sin items, da la prueba por terminada y lo refleja en `reliability`. La
    # interfaz enseña esa fiabilidad; inventarse aqui un minimo rechazaba
    # sesiones que funcionan.

    engine = PlacementEngine(items=[p.item for p in pool])
    state = PlacementState()
    first_selection: dict[str, Any] = {}
    first_item = _next_item(pool, engine, state, selection_trace=first_selection)

    question_public = None
    if first_item:
        questions = await _questions_by_id(db, [first_item.item_id])
        q = questions.get(first_item.item_id)
        if q:
            question_public = QuestionPublic.model_validate(q)

    first_pool_item = next(
        (p for p in pool if first_item is not None and p.item.item_id == first_item.item_id),
        None,
    )
    session.current_question_id = question_public.id if question_public else None
    session.current_question_snapshot = (
        await build_question_snapshot(db, question_public.id) if question_public else None
    )
    if session.current_question_snapshot is not None:
        question_public = QuestionPublic.model_validate(session.current_question_snapshot["public"])
    if session.current_question_snapshot is not None and first_pool_item is not None:
        session.current_question_snapshot["placement"] = {
            "band": first_pool_item.band,
            "module_id": first_pool_item.module_id,
            "replay": _placement_replay_metadata(),
            "selection": first_selection,
        }
    await db.commit()

    return PlacementStartResponse(
        session_id=session.id,
        track_id=track_id,
        question=question_public,
        questions_answered=0,
    )


#: 43.3 (ADR-65 D4): siembra por módulo, no por pregunta suelta. Un módulo con
#: al menos `MODULE_STRONG_MIN` preguntas y `MODULE_STRONG_ACCURACY` de acierto
#: deja todas sus skills en `SEED_STRONG`: practicables, no «dominadas». El
#: resto se encoge hacia el prior con `SEED_SHRINK` respuestas ficticias.
MODULE_STRONG_ACCURACY = 0.70
MODULE_STRONG_MIN = 2
SEED_STRONG = 0.60
SEED_PRIOR = 0.10
SEED_SHRINK = 2


def _module_seed(correct: int, total: int) -> float:
    if total >= MODULE_STRONG_MIN and correct / total >= MODULE_STRONG_ACCURACY:
        return SEED_STRONG
    return min((correct + SEED_SHRINK * SEED_PRIOR) / (total + SEED_SHRINK), SEED_STRONG)


def _is_strong(correct: int, total: int) -> bool:
    return _module_seed(correct, total) == SEED_STRONG and total >= MODULE_STRONG_MIN


async def _seed_by_module(
    db: AsyncSession,
    user_id: uuid.UUID,
    modules: dict[str, list[str]],
    answers: dict[str, tuple[int, int]],
) -> None:
    """Siembra `p_known` de todas las skills de cada módulo con preguntas en la prueba.

    `modules` va de módulo a sus skills; `answers`, de skill a (aciertos, total)
    en la prueba. Un módulo sin preguntas no se toca. Una skill con historial
    se queda con el mayor de los dos valores (D-18): la prueba añade evidencia,
    nunca borra dominio ganado. Los intentos solo suman en las skills que
    salieron. La prueba no marca lecciones como vistas.
    """
    all_skills = [sid for skills in modules.values() for sid in skills]
    if not all_skills:
        return
    existing = {
        row.skill_id: row
        for row in (
            await db.scalars(
                select(UserSkillState).where(
                    UserSkillState.user_id == user_id,
                    UserSkillState.skill_id.in_(all_skills),
                )
            )
        ).all()
    }
    for skills in modules.values():
        correct = sum(answers.get(sid, (0, 0))[0] for sid in skills)
        total = sum(answers.get(sid, (0, 0))[1] for sid in skills)
        if total == 0:
            continue
        new_p = _module_seed(correct, total)
        for sid in skills:
            ok, n = answers.get(sid, (0, 0))
            row = existing.get(sid)
            if row is None:
                db.add(
                    UserSkillState(
                        user_id=user_id, skill_id=sid, p_known=new_p,
                        attempts=n, correct_count=ok,
                    )
                )
                continue
            # D-18 (dueño, 2026-10-12): una fila sin intentos es solo el prior,
            # ahí manda la prueba; con historial, nunca baja.
            row.p_known = max(row.p_known, new_p) if row.attempts > 0 else new_p
            row.attempts += n
            row.correct_count += ok


async def strong_module_ids(db: AsyncSession, user_id: uuid.UUID) -> set[str]:
    """Módulos que empezaron con ventaja en alguna prueba de nivel terminada del
    usuario (`_is_strong`, la misma regla que la siembra). H.60: desbloquean la
    práctica de sus skills sin marcar lecciones vistas."""
    rows = await db.execute(
        select(StudySession.id, Response.correct, Response.question_snapshot)
        .join(Response, Response.session_id == StudySession.id)
        .where(
            StudySession.user_id == user_id,
            StudySession.mode == "placement",
            StudySession.ended_at.is_not(None),
        )
    )
    tally: dict[tuple[uuid.UUID, str], list[int]] = {}
    for session_id, correct, snapshot in rows.all():
        if not snapshot or snapshot.get("snapshot_version") != 1:
            continue
        evidence = snapshot.get("evidence") or {}
        module_id = evidence.get("module_id")
        if not module_id:
            continue
        counts = tally.setdefault((session_id, str(module_id)), [0, 0])
        counts[0] += 1 if correct else 0
        counts[1] += 1
    return {module_id for (_, module_id), (ok, n) in tally.items() if _is_strong(ok, n)}


async def _track_modules(db: AsyncSession, track_id: str) -> list[Module]:
    result = await db.execute(
        select(Module)
        .options(selectinload(Module.skills))
        .where(Module.track_id == track_id)
        .order_by(Module.order)
    )
    return list(result.scalars().all())


async def answer_placement(
    db: AsyncSession,
    user: User,
    session_id: uuid.UUID,
    question_id: str,
    selected_index: int | None,
    response_time_ms: int,
) -> PlacementAnswerResponse:
    session = await _get_session_or_404(db, user, session_id, lock=True)
    track_id = await _session_track_id(db, session)

    # Accept only the item this placement session most recently delivered.
    # This prevents clients from injecting out-of-track/reserved questions or
    # replaying an already-consumed item through the answer endpoint.
    if session.current_question_id != question_id:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "question_id is not the one this placement session served (or it was already answered)",
        )

    snapshot = session.current_question_snapshot
    if (
        not snapshot
        or snapshot.get("snapshot_version") != 1
        or snapshot.get("id") != question_id
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "this legacy placement session has no verifiable delivery snapshot; start a new test",
        )
    question_result = await db.execute(select(Question).where(Question.id == question_id))
    question = question_result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")

    if track_id is None:
        # First answer of the session — derive the track from this question.
        module_result = await db.execute(
            select(Module.track_id).join(Skill, Skill.module_id == Module.id).where(
                Skill.id == question.skill_id
            )
        )
        track_id = module_result.scalar_one()

    correct = selected_index is not None and selected_index == snapshot["grader"].get("correct_index")

    response = Response(
        session_id=session.id,
        question_id=question.id,
        correct=correct,
        grade=4 if correct else 1,
        response_time_ms=response_time_ms,
        question_version=snapshot["evidence"]["content_version"],
        question_snapshot=snapshot,
        selection_policy=f"placement:v1:step:{session.questions_answered + 1:03d}",
    )
    db.add(response)
    await db.flush()

    # Rebuild from every item that may have appeared historically, while only
    # selecting the next item from the currently eligible active practice pool.
    history_pool = await _session_history_pool(db, track_id, session.id)
    available_pool = await _track_pool(db, track_id)
    replay_meta = (snapshot.get("placement") or {}).get("replay") or {}
    if replay_meta.get("version") != PLACEMENT_REPLAY_VERSION or not isinstance(replay_meta.get("config"), dict):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "placement replay version/config is unsupported; start a new placement session",
        )
    engine = PlacementEngine(items=[p.item for p in history_pool], **replay_meta["config"])
    state = await _rebuild_state(db, engine, session.id)
    response.result_snapshot = {
        "placement_replay": {
            "version": PLACEMENT_REPLAY_VERSION,
            "config": dict(replay_meta["config"]),
            "step": session.questions_answered + 1,
            "item": {
                "item_id": question.id,
                "difficulty": _elo_to_irt_difficulty(snapshot["evidence"]["elo_rating"]),
                "discrimination": snapshot["evidence"]["discrimination"],
                "guessing": snapshot["evidence"]["guessing"],
                "skill_ids": [snapshot["evidence"]["skill_id"]],
            },
            "correct": correct,
            "expected": {
                "ability_estimate_after": state.ability_estimate,
                "ability_se_after": state.ability_se,
                "responses_after": len(state.responses),
            },
        }
    }

    next_selection: dict[str, Any] = {}
    next_item = _next_item(
        available_pool, engine, state, history_pool=history_pool,
        selection_trace=next_selection,
    )
    finished = next_item is None
    next_question_public = None
    next_question_snapshot = None
    if next_item is not None:
        q = (await _questions_by_id(db, [next_item.item_id])).get(next_item.item_id)
        if q:
            next_question_snapshot = await build_question_snapshot(db, q.id)
            next_question_public = QuestionPublic.model_validate(next_question_snapshot["public"])
            selected_pool_item = next((p for p in available_pool if p.item.item_id == q.id), None)
            if selected_pool_item is not None:
                next_question_snapshot["placement"] = {
                    "band": selected_pool_item.band,
                    "module_id": selected_pool_item.module_id,
                    "replay": _placement_replay_metadata(),
                    "selection": next_selection,
                }

    session.current_question_id = next_question_public.id if next_question_public else None
    session.current_question_snapshot = next_question_snapshot
    session.questions_answered = len(state.responses)
    session.correct_count = sum(1 for _, c in state.responses if c)
    if finished and session.ended_at is None:
        session.ended_at = _now()
        frozen_responses = (
            await db.scalars(
                select(Response).where(Response.session_id == session.id)
            )
        ).all()
        frozen_modules: dict[str, set[str]] = {}
        for response in frozen_responses:
            delivered = response.question_snapshot
            if not delivered or delivered.get("snapshot_version") != 1:
                continue
            evidence = delivered["evidence"]
            module_id = evidence.get("module_id")
            skill_id = evidence.get("skill_id")
            if module_id and skill_id:
                frozen_modules.setdefault(str(module_id), set()).add(str(skill_id))
        if frozen_modules:
            await _seed_by_module(
                db,
                user.id,
                modules={mid: sorted(skills) for mid, skills in frozen_modules.items()},
                answers={
                    sid: (counts["correct"], counts["total"])
                    for sid, counts in state.skill_estimates.items()
                },
            )

    await db.commit()

    return PlacementAnswerResponse(
        correct=correct,
        ability_estimate=round(state.ability_estimate, 3),
        ability_se=round(state.ability_se, 3),
        questions_answered=len(state.responses),
        finished=finished,
        next_question=next_question_public,
    )


async def get_placement_result(
    db: AsyncSession, user: User, session_id: uuid.UUID
) -> PlacementResultResponse:
    session = await _get_session_or_404(db, user, session_id)
    response_count = await db.scalar(
        select(func.count()).select_from(Response).where(Response.session_id == session.id)
    )
    if not response_count:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No answers recorded for this session yet")
    track_id = await _session_track_id(db, session)
    if track_id is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No answers recorded for this session yet")

    pool = await _session_history_pool(db, track_id, session.id)
    engine = PlacementEngine(items=[p.item for p in pool])
    state = await _rebuild_state(db, engine, session.id)
    result = engine.get_placement_result(state)

    modules = await _track_modules(db, track_id)
    module_catalog: dict[str, dict[str, Any]] = {
        module.id: {
            "id": module.id,
            "name_es": module.name_es,
            "name_en": module.name_en,
            "order": module.order,
            "skills": {skill.id for skill in module.skills},
        }
        for module in modules
    }
    delivered_responses = (
        await db.scalars(
            select(Response).where(Response.session_id == session.id)
        )
    ).all()
    snapshot_complete = bool(delivered_responses) and all(
        response.question_snapshot is not None
        and response.question_snapshot.get("snapshot_version") == 1
        for response in delivered_responses
    )
    for response in delivered_responses:
        delivered = response.question_snapshot
        if not delivered or delivered.get("snapshot_version") != 1:
            continue
        evidence = delivered["evidence"]
        module_id = evidence.get("module_id")
        skill_id = evidence.get("skill_id")
        if not module_id or not skill_id:
            continue
        # The delivered relationship wins over a later editorial reassignment.
        for data in module_catalog.values():
            data["skills"].discard(str(skill_id))
        module = module_catalog.setdefault(str(module_id), {
            "id": str(module_id),
            "name_es": evidence.get("module_name_es") or str(module_id),
            "name_en": evidence.get("module_name_en") or str(module_id),
            "order": evidence.get("module_order") or 0,
            "skills": set(),
        })
        module["name_es"] = evidence.get("module_name_es") or module["name_es"]
        module["name_en"] = evidence.get("module_name_en") or module["name_en"]
        module["skills"].add(str(skill_id))

    recommendations: list[ModuleSkipRecommendation] = []
    for module in sorted(module_catalog.values(), key=lambda item: (item["order"], item["id"])):
        relevant = [
            state.skill_estimates[sid]
            for sid in module["skills"] if sid in state.skill_estimates
        ]
        total = sum(r["total"] for r in relevant)
        correct = sum(r["correct"] for r in relevant)
        accuracy = correct / total if total else 0.0
        recommendations.append(
            ModuleSkipRecommendation(
                module_id=module["id"],
                module_name_es=module["name_es"],
                module_name_en=module["name_en"],
                accuracy=round(accuracy, 3),
                questions_seen=total,
                can_skip=_is_strong(correct, total),
            )
        )

    return PlacementResultResponse(
        session_id=session.id,
        track_id=track_id,
        snapshot_status="frozen_v1" if snapshot_complete else "legacy_unverifiable",
        evidence_eligible=snapshot_complete,
        ability_estimate=result["ability_estimate"],
        ability_se=result["ability_se"],
        total_questions=result["total_questions"],
        correct=result["correct"],
        accuracy=result["accuracy"],
        reliability=result["reliability"],
        skill_mastery=result["skill_mastery"],
        module_recommendations=recommendations,
    )
