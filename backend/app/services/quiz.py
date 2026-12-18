"""Orchestrates a study/review session: question selection, answer grading,
and persistence of BKT/Elo/FSRS state updates.

FSRS and Elo state are tracked at *skill* granularity (see
`UserSkillState`), while item-level (per-question) difficulty is
continuously recalibrated on `Question.elo_rating` via the same two-sided
Elo update. This keeps the scheduling state small (one row per user per
skill) while still letting individual questions carry their own calibrated
difficulty.
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.content import Module, Question, Skill, Track
from app.models.learning_assistance import LearningAssistanceEvent
from app.models.session import Response, StudySession
from app.models.user import User, UserSkillState
from app.schemas.content import QuestionPublic
from app.schemas.session import (
    FxEvent,
    QuizAnswerRequest,
    QuizAnswerResponse,
    QuizEndRequest,
    QuizEndResponse,
    QuizStartRequest,
    QuizStartResponse,
    SelectionReason,
)
from app.services import content_quota, lesson_gate
from app.services.engine import (
    BKTModel,
    Card,
    EloEntity,
    EloRating,
    FSRSScheduler,
    SkillState,
    evidence_policy,
    ensure_params,
)
from app.services.engine.domain_thresholds import is_mastered
from app.services.engine.evidence_policy import EvidenceSource
from app.services.engine.elo import MAX_RATING, MIN_RATING
from app.services.gamification import apply_quiz_event, get_or_create_current_entry
from app.services.widgets import checkers as widget_checkers
from app.services.timed_exam_snapshots import build_question_snapshot

logger = logging.getLogger("whetzy.quiz")

bkt = BKTModel()
elo = EloRating()
fsrs = FSRSScheduler()

TARGET_SUCCESS_PROBABILITY = 0.75
CANDIDATE_POOL_SIZE = 5

# Question types graded by answer-comparison (exec output or plain text).
# fill_blank_exec/fix_bug: Pyodide (Python); fill_blank: text compare only.
# sql_exec: sql.js worker; js_exec: sandboxed JS worker (F19+).
_EXEC_TYPES = frozenset({"fill_blank_exec", "fix_bug", "fill_blank", "sql_exec", "js_exec"})


def guess_rate(question: Question) -> float | None:
    """P(G) for this item, from its format alone (D3, no calibration data yet).

    true_false is a coin toss (0.5); an item with options is 1/n. Free-answer
    types return None and keep BKT's default: there is no option to land on
    by luck, and lowering their P(G) without data would be a guess too.
    """
    if question.type == "true_false":
        return 0.5
    if question.correct_index is not None and question.options_es and len(question.options_es) >= 2:
        return 1.0 / len(question.options_es)
    return None


def _now() -> datetime:
    return datetime.now(UTC)


async def _assistance_context_at(
    db: AsyncSession,
    user_id: uuid.UUID,
    question_id: str,
    received_at: datetime,
) -> dict[str, bool]:
    """Return only assistance delivered no later than server receipt of the answer."""
    kinds = set(
        (
            await db.scalars(
                select(LearningAssistanceEvent.kind).where(
                    LearningAssistanceEvent.user_id == user_id,
                    LearningAssistanceEvent.question_id == question_id,
                    LearningAssistanceEvent.created_at <= received_at,
                )
            )
        ).all()
    )
    return {
        "hints_used": "hint" in kinds,
        "tutor_used": "tutor" in kinds,
        "solution_seen": "solution" in kinds,
    }


def _ensure_aware(dt: datetime | None) -> datetime | None:
    """Normalize a datetime read back from the DB to tz-aware UTC.

    Postgres (asyncpg) always returns aware datetimes for `timestamptz`
    columns, but SQLite (used in local tooling/tests) returns naive ones —
    without this, `FSRSScheduler.review` would raise when subtracting a
    naive `last_review` from an aware `now`.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


async def _get_or_create_skill_state(
    db: AsyncSession, user_id: uuid.UUID, skill_id: str
) -> UserSkillState:
    result = await db.execute(
        select(UserSkillState).where(
            UserSkillState.user_id == user_id, UserSkillState.skill_id == skill_id
        )
    )
    state = result.scalar_one_or_none()
    if state is not None:
        return state

    # Check-then-insert is a race: two requests for the same skill both see no
    # row and both insert, and the loser hits `uq_user_skill_state` and takes
    # the whole request down with a 500. It is not hypothetical — a double tap
    # on "Practicar" is enough, and React's development double-render produced
    # it on the first try.
    #
    # Savepoint so the failed insert does not poison the outer transaction,
    # then re-read: whoever won created exactly the row we wanted.
    try:
        async with db.begin_nested():
            state = UserSkillState(user_id=user_id, skill_id=skill_id)
            db.add(state)
            await db.flush()
        return state
    except IntegrityError:
        result = await db.execute(
            select(UserSkillState).where(
                UserSkillState.user_id == user_id, UserSkillState.skill_id == skill_id
            )
        )
        return result.scalar_one()


def _apply_engines(
    state: UserSkillState,
    question: Question,
    correct: bool,
    response_time_ms: int,
    expected_time_ms: int,
    now: datetime,
    *,
    source: EvidenceSource,
    declared_unknown: bool = False,
    transition_out: dict[str, Any] | None = None,
    assistance_context: dict[str, bool] | None = None,
) -> tuple[int, float]:
    """THE Elo/BKT/FSRS update for one answer, whatever its source (42.9).

    Practice, duels and test-outs each carried their own copy of this block,
    and none of them knew where the answer came from. Now there is one, and
    `evidence_policy.bound` decides what the source may do with `p_known`:
    practice moves it freely and counts for the evidence gate; a duel or a
    test-out moves it too, but cannot take it past the non-practice cap on
    its own (ADR-63 §3-4). Returns the FSRS grade and Elo's expected score.
    """
    p_known_before = state.p_known
    elo_user_before = state.elo_rating
    elo_item_before = question.elo_rating
    elo_user_interactions_before = state.attempts
    elo_item_interactions_before = question.elo_updates
    elo_user_entity = EloEntity(
        rating=state.elo_rating, interactions=state.attempts
    )
    elo_item_entity = EloEntity(
        rating=question.elo_rating, interactions=question.elo_updates
    )
    bkt_correct_before = state.correct_count
    bkt_unknown_before = state.unknown_count
    bkt_practice_before = state.practice_attempts
    elo_user_k = elo_user_entity.k
    elo_item_k = elo_item_entity.k
    bkt_params = bkt.get_params(question.skill_id)
    bkt_p_guess_override = None if declared_unknown else guess_rate(question)

    # --- Elo: two-sided update between user's per-skill ability and item difficulty ---
    user_entity, item_entity, expected_p = elo.update(elo_user_entity, elo_item_entity, correct)
    state.elo_rating = user_entity.rating
    if not declared_unknown:
        question.elo_rating = item_entity.rating
        question.elo_updates += 1
    # On "I don't know" the learner's rating still falls — they could not answer,
    # and the selector should ease off. The item's rating is left alone: nobody
    # attempted it, so the interaction says nothing about how hard it is.

    # --- BKT: skill mastery update, bounded by the source's rule ---
    bkt_state = SkillState(
        skill_id=question.skill_id,
        p_known=state.p_known,
        attempts=state.attempts,
        correct=state.correct_count,
    )
    if declared_unknown:
        bkt.update_unknown(bkt_state)
        state.unknown_count += 1
    else:
        bkt.update(bkt_state, correct, p_guess=bkt_p_guess_override)
    state.p_known = evidence_policy.bound(source, p_known_before, bkt_state.p_known)
    state.attempts = bkt_state.attempts
    state.correct_count = bkt_state.correct
    if evidence_policy.RULES[source].counts_for_gate:
        state.practice_attempts += 1

    # --- FSRS: skill-level spaced-repetition scheduling ---
    grade = _grade_from_response(correct, response_time_ms, expected_time_ms)
    card = Card(
        stability=state.fsrs_stability,
        difficulty=state.fsrs_difficulty,
        reps=max(0, bkt_state.attempts - 1),
        due=_ensure_aware(state.fsrs_due),
        last_review=_ensure_aware(state.updated_at),
        # Sin estabilidad FSRS no hay repaso previo que actualizar: la prueba de
        # nivel suma `attempts` sin tocar FSRS, y `pow(0, -w)` tumbaba la respuesta.
        state="new" if bkt_state.attempts <= 1 or state.fsrs_stability <= 0 else "review",
    )
    # 32.7: FSRS va por skill y se actualiza con cada respuesta, así que una
    # sesión le da a la misma skill varios repasos el mismo día. En la rama de
    # corto plazo de FSRS-6 cada Easy multiplica S por ~1,7: 10 aciertos rápidos
    # la llevaban de 8,3 a 193,9 (repaso a 194 días). El mismo día, FSRS recibe
    # como mucho Good; la nota devuelta (XP, `Response.grade`) no cambia.
    fsrs_grade = grade
    if card.state == "review" and card.last_review is not None and (now - card.last_review).days < 1:
        fsrs_grade = min(grade, 3)
    fsrs_due_before = _ensure_aware(state.fsrs_due) if state.fsrs_due is not None else None
    last_review_before = _ensure_aware(state.updated_at) if state.updated_at is not None else None
    fsrs_before = {
        "stability": state.fsrs_stability,
        "difficulty": state.fsrs_difficulty,
        "due": fsrs_due_before.isoformat() if fsrs_due_before is not None else None,
        "last_review": last_review_before.isoformat() if last_review_before is not None else None,
        "reps": card.reps,
        "lapses": card.lapses,
        "elapsed_days": card.elapsed_days,
        "scheduled_days": card.scheduled_days,
        "state": card.state,
    }
    updated_card, _log = fsrs.review(card, fsrs_grade, now)
    state.fsrs_stability = updated_card.stability
    state.fsrs_difficulty = updated_card.difficulty
    state.fsrs_due = updated_card.due
    if transition_out is not None:
        transition_out.update({
            "snapshot_version": 1,
            "captured_at": now.isoformat(),
            "source": source,
            "declared_unknown": declared_unknown,
            "assistance_context": (
                dict(assistance_context)
                if assistance_context is not None
                else {"status": "not_captured"}
            ),
            "calibration_eligible": (
                source == "practice"
                and not declared_unknown
                and isinstance(assistance_context, dict)
                and set(assistance_context) == {"hints_used", "tutor_used", "solution_seen"}
                and all(value is False for value in assistance_context.values())
            ),
            "outcome": {"correct": correct, "response_time_ms": response_time_ms},
            "question": {
                "id": question.id,
                "skill_id": question.skill_id,
                "expected_time_ms": expected_time_ms,
                "guess_rate_override": bkt_p_guess_override,
            },
            "bkt": {
                "version": "bkt-hmm-v1",
                "params": {
                    "p_l0": bkt_params.p_l0, "p_t": bkt_params.p_t,
                    "p_g": bkt_params.p_g, "p_s": bkt_params.p_s,
                    "p_dk_known": bkt_params.p_dk_known,
                    "p_dk_unknown": bkt_params.p_dk_unknown,
                },
                "parameter_metadata": bkt.get_param_metadata(question.skill_id),
                "p_known_before": p_known_before,
                "p_known_unbounded_after": bkt_state.p_known,
                "p_known_after_policy_bound": state.p_known,
                "p_guess_override": bkt_p_guess_override,
                "attempts_before": elo_user_interactions_before,
                "attempts_after": state.attempts,
                "correct_before": bkt_correct_before,
                "correct_after": state.correct_count,
                "unknown_before": bkt_unknown_before,
                "unknown_after": state.unknown_count,
                "practice_attempts_before": bkt_practice_before,
                "practice_attempts_after": state.practice_attempts,
            },
            "elo": {
                "version": "two-sided-dynamic-k-v1",
                "scale": elo.scale,
                "rating_min": MIN_RATING,
                "rating_max": MAX_RATING,
                "user": {
                    "rating_before": elo_user_before, "rating_after": state.elo_rating,
                    "interactions_before": elo_user_interactions_before,
                    "k_init": elo_user_entity.k_init,
                    "k_stable": elo_user_entity.k_stable,
                    "k_decay_n": elo_user_entity.k_decay_n,
                    "k_effective": elo_user_k,
                },
                "item": {
                    "rating_before": elo_item_before,
                    "rating_after": question.elo_rating if not declared_unknown else elo_item_before,
                    "interactions_before": elo_item_interactions_before,
                    "interactions_after": question.elo_updates,
                    "k_init": elo_item_entity.k_init,
                    "k_stable": elo_item_entity.k_stable,
                    "k_decay_n": elo_item_entity.k_decay_n,
                    "k_effective": elo_item_k,
                },
                "expected_probability": expected_p,
            },
            "fsrs": {
                "version": "fsrs-6-local-v1",
                "weights": list(fsrs.w),
                "desired_retention": fsrs.desired_retention,
                "maximum_interval": fsrs.maximum_interval,
                "grade_base": grade,
                "grade_effective": fsrs_grade,
                "same_day_cap_applied": fsrs_grade != grade,
                "before": fsrs_before,
                "after": {
                    "stability": updated_card.stability,
                    "difficulty": updated_card.difficulty,
                    "due": updated_card.due.isoformat() if updated_card.due else None,
                    "review_grade": _log.grade,
                    "elapsed_days": _log.elapsed_days,
                    "scheduled_days": _log.scheduled_days,
                    "retrievability": _log.retrievability,
                },
            },
        })
    return grade, expected_p


async def apply_evidence(
    db: AsyncSession,
    user_id: uuid.UUID,
    question: Question,
    correct: bool,
    response_time_ms: int,
    *,
    source: EvidenceSource,
    now: datetime | None = None,
    transition_out: dict[str, Any] | None = None,
    assistance_context: dict[str, bool] | None = None,
) -> float:
    """One answer with no `Response` row behind it (duels have no StudySession,
    and `session_id` is NOT NULL). Callers commit. Returns the new `p_known`.

    When supplied, `transition_out` receives the same immutable BKT/Elo/FSRS
    replay payload persisted by quiz responses, so non-Quiz evidence is auditable.
    `assistance_context` is server-owned audit data, never a client assertion.
    Calibration eligibility is granted only when all three assistance flags
    are explicitly false; omitted context remains ineligible.
    """
    state = await _get_or_create_skill_state(db, user_id, question.skill_id)
    # G1 (BUILD-08): make sure the engine knows this skill's own BKT
    # parameters before the update. `ensure_params` is a dict lookup once the
    # registry holds the skill, so the cost is one query the first time a
    # skill is seen in this process.
    await ensure_params(db, bkt, question.skill_id)
    _apply_engines(
        state, question, correct, response_time_ms,
        question.expected_time_ms or response_time_ms, now or _now(),
        source=source, transition_out=transition_out,
        assistance_context=assistance_context,
    )
    await db.flush()
    return state.p_known


def _module_unlock_decision(
    module: Module,
    prev_module: Module | None,
    prev_skill_ids: list[str],
    p_known_by_skill: dict[str, float],
) -> bool:
    """The pure decision at the heart of `_is_module_unlocked`: a module is
    unlocked if it is the first in its track, or the previous module's
    average mastery clears its unlock threshold. Takes the previous module
    and its skills' p_known as already-fetched data rather than querying
    for them, so a caller checking many modules can batch those lookups
    once instead of re-querying per module (I.4, 2026-10-04)."""
    if module.order <= 0:
        return True
    if prev_module is None:
        return True
    if not prev_skill_ids:
        return True

    p_known_values = [p_known_by_skill[sid] for sid in prev_skill_ids if sid in p_known_by_skill]
    if not p_known_values:
        return False

    # Skills never attempted count as 0 mastery.
    padded = p_known_values + [0.0] * (len(prev_skill_ids) - len(p_known_values))
    avg_mastery = sum(padded) / len(padded)
    return bool(avg_mastery >= prev_module.min_mastery_to_unlock)


async def _is_module_unlocked(db: AsyncSession, user_id: uuid.UUID, module: Module) -> bool:
    """Single-module convenience wrapper over `_module_unlock_decision`,
    fetching what it needs for just this one module. Checking many modules
    at once (`_candidate_skill_ids`) does NOT call this in a loop — see the
    batched fetch there — because every call here is its own 1-3 queries."""
    if module.order <= 0:
        return True

    prev_result = await db.execute(
        select(Module).where(Module.track_id == module.track_id, Module.order == module.order - 1)
    )
    prev_module = prev_result.scalar_one_or_none()
    if prev_module is None:
        return True

    skills_result = await db.execute(select(Skill.id).where(Skill.module_id == prev_module.id))
    prev_skill_ids = [row[0] for row in skills_result.all()]
    if not prev_skill_ids:
        return True

    states_result = await db.execute(
        select(UserSkillState.skill_id, UserSkillState.p_known).where(
            UserSkillState.user_id == user_id,
            UserSkillState.skill_id.in_(prev_skill_ids),
        )
    )
    p_known_by_skill = {row[0]: row[1] for row in states_result.all()}
    return _module_unlock_decision(module, prev_module, prev_skill_ids, p_known_by_skill)


# 32.4: modos que exigen haber abierto la lección del skill antes de darle
# preguntas de ese skill. El simulacro ("exam") también, desde el §7 de 43.5
# (dueño, 2026-10-17: «sin lección vista no hay práctica», sin excepción).
# Solo "placement" queda fuera: la prueba de nivel es la que desbloquea
# práctica sin lección (H.60) y exigírsela la haría imposible al empezar.
_LESSON_GATED_MODES = frozenset({"study", "review", "exam"})


async def _candidate_skill_ids(
    db: AsyncSession,
    user: User,
    mode: str,
    track_id: str | None,
    skill_id: str | None,
    *,
    module_id: str | None = None,
    domain_id: str | None = None,
) -> tuple[list[str], str]:
    if skill_id:
        if mode in _LESSON_GATED_MODES and not await lesson_gate.practice_unlocked_skill_ids(
            db, user.id, [skill_id]
        ):
            return [], "needs_lesson"
        return [skill_id], "skill_pinned"

    now = _now()

    # Hoy por dominios (2026-10-26): la fila de un módulo o de un dominio del
    # examen practica solo sus skills. El alcance se fija aquí, una vez, y manda
    # tanto sobre los repasos vencidos como sobre el estudio (verificador §7 de
    # 47.10: en review los vencidos salían antes del filtro).
    allowed: set[str] | None = None
    if module_id is not None or domain_id is not None:
        scope_query = select(Skill.id)
        if module_id is not None:
            scope_query = scope_query.where(Skill.module_id == module_id)
        if domain_id is not None:
            scope_query = scope_query.where(Skill.domain_id == domain_id)
        allowed = set((await db.scalars(scope_query)).all())

    if mode == "review":
        query = select(UserSkillState.skill_id).where(
            UserSkillState.user_id == user.id,
            UserSkillState.fsrs_due.is_not(None),
            UserSkillState.fsrs_due <= now,
        )
        if track_id:
            query = query.join(Skill, Skill.id == UserSkillState.skill_id).join(
                Module, Module.id == Skill.module_id
            ).where(Module.track_id == track_id)
        result = await db.execute(query)
        due = [row[0] for row in result.all()]
        if allowed is not None:
            due = [sid for sid in due if sid in allowed]
        if due:
            # Un repaso vencido no basta: su lección tiene que estar vista
            # (§7 de 43.5; el repaso pudo programarlo un simulacro).
            seen_due = await lesson_gate.practice_unlocked_skill_ids(db, user.id, due)
            due = [sid for sid in due if sid in seen_due]
        if due:
            return due, "spaced_repetition_due"
        # fall through to study-mode selection if nothing is due

    modules_query = select(Module).options(selectinload(Module.skills))
    if track_id:
        modules_query = modules_query.where(Module.track_id == track_id)
    modules_result = await db.execute(modules_query.order_by(Module.track_id, Module.order))
    modules = modules_result.scalars().all()

    # I.4, 2026-10-04: `_is_module_unlocked` used to run once PER MODULE here,
    # each call its own 1-3 queries (previous module, its skills, the user's
    # p_known for them) -- up to 3N queries for an N-module track on every
    # single /quiz/start and /quiz/answer. The previous module for any module
    # in `modules` is also IN `modules` (both come from the same track, or
    # tracks, fetched above) with its skills already eager-loaded
    # (`selectinload`), so the only thing that genuinely needs a fresh query
    # is the user's mastery -- batched here into exactly one query for every
    # skill any module's unlock check could need, however many modules there
    # are.
    modules_by_track_order = {(m.track_id, m.order): m for m in modules}
    prev_module_by_module: dict[str, Module | None] = {}
    prev_skill_ids_by_module: dict[str, list[str]] = {}
    needed_skill_ids: set[str] = set()
    for module in modules:
        prev = modules_by_track_order.get((module.track_id, module.order - 1))
        prev_module_by_module[module.id] = prev
        prev_skill_ids = [s.id for s in prev.skills] if prev else []
        prev_skill_ids_by_module[module.id] = prev_skill_ids
        needed_skill_ids.update(prev_skill_ids)

    unlock_p_known_by_skill: dict[str, float] = {}
    if needed_skill_ids:
        unlock_states_result = await db.execute(
            select(UserSkillState.skill_id, UserSkillState.p_known).where(
                UserSkillState.user_id == user.id,
                UserSkillState.skill_id.in_(needed_skill_ids),
            )
        )
        unlock_p_known_by_skill = {row[0]: row[1] for row in unlock_states_result.all()}

    unlocked_skill_ids: list[str] = []
    for module in modules:
        if _module_unlock_decision(
            module,
            prev_module_by_module[module.id],
            prev_skill_ids_by_module[module.id],
            unlock_p_known_by_skill,
        ):
            unlocked_skill_ids.extend(s.id for s in module.skills)

    # El alcance se aplica DESPUÉS del desbloqueo, que necesita el módulo
    # anterior del mismo track en `modules`.
    if allowed is not None:
        unlocked_skill_ids = [sid for sid in unlocked_skill_ids if sid in allowed]

    if not unlocked_skill_ids:
        return [], "no_skills"

    if mode in _LESSON_GATED_MODES:
        # 32.4: llegar aquí en modo "review" ya significa que no había nada
        # pendiente con lección vista y se cayó al estudio de material nuevo,
        # así que se exige la lección igual que en "study" y en "exam".
        # "placement" no: exigir la lección primero rompería el propio
        # propósito del examen de nivel (H.60).
        seen = await lesson_gate.practice_unlocked_skill_ids(db, user.id, unlocked_skill_ids)
        gated = [sid for sid in unlocked_skill_ids if sid in seen]
        if not gated:
            return [], "needs_lesson"
        unlocked_skill_ids = gated

    states_result = await db.execute(
        select(
            UserSkillState.skill_id, UserSkillState.p_known, UserSkillState.practice_attempts
        ).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id.in_(unlocked_skill_ids),
        )
    )
    evidence_by_skill = {row[0]: (row[1], row[2]) for row in states_result.all()}

    not_mastered = [
        sid for sid in unlocked_skill_ids
        if not is_mastered(*evidence_by_skill.get(sid, (0.0, 0)))
    ]
    if not_mastered:
        return not_mastered, "low_mastery"
    return unlocked_skill_ids, "all_mastered"


def selection_label(reason: SelectionReason) -> str:
    """Lo que se guarda de por qué se sirvió una pregunta (51.5)."""
    return f"{reason.pool}/{reason.skill_strategy}" if reason.skill_strategy else reason.pool


def retrievability_before(state: UserSkillState, now: datetime) -> float | None:
    """La R de FSRS de la skill antes de esta respuesta (51.5); None sin repaso previo."""
    last = _ensure_aware(state.updated_at)
    if state.fsrs_stability <= 0 or last is None:
        return None
    return round(fsrs.retrievability(max(0, (now - last).days), state.fsrs_stability), 4)


def _weighted_choice(items: list[str], weights: list[float], rng: Any = random) -> str:
    total = sum(weights)
    if total <= 0:
        picked: str = rng.choice(items)
        return picked
    r = rng.random() * total
    cumulative = 0.0
    for item, weight in zip(items, weights):
        cumulative += weight
        if r <= cumulative:
            return item
    return items[-1]


async def _select_skill(
    db: AsyncSession, user: User, candidate_skill_ids: list[str]
) -> tuple[str | None, str]:
    if not candidate_skill_ids:
        return None, "no_candidates"
    if len(candidate_skill_ids) == 1:
        return candidate_skill_ids[0], "single_candidate"

    # 51.6 (dueño, 2026-10-27): sin brazo DKT. En producción no hay torch y
    # la mitad de los alumnos elegía skill con una media móvil (`services/dkt.py`
    # sin LSTM), no con DKT; el A/B comparaba BKT con esa heurística.
    states_result = await db.execute(
        select(UserSkillState.skill_id, UserSkillState.p_known).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id.in_(candidate_skill_ids),
        )
    )
    mastery_by_skill = {row[0]: row[1] for row in states_result.all()}
    return pick_skill_by_mastery(candidate_skill_ids, mastery_by_skill), "mastery_weighting"


def pick_skill_by_mastery(candidate_skill_ids: list[str], mastery_by_skill: dict[str, float], rng: Any = random) -> str:
    """La política de `_select_skill` sin la base de datos: pesa cada skill por
    lo que le falta (`1,1 − p_known`; 0,1 si aún no hay estado). La usa también
    el simulador del motor (51.2), para medir la misma regla que sirve la app."""
    weights = [1.1 - mastery_by_skill.get(sid, 0.1) for sid in candidate_skill_ids]
    return _weighted_choice(candidate_skill_ids, weights, rng)


async def _select_question(
    db: AsyncSession,
    user: User,
    skill_id: str,
    exclude_question_ids: set[str] | None = None,
) -> tuple[Question | None, float | None]:
    # Serve index-graded (mcq/true_false/code_output) and exec-graded
    # (fill_blank_exec/fix_bug) questions; skip legacy fill_blank which has no
    # correct_index and no correct_answer field. Practice and spaced review
    # both go through this one function, so excluding pool == "simulacro"
    # here covers both halves of the invariant: a reserved mock-exam question
    # must never turn up outside a mock exam (37.18/ADR-53 §4). Unconditional,
    # not behind MOCK_EXAM_RESERVED_POOL_ENABLED — that flag only gates
    # mock_exam.py's "draw only from the reserved pool" requirement, which
    # needs content to exist first; excluding reserved questions from
    # practice is safe from day one and a no-op until 37.24 populates them.
    conditions = [
        Question.skill_id == skill_id,
        or_(
            Question.correct_index.is_not(None),
            Question.type.in_(list(_EXEC_TYPES)),
            # 40.1: un `interactive` sin especificación no se puede corregir.
            and_(Question.type == "interactive", Question.interactive.is_not(None)),
        ),
        Question.pool != "simulacro",
        # Ni practica ni repaso sirven preguntas de un track retirado de
        # `tracks.json`: siguen en la base de datos por el historial (S.12).
        Track.is_active.is_(True),
        Question.is_active.is_(True),
    ]
    query = (
        select(Question)
        .join(Skill, Skill.id == Question.skill_id)
        .join(Module, Module.id == Skill.module_id)
        .join(Track, Track.id == Module.track_id)
        .where(*conditions)
    )
    if exclude_question_ids:
        query = query.where(Question.id.not_in(exclude_question_ids))
    result = await db.execute(query)
    questions = result.scalars().all()
    if not questions:
        return None, None

    state = await _get_or_create_skill_state(db, user.id, skill_id)
    return pick_question_by_elo(list(questions), state.elo_rating)


def pick_question_by_elo(questions: list[Question], user_rating: float, rng: Any = random) -> tuple[Question, float]:
    """La política de `_select_question` sin la base de datos: ordena por la
    distancia entre el acierto esperado por Elo y `TARGET_SUCCESS_PROBABILITY`
    y sortea entre las `CANDIDATE_POOL_SIZE` más cercanas. Devuelve la pregunta
    y su acierto esperado. La usa también el simulador del motor (51.2)."""
    scored = []
    for q in questions:
        p = elo.expected_score(user_rating, q.elo_rating)
        scored.append((q, abs(p - TARGET_SUCCESS_PROBABILITY), p))

    scored.sort(key=lambda x: x[1])
    top_n = scored[:CANDIDATE_POOL_SIZE]
    chosen = rng.choice(top_n)
    return chosen[0], round(chosen[2], 3)


def _widget_target(question: Question) -> Any:
    """The `interactive` target, sent only once the question is answered (40.1)."""
    if question.type != "interactive" or not question.interactive:
        return None
    return question.interactive.get("target")


async def _to_question_public(question: Question) -> QuestionPublic:
    return QuestionPublic.model_validate(question)


async def count_due_reviews(db: AsyncSession, user: User, track_id: str | None = None) -> int:
    """Repasos vencidos; con `track_id`, solo los de esa ruta (43.4, Hoy)."""
    now = _now()
    query = select(func.count(UserSkillState.id)).where(
        UserSkillState.user_id == user.id,
        UserSkillState.fsrs_due.is_not(None),
        UserSkillState.fsrs_due <= now,
    )
    if track_id:
        query = (
            query.join(Skill, Skill.id == UserSkillState.skill_id)
            .join(Module, Module.id == Skill.module_id)
            .where(Module.track_id == track_id)
        )
    result = await db.execute(query)
    return int(result.scalar_one() or 0)


async def start_session(
    db: AsyncSession, user: User, req: QuizStartRequest
) -> QuizStartResponse:
    session = StudySession(
        user_id=user.id,
        mode=req.mode,
        track_id=req.track_id,
        skill_id=req.skill_id,
        module_id=req.module_id,
        domain_id=req.domain_id,
        assistance_audit_version=1 if req.mode in {"study", "review"} else None,
    )
    db.add(session)
    await db.flush()

    question_public = None
    reason: SelectionReason | None = None
    if req.force_question_id is not None:
        if settings.ENVIRONMENT == "production":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="force_question_id is a dev/E2E-only override",
            )
        result = await db.execute(select(Question).where(Question.id == req.force_question_id))
        question = result.scalar_one_or_none()
        if question is None:
            raise HTTPException(status_code=404, detail=f"Unknown question_id '{req.force_question_id}'")
        question_public = await _to_question_public(question)
        reason = SelectionReason(pool="forced")
    else:
        candidate_skill_ids, pool = await _candidate_skill_ids(
            db, user, req.mode, req.track_id, req.skill_id,
            module_id=req.module_id, domain_id=req.domain_id,
        )
        # 32.4: el frontend necesita distinguir "sin preguntas por lo que sea"
        # de "faltó abrir la lección" para poder mandar a la lección en vez de
        # a un error genérico; sin esto `pool` se perdía en cuanto no había
        # skill_id/question que devolver.
        reason = SelectionReason(pool=pool)
        skill_id, strategy = await _select_skill(db, user, candidate_skill_ids)
        if skill_id:
            question, expected_p = await _select_question(db, user, skill_id)
            if question:
                question_public = await _to_question_public(question)
                reason = SelectionReason(
                    pool=pool,
                    skill_strategy=strategy,
                    difficulty_target=TARGET_SUCCESS_PROBABILITY,
                    expected_p=expected_p,
                )

    session.current_question_id = question_public.id if question_public else None
    session.current_question_snapshot = (
        await build_question_snapshot(db, question_public.id) if question_public else None
    )
    if session.current_question_snapshot is not None:
        question_public = QuestionPublic.model_validate(session.current_question_snapshot["public"])
    session.current_selection = selection_label(reason) if question_public and reason else None
    reviews_due = await count_due_reviews(db, user)
    await db.commit()

    return QuizStartResponse(
        session_id=session.id,
        mode=session.mode,
        question=question_public,
        reviews_due=reviews_due,
        selection_reason=reason,
    )


def _grade_from_response(correct: bool, response_time_ms: int, expected_time_ms: int) -> int:
    """Map an answer outcome to an FSRS grade (1=Again .. 4=Easy)."""
    if not correct:
        return 1
    expected = max(1, expected_time_ms)
    ratio = response_time_ms / expected
    if ratio < 0.3:
        return 4  # fast + correct => easy
    if ratio < 1.0:
        return 3  # within expected time => good
    return 2  # slow but correct => hard


def _calculate_xp(correct: bool, combo: int, grade: int) -> int:
    if not correct:
        return 3
    base = 10
    if combo >= 15:
        multiplier = 5
    elif combo >= 7:
        multiplier = 3
    elif combo >= 3:
        multiplier = 2
    else:
        multiplier = 1
    bonus = 5 if grade == 4 else 0
    return base * multiplier + bonus


# Combos en los que `_calculate_xp` sube de multiplicador, y rachas que se
# celebran (46.1b, plan §6.0: niveles 2 y 4).
COMBO_MULTIPLIERS = {3: 2, 7: 3, 15: 5}
STREAK_MILESTONES = (7, 30, 100)


def _fx_events(
    *,
    combo: int,
    level_before: int,
    level: int,
    streak_before: int,
    streak: int,
    missions_done: list[str],
    badges_new: list[str],
    freeze_used: bool = False,
) -> list[FxEvent]:
    """Hitos que cruzó esta respuesta, cada uno una vez (46.1b). El combo cuenta
    aciertos seguidos de uno en uno (un fallo lo deja en 0), así que cruza un
    umbral justo al igualarlo."""
    events: list[FxEvent] = []
    if combo in COMBO_MULTIPLIERS:
        events.append(FxEvent(type="combo_multiplier", payload={"multiplier": COMBO_MULTIPLIERS[combo]}))
    events += [FxEvent(type="mission_completed", payload={"mission_id": m}) for m in dict.fromkeys(missions_done)]
    if level > level_before:
        events.append(FxEvent(type="level_up", payload={"level_before": level_before, "level": level}))
    events += [FxEvent(type="badge_earned", payload={"badge_id": b}) for b in dict.fromkeys(badges_new)]
    if streak > streak_before and streak in STREAK_MILESTONES:
        events.append(FxEvent(type="streak_milestone", payload={"days": streak}))
    if freeze_used:
        # 46.11: el escudo de la TopBar; el cliente no lo deduce de los saldos.
        events.append(FxEvent(type="streak_freeze_used", payload={"days": streak}))
    return events


def _level_from_xp(total_xp: int) -> int:
    return max(1, total_xp // 500 + 1)


# Racha amable (COMPETENCIA.md §A.4, ledger 35.3): cada semana ISO nueva devuelve
# un comodín gratis si no queda ninguno. No se acumulan (los comprados sí se
# conservan): el comodín cubre un despiste, no compra semanas enteras. Perder la
# racha nunca toca el dominio (BKT), que vive aparte.
WEEKLY_FREE_FREEZES = 1


def _update_streak(user: User, now: datetime) -> bool:
    """Actualiza la racha. Devuelve si gastó un comodín (46.11): el saldo no
    basta para saberlo, porque el comodín semanal puede llegar y gastarse en la
    misma respuesta (0 → 1 → 0)."""
    freeze_used = False
    today = now.date()
    if user.last_active is None:
        user.current_streak = 1
    else:
        last_day = user.last_active.date()
        if last_day.isocalendar()[:2] != today.isocalendar()[:2]:
            user.streak_freeze_available = max(user.streak_freeze_available, WEEKLY_FREE_FREEZES)
        if last_day == today:
            pass  # already counted today
        elif last_day == today - timedelta(days=1):
            user.current_streak += 1
        elif user.streak_freeze_available > 0 and last_day == today - timedelta(days=2):
            user.streak_freeze_available -= 1
            user.current_streak += 1
            freeze_used = True
        else:
            user.current_streak = 1
    user.max_streak = max(user.max_streak, user.current_streak)
    user.last_active = now
    return freeze_used


async def _current_combo(db: AsyncSession, session_id: uuid.UUID) -> int:
    result = await db.execute(
        select(Response.correct)
        .where(Response.session_id == session_id)
        .order_by(Response.created_at.desc())
    )
    combo = 0
    for (correct,) in result.all():
        if correct:
            combo += 1
        else:
            break
    return combo


async def submit_answer(
    db: AsyncSession, user: User, req: QuizAnswerRequest
) -> QuizAnswerResponse:
    # Capture the server-side answer arrival boundary before DB/CPU work. A tutor
    # response delivered while this request is being processed must not
    # retroactively turn the already-submitted answer into assisted evidence.
    answer_received_at = _now()
    # Idempotency: if the client resends an answer with the same event_id,
    # return the cached result instead of double-counting (33.2).
    if req.event_id:
        dup = (
            await db.execute(
                select(Response).where(Response.event_id == req.event_id)
            )
        ).scalar_one_or_none()
        if dup is not None:
            # El `event_id` es único en toda la tabla: uno ajeno no se repite,
            # y devolverlo filtraba la respuesta correcta y la explicación de
            # otra persona (§7 de 43.5, 2026-10-18).
            owner = await db.scalar(
                select(StudySession.user_id).where(StudySession.id == dup.session_id)
            )
            if owner != user.id or dup.session_id != req.session_id:
                raise HTTPException(status_code=409, detail="event_id already used")
            if dup.result_snapshot is None:
                raise HTTPException(
                    status_code=409,
                    detail="legacy event has no immutable replay payload; start a new session",
                )
            return QuizAnswerResponse.model_validate(dup.result_snapshot).model_copy(update={"events": []})

    session_result = await db.execute(
        select(StudySession).where(StudySession.id == req.session_id, StudySession.user_id == user.id).with_for_update()
    )
    session = session_result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")
    # Recheck after acquiring the session row lock. A concurrent request with
    # the same event_id may have committed while this request was waiting.
    if req.event_id:
        committed = await db.scalar(
            select(Response).where(Response.event_id == req.event_id)
        )
        if committed is not None:
            if committed.session_id != session.id:
                raise HTTPException(status_code=409, detail="event_id already used")
            if committed.result_snapshot is None:
                raise HTTPException(
                    status_code=409,
                    detail="legacy event has no immutable replay payload; start a new session",
                )
            return QuizAnswerResponse.model_validate(committed.result_snapshot).model_copy(update={"events": []})
    if session.ended_at is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Session already ended")
    # S.4: solo se acepta la pregunta que esta sesión acaba de servir, y solo
    # una vez — en cuanto se responde, `current_question_id` avanza a la
    # siguiente (o a None), así que repetir el mismo `question_id` ya no
    # coincide sin necesitar una comprobación aparte de "ya respondida".
    if session.current_question_id != req.question_id:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "question_id is not the one this session served (or it was already answered)",
        )

    snapshot = session.current_question_snapshot
    if (
        not snapshot
        or snapshot.get("snapshot_version") != 1
        or snapshot.get("id") != req.question_id
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "this legacy session has no verifiable delivery snapshot; start a new session",
        )
    question_result = await db.execute(select(Question).where(Question.id == req.question_id))
    question = question_result.scalar_one_or_none()
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")

    public = snapshot["public"]
    grader = snapshot["grader"]
    evidence = snapshot["evidence"]
    question_for_engine = SimpleNamespace(
        id=question.id,
        skill_id=evidence["skill_id"],
        type=public["type"],
        options_es=public.get("options_es"),
        options_en=public.get("options_en"),
        correct_index=grader.get("correct_index"),
        guessing=evidence["guessing"],
        discrimination=evidence["discrimination"],
        elo_rating=evidence["elo_rating"],
        elo_updates=evidence["elo_updates"],
        expected_time_ms=evidence["expected_time_ms"],
        difficulty_tier=evidence["difficulty_tier"],
    )

    declared_unknown = req.declared_unknown
    if declared_unknown:
        # An explicit "I don't know" is never correct, but it is not a wrong
        # answer either: it carries no guessing and no slip, so the models below
        # treat it through a separate path.
        correct = False
    elif public["type"] in _EXEC_TYPES:
        expected = grader.get("correct_answer_es")
        if user.language == "en" and grader.get("correct_answer_en") is not None:
            expected = grader.get("correct_answer_en")
        submitted = req.answer_text if public["type"] == "fill_blank" else req.exec_output
        if expected is None or submitted is None:
            logger.warning(
                "%s question %s answered without %s — graded as wrong",
                public["type"], question.id,
                "answer_text" if public["type"] == "fill_blank" else "exec_output",
            )
            correct = False
        elif public["type"] == "fill_blank":
            correct = submitted.strip().casefold() == expected.strip().casefold()
        else:
            correct = submitted.strip() == expected.strip()
    elif public["type"] == "interactive":
        if req.widget_state is None:
            logger.warning("interactive question %s answered without widget_state — graded as wrong", question.id)
        correct = widget_checkers.check(grader.get("interactive"), req.widget_state)
    else:
        correct = req.selected_index is not None and req.selected_index == grader.get("correct_index")
    now = _now()

    state = await _get_or_create_skill_state(db, user.id, evidence["skill_id"])

    p_known_before = state.p_known
    elo_before = state.elo_rating
    fsrs_r_before = retrievability_before(state, now)
    # G1 (BUILD-08): per-skill BKT parameters before the update.
    await ensure_params(db, bkt, evidence["skill_id"])
    engine_transition: dict[str, Any] = {}
    assistance_context = None
    if session.assistance_audit_version == 1:
        # Query all prior deliveries for this learner/item, not only this
        # session: a tutor explanation requested before opening practice still
        # contaminates the later answer. The cutoff is the answer request's
        # server-receipt time, not the later engine-processing timestamp.
        # QuestionPublic omits answer keys and explanations and there are no
        # learner hint/solution delivery routes. Any future surface must emit
        # a server event before this audit version can be considered complete.
        assistance_context = await _assistance_context_at(
            db, user.id, question.id, answer_received_at
        )
    grade, expected_p = _apply_engines(
        state, question_for_engine, correct, req.response_time_ms, evidence["expected_time_ms"], now,
        source="practice", declared_unknown=declared_unknown,
        transition_out=engine_transition,
        assistance_context=assistance_context,
    )

    # Keep the reason for the question being answered before the next-question
    # selector overwrites the session field below.
    answered_selection = session.current_selection

    # --- Persist the raw response event ---
    response = Response(
        session_id=session.id,
        question_id=question.id,
        correct=correct,
        grade=grade,
        response_time_ms=req.response_time_ms,
        question_version=evidence["content_version"],
        question_snapshot=snapshot,
        declared_unknown=declared_unknown,
        event_id=req.event_id,
        p_known_before=p_known_before,
        p_known_after=state.p_known,
        elo_before=elo_before,
        elo_after=state.elo_rating,
        expected_p=expected_p,
        selection_policy=answered_selection,
        fsrs_r_before=fsrs_r_before,
        engine_transition_snapshot=engine_transition,
    )
    db.add(response)
    await db.flush()

    combo = await _current_combo(db, session.id)
    xp = _calculate_xp(correct, combo, grade)

    # Fire first_quiz_answer event on the user's very first answer ever.
    if session.questions_answered == 0:
        from app.services.analytics import (
            track as _analytics_track,  # local import to avoid cycles
        )
        await _analytics_track(db, "first_quiz_answer", user_id=user.id)

    session.questions_answered += 1
    if correct:
        session.correct_count += 1
    session.max_combo = max(session.max_combo, combo)
    session.xp_earned += xp

    level_before, streak_before = user.level, user.current_streak
    user.total_xp += xp
    user.level = _level_from_xp(user.total_xp)
    freeze_used = _update_streak(user, now)

    # Fuera de las ligas (35.4) no se crea ni se suma entrada de liga.
    league_entry = None if user.leagues_opt_out else await get_or_create_current_entry(db, user)
    if league_entry is not None:
        league_entry.xp_earned += xp

    # Cupo Free (39.4): con las preguntas nuevas del día gastadas no se sirve otra;
    # el cliente ve `next_question: null` y cierra la sesión con sus resultados.
    quota_reached = await content_quota.new_questions_left(db, user, session.mode) == 0

    # Pick the next question, avoiding every item already served in this session
    # while the skill still has others; only when they are all used up does it
    # fall back to "not the one just answered". Excluding only the last one let
    # a new learner, with a single skill unlocked, cycle over the same five.
    # Same scope the session was opened with: passing None here is how
    # «Practicar» on one module drifted to other tracks from question two.
    next_question: Question | None = None
    next_expected_p: float | None = None
    strategy = None
    pool = None
    if not quota_reached:
        candidate_skill_ids, pool = await _candidate_skill_ids(
            db, user, session.mode, session.track_id, session.skill_id,
            module_id=session.module_id, domain_id=session.domain_id,
        )
    # Con la puerta de lección cerrada no hay siguiente pregunta: el respaldo
    # de abajo (`or question.skill_id`) servía otra de la skill recién
    # respondida sin lección vista (§7 de 43.5, 2026-10-17).
    if not quota_reached and pool != "needs_lesson":
        next_skill_id, strategy = await _select_skill(db, user, candidate_skill_ids)
        next_skill_id = next_skill_id or evidence["skill_id"]
        served = set(
            (await db.execute(select(Response.question_id).where(Response.session_id == session.id)))
            .scalars()
            .all()
        ) | {question.id}
        next_question, next_expected_p = await _select_question(
            db, user, next_skill_id, exclude_question_ids=served
        )
        if next_question is None:
            next_question, next_expected_p = await _select_question(
                db, user, next_skill_id, exclude_question_ids={question.id}
            )
    next_question_public = await _to_question_public(next_question) if next_question else None
    next_question_snapshot = (
        await build_question_snapshot(db, next_question.id) if next_question else None
    )
    if next_question_snapshot is not None:
        next_question_public = QuestionPublic.model_validate(next_question_snapshot["public"])
    next_reason: SelectionReason | None = None
    if next_question:
        next_reason = SelectionReason(
            pool=pool or "",
            skill_strategy=strategy,
            difficulty_target=TARGET_SUCCESS_PROBABILITY,
            expected_p=next_expected_p,
        )

    session_accuracy = session.correct_count / max(1, session.questions_answered)

    session.current_question_id = next_question.id if next_question else None
    session.current_question_snapshot = next_question_snapshot
    session.current_selection = selection_label(next_reason) if next_reason else None
    was_due_review = (
        session.mode == "review"
        and bool(answered_selection)
        and answered_selection.startswith("spaced_repetition_due")
    )
    missions_done, badges_new = await apply_quiz_event(
        db, user, correct, xp, combo, review_due=was_due_review
    )
    events = _fx_events(
        combo=combo,
        level_before=level_before,
        level=user.level,
        streak_before=streak_before,
        streak=user.current_streak,
        missions_done=missions_done,
        badges_new=badges_new,
        freeze_used=freeze_used,
    )
    result = QuizAnswerResponse(
        correct=correct,
        correct_index=grader.get("correct_index"),
        explanation_es=grader.get("explanation_es") or "",
        explanation_en=grader.get("explanation_en") or "",
        source=evidence.get("source"),
        grade=grade,
        xp_earned=xp,
        combo=combo,
        user_elo=state.elo_rating,
        next_review=state.fsrs_due.isoformat() if state.fsrs_due else None,
        skill_mastery={evidence["skill_id"]: state.p_known},
        session_accuracy=round(session_accuracy, 4),
        next_question=next_question_public,
        next_selection_reason=next_reason,
        quota_reached=quota_reached,
        events=events,
        widget_target=(grader.get("interactive") or {}).get("target"),
    )
    response.result_snapshot = result.model_dump(mode="json")
    # Persist the learned item difficulty only if the authored item contract
    # and Elo prior still match the delivered revision; never overwrite a new edit.
    if (
        question.skill_id == evidence["skill_id"]
        and question.content_version == evidence["content_version"]
        and question.type == public["type"]
        and question.discrimination == evidence["discrimination"]
        and question.guessing == evidence["guessing"]
        and question.expected_time_ms == evidence["expected_time_ms"]
        and question.options_es == public.get("options_es")
        and question.elo_rating == evidence["elo_rating"]
        and question.elo_updates == evidence["elo_updates"]
    ):
        question.elo_rating = question_for_engine.elo_rating
        question.elo_updates = question_for_engine.elo_updates
    await db.commit()
    return result


async def end_session(db: AsyncSession, user: User, req: QuizEndRequest) -> QuizEndResponse:
    result = await db.execute(
        select(StudySession).where(StudySession.id == req.session_id, StudySession.user_id == user.id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session not found")

    now = _now()
    if session.ended_at is None:
        session.ended_at = now
        await db.commit()

    duration = int(
        (_ensure_aware(session.ended_at) - _ensure_aware(session.started_at)).total_seconds()  # type: ignore[operator]
    )
    accuracy = session.correct_count / max(1, session.questions_answered)

    return QuizEndResponse(
        total_questions=session.questions_answered,
        correct=session.correct_count,
        accuracy=round(accuracy, 4),
        max_combo=session.max_combo,
        xp_earned=session.xp_earned,
        duration_seconds=duration,
    )


async def apply_exam_evidence(
    db: AsyncSession,
    user: User,
    question: Question,
    correct: bool,
    *,
    response_time_ms: int,
    frozen: dict[str, Any] | None = None,
    transition_out: dict[str, Any] | None = None,
) -> float:
    """Feeds one exam answer to the engine exactly as a quiz answer is fed (17.2).

    This is what makes module test-out honest. The alternative — writing
    `p_known = 1.0` across the module when someone passes — would put a mastery
    figure on screen for skills the draw may never have asked about, which is
    red line 1 in the one place a learner is most likely to believe us.

    Going through BKT/Elo/FSRS instead means passing a test-out raises mastery
    exactly as far as the answers support: enough to clear
    `min_mastery_to_unlock` on the skills that were actually tested, and not one
    point further. Skills the draw never touched keep the mastery they had.

    This is only ever called for a PASSED test-out (`exams.py:submit_track_exam`
    skips it entirely on a fail, so a failed attempt never touches mastery at
    all) - but a passed attempt can still answer an individual question wrong
    while the OVERALL score clears the pass bar. A wrong answer's ordinary BKT
    update can lower `p_known` below what it was before the attempt started,
    which would mean "you proved you know this module" and "this one question
    made you look like you know less than before" are both true for the same
    skill at once (S.9, 2026-10-04). So mastery (`p_known`) is floored at its
    value before this attempt touched it; Elo and FSRS scheduling state still
    move on the true correctness of the answer, since neither is the "dominio"
    number the product shows the learner.

    Since 42.9 both rules live in `evidence_policy` ("test_out"): the floor,
    and the non-practice cap — a test-out alone never reaches "dominada", and
    never counts towards the practice evidence the gate asks for (ADR-63 §3).

    No `Response` row is written and no XP is awarded: an exam is an assessment,
    not a study session, and counting it as both would inflate streaks and the
    answered-question totals that the analytics of 5.4 report.

    Returns the skill's mastery after the update.
    """
    # A timed exam passes the exact item parameters and skill mapping captured
    # at delivery. The lightweight proxy is deliberately not attached to the ORM:
    # an old sitting must not overwrite a newly edited question's live Elo state.
    if frozen is not None:
        evidence = frozen["evidence"]
        public = frozen["public"]
        question_for_engine = SimpleNamespace(
            id=question.id,
            skill_id=evidence["skill_id"],
            type=public["type"],
            options_es=public.get("options_es"),
            options_en=public.get("options_en"),
            correct_index=frozen["grader"]["correct_index"],
            guessing=evidence["guessing"],
            discrimination=evidence["discrimination"],
            elo_rating=evidence["elo_rating"],
            elo_updates=evidence["elo_updates"],
            expected_time_ms=evidence["expected_time_ms"],
            difficulty_tier=evidence["difficulty_tier"],
        )
    else:
        question_for_engine = question
    state = await _get_or_create_skill_state(db, user.id, question_for_engine.skill_id)
    # G1 (BUILD-08): per-skill BKT parameters before the update.
    await ensure_params(db, bkt, question_for_engine.skill_id)
    _apply_engines(
        state, question_for_engine, correct, response_time_ms,
        question_for_engine.expected_time_ms, _now(), source="test_out",
        transition_out=transition_out,
    )
    return state.p_known
