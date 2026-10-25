"""Unit tests for the quiz service internals.

The integration tests exercise the endpoints; these pin the decision logic the
endpoints delegate to — the BKT prerequisite gate that enforces "7 tracks
lineales, no hay atajos", the streak rules (which must never punish unfairly),
and the FSRS grade/XP mapping.
"""

from __future__ import annotations

import random
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event

from app.core.config import settings
from app.models.content import Domain, Module, Question, Skill, Track
from app.models.lesson_completion import LessonCompletion
from app.models.user import User, UserSkillState
from app.schemas.session import FxEvent
from app.services.quiz import (
    _calculate_xp,
    _candidate_skill_ids,
    _current_combo,
    _ensure_aware,
    _fx_events,
    _grade_from_response,
    _is_module_unlocked,
    _level_from_xp,
    _select_question,
    _select_skill,
    _update_streak,
    _weighted_choice,
)

NOW = datetime(2026, 3, 10, 9, 0, 0, tzinfo=UTC)


# ── fixtures ──────────────────────────────────────────────────────────────────


async def build_track(
    db,
    track_id: str = "trkA",
    *,
    n_modules: int = 2,
    skills_per_module: int = 2,
    unlock: float = 0.7,
) -> list[Module]:
    track = Track(id=track_id, name_es="T", name_en="T", order=1)
    db.add(track)
    modules: list[Module] = []
    for m in range(n_modules):
        module = Module(
            id=f"{track_id}_m{m}",
            track_id=track_id,
            name_es="M",
            name_en="M",
            order=m,
            min_mastery_to_unlock=unlock,
        )
        db.add(module)
        modules.append(module)
        for s in range(skills_per_module):
            db.add(
                Skill(
                    id=f"{track_id}_m{m}_s{s}",
                    module_id=module.id,
                    name_es="S",
                    name_en="S",
                    order=s,
                )
            )
    await db.commit()
    return modules


async def set_mastery(db, user_id: uuid.UUID, skill_id: str, p_known: float) -> None:
    # 42.6: «dominada» pide además 7 respuestas de práctica (ADR-63 §3).
    db.add(UserSkillState(
        user_id=user_id, skill_id=skill_id, p_known=p_known, attempts=7, practice_attempts=7,
    ))
    await db.commit()


async def mark_lesson_seen(db, user_id: uuid.UUID, *skill_ids: str) -> None:
    """32.4: el estudio de un skill exige haber visto su lección primero."""
    for skill_id in skill_ids:
        db.add(LessonCompletion(user_id=user_id, skill_id=skill_id))
    await db.commit()


@contextmanager
def count_sql_statements(db_engine):
    """Counts every statement actually sent to the DB cursor during the
    `with` block (I.4, 2026-10-04) — the only direct way to prove a query
    count does NOT grow with the number of modules, rather than inferring
    it from how long the call takes."""
    count = 0

    def _tick(*_args, **_kwargs):
        nonlocal count
        count += 1

    sync_engine = db_engine.sync_engine
    event.listen(sync_engine, "before_cursor_execute", _tick)
    counter = {"n": 0}
    try:
        yield counter
    finally:
        event.remove(sync_engine, "before_cursor_execute", _tick)
        counter["n"] = count


# ── _ensure_aware ─────────────────────────────────────────────────────────────


class TestEnsureAware:
    def test_none_passes_through(self) -> None:
        assert _ensure_aware(None) is None

    def test_naive_becomes_utc(self) -> None:
        got = _ensure_aware(datetime(2026, 1, 1, 12, 0, 0))  # noqa: DTZ001 — a naive datetime is the input under test
        assert got is not None
        assert got.tzinfo is UTC

    def test_aware_is_left_alone(self) -> None:
        original = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
        assert _ensure_aware(original) is original

    def test_result_is_subtractable_from_an_aware_now(self) -> None:
        # The exact crash this helper exists to prevent (SQLite returns naive).
        delta = NOW - _ensure_aware(datetime(2026, 3, 9, 9, 0, 0))  # type: ignore[operator]  # noqa: DTZ001 — naive on purpose
        assert delta == timedelta(days=1)


# ── _grade_from_response ──────────────────────────────────────────────────────


class TestGradeFromResponse:
    def test_wrong_is_always_again(self) -> None:
        assert _grade_from_response(False, 1, 15000) == 1
        assert _grade_from_response(False, 999999, 15000) == 1

    def test_fast_correct_is_easy(self) -> None:
        assert _grade_from_response(True, 4_000, 15_000) == 4  # ratio 0.27

    def test_within_expected_is_good(self) -> None:
        assert _grade_from_response(True, 4_500, 15_000) == 3  # ratio 0.30
        assert _grade_from_response(True, 14_999, 15_000) == 3

    def test_slow_correct_is_hard(self) -> None:
        assert _grade_from_response(True, 15_000, 15_000) == 2
        assert _grade_from_response(True, 60_000, 15_000) == 2

    def test_zero_expected_time_does_not_divide_by_zero(self) -> None:
        assert _grade_from_response(True, 5_000, 0) == 2

    def test_negative_expected_time_is_clamped(self) -> None:
        assert _grade_from_response(True, 5_000, -100) == 2


# ── _calculate_xp / _level_from_xp ────────────────────────────────────────────


class TestCalculateXp:
    def test_wrong_answer_still_earns_a_little(self) -> None:
        assert _calculate_xp(False, 20, 4) == 3

    @pytest.mark.parametrize(
        ("combo", "expected"), [(0, 10), (2, 10), (3, 20), (6, 20), (7, 30), (14, 30), (15, 50)]
    )
    def test_combo_tiers(self, combo: int, expected: int) -> None:
        assert _calculate_xp(True, combo, 3) == expected

    def test_easy_grade_adds_speed_bonus(self) -> None:
        assert _calculate_xp(True, 0, 4) == 15
        assert _calculate_xp(True, 15, 4) == 55

    def test_no_bonus_for_grades_other_than_easy(self) -> None:
        assert _calculate_xp(True, 0, 2) == 10
        assert _calculate_xp(True, 0, 3) == 10


class TestLevelFromXp:
    @pytest.mark.parametrize(
        ("xp", "level"), [(0, 1), (1, 1), (499, 1), (500, 2), (999, 2), (1000, 3), (5000, 11)]
    )
    def test_levels(self, xp: int, level: int) -> None:
        assert _level_from_xp(xp) == level

    def test_never_below_one(self) -> None:
        assert _level_from_xp(-100) >= 1


# ── _update_streak ────────────────────────────────────────────────────────────


def make_user(**over: object) -> User:
    u = User(
        id=uuid.uuid4(),
        email="s@w.test",
        username="s",
        hashed_password="x",
        display_name="S",
        language="es",
    )
    u.current_streak = 0
    u.max_streak = 0
    u.streak_freeze_available = 0
    u.last_active = None
    for k, v in over.items():
        setattr(u, k, v)
    return u


class TestUpdateStreak:
    def test_first_ever_session_starts_at_one(self) -> None:
        u = make_user()
        _update_streak(u, NOW)
        assert u.current_streak == 1
        assert u.max_streak == 1
        assert u.last_active == NOW

    def test_second_session_same_day_does_not_double_count(self) -> None:
        u = make_user(last_active=NOW - timedelta(hours=3), current_streak=4, max_streak=4)
        _update_streak(u, NOW)
        assert u.current_streak == 4

    def test_consecutive_day_increments(self) -> None:
        u = make_user(last_active=NOW - timedelta(days=1), current_streak=4, max_streak=4)
        _update_streak(u, NOW)
        assert u.current_streak == 5
        assert u.max_streak == 5

    def test_two_day_gap_without_freeze_resets(self) -> None:
        # Jueves con último día el martes: misma semana ISO, no hay comodín nuevo.
        thursday = NOW + timedelta(days=2)
        u = make_user(last_active=NOW, current_streak=9, max_streak=9)
        _update_streak(u, thursday)
        assert u.current_streak == 1
        assert u.max_streak == 9  # the record is kept, not erased

    def test_new_week_gives_back_one_free_freeze(self) -> None:
        # NOW es martes; el domingo anterior es otra semana ISO: el lunes llegó
        # un comodín gratis y cubre el lunes perdido.
        u = make_user(last_active=NOW - timedelta(days=2), current_streak=9, max_streak=9)
        _update_streak(u, NOW)
        assert u.current_streak == 10
        assert u.streak_freeze_available == 0

    def test_weekly_freeze_does_not_stack(self) -> None:
        u = make_user(last_active=NOW - timedelta(days=1), current_streak=3, streak_freeze_available=1)
        _update_streak(u, NOW)  # lunes → martes, cruza semana, ya tenía uno
        assert u.streak_freeze_available == 1

    def test_weekly_refill_keeps_bought_freezes(self) -> None:
        u = make_user(last_active=NOW - timedelta(days=1), current_streak=3, streak_freeze_available=3)
        _update_streak(u, NOW)
        assert u.streak_freeze_available == 3

    def test_no_refill_inside_the_same_week(self) -> None:
        u = make_user(last_active=NOW, current_streak=3, streak_freeze_available=0)
        _update_streak(u, NOW + timedelta(days=1))
        assert u.streak_freeze_available == 0

    def test_two_day_gap_spends_a_freeze_and_keeps_the_streak(self) -> None:
        u = make_user(
            last_active=NOW - timedelta(days=2),
            current_streak=9,
            max_streak=9,
            streak_freeze_available=1,
        )
        _update_streak(u, NOW)
        assert u.current_streak == 10
        assert u.streak_freeze_available == 0

    def test_freeze_does_not_cover_a_three_day_gap(self) -> None:
        u = make_user(
            last_active=NOW - timedelta(days=3),
            current_streak=9,
            max_streak=9,
            streak_freeze_available=1,
        )
        _update_streak(u, NOW)
        assert u.current_streak == 1
        assert u.streak_freeze_available == 1  # not spent on a lost cause

    def test_max_streak_never_decreases(self) -> None:
        u = make_user(last_active=NOW - timedelta(days=30), current_streak=30, max_streak=30)
        _update_streak(u, NOW)
        assert u.max_streak == 30


# ── _weighted_choice ──────────────────────────────────────────────────────────


class TestWeightedChoice:
    def test_single_item(self) -> None:
        assert _weighted_choice(["a"], [1.0]) == "a"

    def test_zero_weights_fall_back_to_uniform(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(random, "choice", lambda seq: seq[0])
        assert _weighted_choice(["a", "b"], [0.0, 0.0]) == "a"

    def test_negative_total_falls_back_to_uniform(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(random, "choice", lambda seq: seq[-1])
        assert _weighted_choice(["a", "b"], [-1.0, -1.0]) == "b"

    def test_first_bucket_selected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(random, "random", lambda: 0.0)
        assert _weighted_choice(["a", "b", "c"], [1.0, 1.0, 1.0]) == "a"

    def test_last_bucket_selected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(random, "random", lambda: 0.999999)
        assert _weighted_choice(["a", "b", "c"], [1.0, 1.0, 1.0]) == "c"

    def test_heavier_weight_wins_more_often(self) -> None:
        random.seed(1234)
        picks = [_weighted_choice(["rare", "common"], [1.0, 9.0]) for _ in range(400)]
        assert picks.count("common") > picks.count("rare")

    def test_always_returns_a_member_of_items(self) -> None:
        random.seed(7)
        for _ in range(100):
            assert _weighted_choice(["a", "b", "c"], [0.1, 0.5, 0.4]) in {"a", "b", "c"}


# ── _is_module_unlocked — the "no hay atajos" gate ────────────────────────────


class TestIsModuleUnlocked:
    @pytest.mark.asyncio
    async def test_first_module_is_always_open(self, db_session, user: User) -> None:
        modules = await build_track(db_session)
        assert await _is_module_unlocked(db_session, user.id, modules[0]) is True

    @pytest.mark.asyncio
    async def test_second_module_is_locked_for_a_new_user(self, db_session, user: User) -> None:
        modules = await build_track(db_session)
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is False

    @pytest.mark.asyncio
    async def test_unlocks_when_previous_average_clears_threshold(
        self, db_session, user: User
    ) -> None:
        modules = await build_track(db_session, unlock=0.7)
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.8)
        await set_mastery(db_session, user.id, "trkA_m0_s1", 0.9)
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is True

    @pytest.mark.asyncio
    async def test_stays_locked_when_average_falls_short(self, db_session, user: User) -> None:
        modules = await build_track(db_session, unlock=0.7)
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.6)
        await set_mastery(db_session, user.id, "trkA_m0_s1", 0.6)
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is False

    @pytest.mark.asyncio
    async def test_unattempted_skills_count_as_zero(self, db_session, user: User) -> None:
        """One mastered skill must not unlock a module whose other skill was
        never touched — that would be the shortcut the design forbids."""
        modules = await build_track(db_session, unlock=0.7)
        await set_mastery(db_session, user.id, "trkA_m0_s0", 1.0)
        # s1 has no state at all -> padded to 0.0 -> average 0.5 < 0.7
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is False

    @pytest.mark.asyncio
    async def test_threshold_is_inclusive(self, db_session, user: User) -> None:
        modules = await build_track(db_session, unlock=0.7)
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.7)
        await set_mastery(db_session, user.id, "trkA_m0_s1", 0.7)
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is True

    @pytest.mark.asyncio
    async def test_missing_previous_module_opens_the_gate(self, db_session, user: User) -> None:
        # order 5 with no order-4 sibling: don't strand the user behind a hole.
        track = Track(id="trkB", name_es="T", name_en="T", order=2)
        db_session.add(track)
        orphan = Module(
            id="trkB_m5", track_id="trkB", name_es="M", name_en="M", order=5,
            min_mastery_to_unlock=0.7,
        )
        db_session.add(orphan)
        await db_session.commit()
        assert await _is_module_unlocked(db_session, user.id, orphan) is True

    @pytest.mark.asyncio
    async def test_previous_module_without_skills_opens_the_gate(
        self, db_session, user: User
    ) -> None:
        track = Track(id="trkC", name_es="T", name_en="T", order=3)
        db_session.add(track)
        empty = Module(
            id="trkC_m0", track_id="trkC", name_es="M", name_en="M", order=0,
            min_mastery_to_unlock=0.7,
        )
        second = Module(
            id="trkC_m1", track_id="trkC", name_es="M", name_en="M", order=1,
            min_mastery_to_unlock=0.7,
        )
        db_session.add_all([empty, second])
        await db_session.commit()
        assert await _is_module_unlocked(db_session, user.id, second) is True

    @pytest.mark.asyncio
    async def test_negative_order_is_treated_as_first(self, db_session, user: User) -> None:
        track = Track(id="trkD", name_es="T", name_en="T", order=4)
        db_session.add(track)
        weird = Module(
            id="trkD_mneg", track_id="trkD", name_es="M", name_en="M", order=-1,
            min_mastery_to_unlock=0.7,
        )
        db_session.add(weird)
        await db_session.commit()
        assert await _is_module_unlocked(db_session, user.id, weird) is True

    @pytest.mark.asyncio
    async def test_another_users_mastery_does_not_unlock_your_module(
        self, db_session, user: User
    ) -> None:
        modules = await build_track(db_session, unlock=0.7)
        stranger = uuid.uuid4()
        await set_mastery(db_session, stranger, "trkA_m0_s0", 1.0)
        await set_mastery(db_session, stranger, "trkA_m0_s1", 1.0)
        assert await _is_module_unlocked(db_session, user.id, modules[1]) is False


# ── _candidate_skill_ids ──────────────────────────────────────────────────────


class TestCandidateSkillIds:
    @pytest.mark.asyncio
    async def test_explicit_skill_short_circuits(self, db_session, user: User) -> None:
        await mark_lesson_seen(db_session, user.id, "whatever")
        got, reason = await _candidate_skill_ids(db_session, user, "study", None, "whatever")
        assert got == ["whatever"]
        assert reason == "skill_pinned"

    @pytest.mark.asyncio
    async def test_explicit_skill_without_lesson_needs_lesson(
        self, db_session, user: User
    ) -> None:
        """32.4: pedir un skill_id de estudio sin haber visto su lección se bloquea."""
        got, reason = await _candidate_skill_ids(db_session, user, "study", None, "whatever")
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_study_mode_returns_only_unlocked_skills(
        self, db_session, user: User
    ) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1")
        got, reason = await _candidate_skill_ids(db_session, user, "study", "trkA", None)
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}  # module 1 still locked
        assert reason == "low_mastery"

    @pytest.mark.asyncio
    async def test_study_mode_without_any_lesson_seen_needs_lesson(
        self, db_session, user: User
    ) -> None:
        """32.4: un módulo desbloqueado pero sin lección abierta no da preguntas."""
        await build_track(db_session)
        got, reason = await _candidate_skill_ids(db_session, user, "study", "trkA", None)
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_study_mode_only_offers_skills_with_a_seen_lesson(
        self, db_session, user: User
    ) -> None:
        """32.4: con solo una lección vista, el otro skill del módulo queda fuera."""
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0")
        got, reason = await _candidate_skill_ids(db_session, user, "study", "trkA", None)
        assert got == ["trkA_m0_s0"]
        assert reason == "low_mastery"

    @pytest.mark.asyncio
    async def test_study_mode_practice_alone_is_gated(
        self, db_session, user: User
    ) -> None:
        """43.5 (ADR-65 D7): practicar ya no cuenta como lección vista. El
        historial de antes del bloqueo (2026-09-30) lo rellena la migración
        `20261017_lesson_backfill` en `lesson_completions`."""
        await build_track(db_session)
        db_session.add(UserSkillState(user_id=user.id, skill_id="trkA_m0_s1", attempts=4))
        await db_session.commit()
        got, reason = await _candidate_skill_ids(db_session, user, "study", None, None)
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_module_id_limits_to_that_module_and_respects_unlock(
        self, db_session, user: User
    ) -> None:
        """Hoy por módulos (2026-10-26): «Practicar» en la fila de un módulo pide
        solo sus skills. Un módulo bloqueado no da nada, igual que sin acotar."""
        await build_track(db_session)
        await mark_lesson_seen(
            db_session, user.id, "trkA_m0_s0", "trkA_m0_s1", "trkA_m1_s0", "trkA_m1_s1"
        )
        got, reason = await _candidate_skill_ids(
            db_session, user, "study", "trkA", None, module_id="trkA_m0"
        )
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}
        assert reason == "low_mastery"
        got, reason = await _candidate_skill_ids(
            db_session, user, "study", "trkA", None, module_id="trkA_m1"
        )
        assert (got, reason) == ([], "no_skills")

    @pytest.mark.asyncio
    async def test_domain_id_limits_to_skills_of_that_exam_domain(
        self, db_session, user: User
    ) -> None:
        """Hoy por dominios (2026-10-26): la fila de un dominio del examen practica
        solo las skills que puntúan en él; un dominio sin skills desbloqueadas, nada."""
        await build_track(db_session)
        db_session.add(Domain(id="domX", track_id="trkA", name_es="X", name_en="X", weight_pct=60, order=1))
        db_session.add(Domain(id="domY", track_id="trkA", name_es="Y", name_en="Y", weight_pct=40, order=2))
        skill = await db_session.get(Skill, "trkA_m0_s0")
        skill.domain_id = "domX"
        other = await db_session.get(Skill, "trkA_m1_s0")  # módulo 1: bloqueado
        other.domain_id = "domY"
        await db_session.commit()
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1", "trkA_m1_s0")
        got, reason = await _candidate_skill_ids(
            db_session, user, "study", "trkA", None, domain_id="domX"
        )
        assert (got, reason) == (["trkA_m0_s0"], "low_mastery")
        got, reason = await _candidate_skill_ids(
            db_session, user, "study", "trkA", None, domain_id="domY"
        )
        assert (got, reason) == ([], "no_skills")

    @pytest.mark.asyncio
    async def test_review_mode_keeps_the_module_and_domain_scope(
        self, db_session, user: User
    ) -> None:
        """Verificador §7 de 47.10: en modo review los repasos vencidos salían antes
        del filtro de módulo/dominio, así que `module_id` devolvía skills de otros
        módulos. El alcance manda también sobre los vencidos."""
        from datetime import UTC, datetime, timedelta

        await build_track(db_session)
        db_session.add(Domain(id="domX", track_id="trkA", name_es="X", name_en="X", weight_pct=100, order=1))
        (await db_session.get(Skill, "trkA_m0_s0")).domain_id = "domX"
        past = datetime.now(UTC) - timedelta(days=1)
        db_session.add_all([
            UserSkillState(user_id=user.id, skill_id="trkA_m0_s0", attempts=3, fsrs_due=past),
            UserSkillState(user_id=user.id, skill_id="trkA_m1_s0", attempts=3, fsrs_due=past),
        ])
        await db_session.commit()
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m1_s0")

        got, reason = await _candidate_skill_ids(db_session, user, "review", "trkA", None)
        assert (set(got), reason) == ({"trkA_m0_s0", "trkA_m1_s0"}, "spaced_repetition_due")
        got, reason = await _candidate_skill_ids(
            db_session, user, "review", "trkA", None, module_id="trkA_m1"
        )
        assert (got, reason) == (["trkA_m1_s0"], "spaced_repetition_due")
        got, reason = await _candidate_skill_ids(
            db_session, user, "review", "trkA", None, domain_id="domX"
        )
        assert (got, reason) == (["trkA_m0_s0"], "spaced_repetition_due")

    @pytest.mark.asyncio
    async def test_no_content_returns_empty(self, db_session, user: User) -> None:
        got, reason = await _candidate_skill_ids(db_session, user, "study", None, None)
        assert got == []
        assert reason == "no_skills"

    @pytest.mark.asyncio
    async def test_track_filter_excludes_other_tracks(self, db_session, user: User) -> None:
        await build_track(db_session, "trkA")
        await build_track(db_session, "trkB")
        await mark_lesson_seen(db_session, user.id, "trkB_m0_s0", "trkB_m0_s1")
        got, _ = await _candidate_skill_ids(db_session, user, "study", "trkB", None)
        assert got  # not vacuously true: real candidates came back
        assert all(sid.startswith("trkB") for sid in got)

    @pytest.mark.asyncio
    async def test_mastered_skills_are_dropped(self, db_session, user: User) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1")
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.99)
        got, reason = await _candidate_skill_ids(db_session, user, "study", "trkA", None)
        assert got == ["trkA_m0_s1"]
        assert reason == "low_mastery"

    @pytest.mark.asyncio
    async def test_all_mastered_falls_back_to_everything(self, db_session, user: User) -> None:
        """Never hand the selector an empty pool just because the user is good."""
        await build_track(db_session, n_modules=1)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1")
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.99)
        await set_mastery(db_session, user.id, "trkA_m0_s1", 0.99)
        got, reason = await _candidate_skill_ids(db_session, user, "study", "trkA", None)
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}
        assert reason == "all_mastered"

    @pytest.mark.asyncio
    async def test_review_mode_returns_due_skills(self, db_session, user: User) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0")
        db_session.add(
            UserSkillState(
                user_id=user.id,
                skill_id="trkA_m0_s0",
                p_known=0.5,
                fsrs_due=datetime.now(UTC) - timedelta(days=1),
            )
        )
        await db_session.commit()
        got, reason = await _candidate_skill_ids(db_session, user, "review", None, None)
        assert got == ["trkA_m0_s0"]
        assert reason == "spaced_repetition_due"

    @pytest.mark.asyncio
    async def test_review_mode_does_not_serve_a_due_skill_without_its_lesson(
        self, db_session, user: User
    ) -> None:
        """§7 de 43.5 (dueño, 2026-10-17, sin excepción): un repaso vencido de
        una skill cuya lección no se ha visto no se sirve. El repaso vencido
        puede venir de un simulacro respondido sin lección."""
        await build_track(db_session)
        db_session.add(
            UserSkillState(
                user_id=user.id,
                skill_id="trkA_m0_s0",
                p_known=0.5,
                fsrs_due=datetime.now(UTC) - timedelta(days=1),
            )
        )
        await db_session.commit()
        got, reason = await _candidate_skill_ids(db_session, user, "review", None, None)
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_exam_mode_without_any_lesson_seen_needs_lesson(
        self, db_session, user: User
    ) -> None:
        """§7 de 43.5: el simulacro también es práctica; sin lección, no."""
        await build_track(db_session)
        got, reason = await _candidate_skill_ids(db_session, user, "exam", "trkA", None)
        assert got == []
        assert reason == "needs_lesson"
        got, reason = await _candidate_skill_ids(db_session, user, "exam", None, "trkA_m0_s0")
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_exam_mode_offers_only_skills_with_a_seen_lesson(
        self, db_session, user: User
    ) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s1")
        got, _ = await _candidate_skill_ids(db_session, user, "exam", "trkA", None)
        assert got == ["trkA_m0_s1"]

    @pytest.mark.asyncio
    async def test_placement_mode_stays_open_without_lessons(
        self, db_session, user: User
    ) -> None:
        """La prueba de nivel es la que desbloquea práctica sin lección (H.60):
        exigirle lección la haría imposible en el onboarding."""
        await build_track(db_session)
        got, _ = await _candidate_skill_ids(db_session, user, "placement", "trkA", None)
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}

    @pytest.mark.asyncio
    async def test_review_mode_falls_through_when_nothing_is_due(
        self, db_session, user: User
    ) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1")
        got, _ = await _candidate_skill_ids(db_session, user, "review", "trkA", None)
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}

    @pytest.mark.asyncio
    async def test_review_mode_ignores_future_due_dates(self, db_session, user: User) -> None:
        await build_track(db_session)
        await mark_lesson_seen(db_session, user.id, "trkA_m0_s0", "trkA_m0_s1")
        db_session.add(
            UserSkillState(
                user_id=user.id,
                skill_id="trkA_m0_s0",
                p_known=0.5,
                fsrs_due=datetime.now(UTC) + timedelta(days=5),
            )
        )
        await db_session.commit()
        got, _ = await _candidate_skill_ids(db_session, user, "review", "trkA", None)
        assert set(got) == {"trkA_m0_s0", "trkA_m0_s1"}  # fell through to study

    @pytest.mark.asyncio
    async def test_review_mode_falls_through_to_needs_lesson(
        self, db_session, user: User
    ) -> None:
        """32.4: sin nada pendiente de repaso, cae a estudio -- y ese también exige lección."""
        await build_track(db_session)
        got, reason = await _candidate_skill_ids(db_session, user, "review", "trkA", None)
        assert got == []
        assert reason == "needs_lesson"

    @pytest.mark.asyncio
    async def test_query_count_does_not_grow_with_the_number_of_modules(
        self, db_session, db_engine, user: User
    ) -> None:
        """I.4, 2026-10-04: `_is_module_unlocked` used to run once PER MODULE,
        each call its own 1-3 queries (previous module, its skills, the
        user's p_known) -- up to 3N queries for an N-module track on every
        /quiz/start and /quiz/answer. A 10-module track must not cost
        meaningfully more queries than a 2-module one."""
        async def candidate_query_count(n_modules: int) -> int:
            track_id = f"trk_n{n_modules}"
            modules = await build_track(db_session, track_id, n_modules=n_modules, skills_per_module=2)
            # Mastery on every skill of every module but the last, so every
            # module but the first actually exercises the full unlock
            # computation (the path with real queries to batch), not the
            # "no previous module" shortcut.
            for module in modules[:-1]:
                await set_mastery(db_session, user.id, f"{module.id}_s0", 1.0)
                await set_mastery(db_session, user.id, f"{module.id}_s1", 1.0)
            await mark_lesson_seen(
                db_session, user.id, *(f"{m.id}_s{s}" for m in modules for s in range(2))
            )
            with count_sql_statements(db_engine) as counter:
                await _candidate_skill_ids(db_session, user, "study", track_id, None)
            return counter["n"]

        small = await candidate_query_count(2)
        large = await candidate_query_count(10)
        assert large == small, (
            f"query count grew from {small} (2 modules) to {large} (10 modules) - "
            "looks like the per-module N+1 is back"
        )


# ── _select_skill ─────────────────────────────────────────────────────────────


class TestSelectSkill:
    @pytest.mark.asyncio
    async def test_empty_pool_returns_none(self, db_session, user: User) -> None:
        got, reason = await _select_skill(db_session, user, [])
        assert got is None
        assert reason == "no_candidates"

    @pytest.mark.asyncio
    async def test_single_candidate_short_circuits(self, db_session, user: User) -> None:
        got, reason = await _select_skill(db_session, user, ["only"])
        assert got == "only"
        assert reason == "single_candidate"

    @pytest.mark.asyncio
    async def test_returns_a_candidate(self, db_session, user: User) -> None:
        await build_track(db_session)
        got, _ = await _select_skill(db_session, user, ["trkA_m0_s0", "trkA_m0_s1"])
        assert got in {"trkA_m0_s0", "trkA_m0_s1"}

    @pytest.mark.asyncio
    async def test_weaker_skill_is_favoured(self, db_session, user: User) -> None:
        await build_track(db_session)
        await set_mastery(db_session, user.id, "trkA_m0_s0", 0.05)
        await set_mastery(db_session, user.id, "trkA_m0_s1", 0.95)
        random.seed(99)
        picks = [
            (await _select_skill(db_session, user, ["trkA_m0_s0", "trkA_m0_s1"]))[0]
            for _ in range(60)
        ]
        assert picks.count("trkA_m0_s0") > picks.count("trkA_m0_s1")


# ── SelectionReason contract (32.3) ──────────────────────────────────────────


class TestSelectionReasonContract:
    def test_quiz_start_response_has_selection_reason(self) -> None:
        from app.schemas.session import QuizStartResponse, SelectionReason

        fields = QuizStartResponse.model_fields
        assert "selection_reason" in fields
        assert fields["selection_reason"].annotation == SelectionReason | None

    def test_quiz_answer_response_has_next_selection_reason(self) -> None:
        from app.schemas.session import QuizAnswerResponse, SelectionReason

        fields = QuizAnswerResponse.model_fields
        assert "next_selection_reason" in fields
        assert fields["next_selection_reason"].annotation == SelectionReason | None

    def test_selection_reason_fields(self) -> None:
        from app.schemas.session import SelectionReason

        reason = SelectionReason(pool="low_mastery", skill_strategy="dkt_prediction",
                                 difficulty_target=0.75, expected_p=0.68)
        d = reason.model_dump()
        assert d == {"pool": "low_mastery", "skill_strategy": "dkt_prediction",
                     "difficulty_target": 0.75, "expected_p": 0.68}

    def test_selection_reason_optional_fields(self) -> None:
        from app.schemas.session import SelectionReason

        reason = SelectionReason(pool="skill_pinned")
        d = reason.model_dump()
        assert d["pool"] == "skill_pinned"
        assert d["skill_strategy"] is None
        assert d["difficulty_target"] is None
        assert d["expected_p"] is None


# ── _current_combo ────────────────────────────────────────────────────────────


class TestCurrentCombo:
    @pytest.mark.asyncio
    async def test_no_responses_is_zero(self, db_session) -> None:
        assert await _current_combo(db_session, uuid.uuid4()) == 0


# ── 37.18: reserved mock-exam pool never surfaces in practice/review ─────────


class TestReservedPoolExcludedFromSelection:
    """ADR-53 §4: `pool == "simulacro"` is a bank reserved for mock exams —
    `_select_question` is the one function `start_session` uses for both
    practice and spaced review, so this is the whole practice/review half of
    the 37.18 invariant. `test_mock_exam.py` covers the other half (a mock
    exam only draws from the reserved pool)."""

    @staticmethod
    async def _seed(db, skill_id: str) -> None:
        track = Track(id="trkPool", name_es="T", name_en="T", order=1)
        db.add(track)
        module = Module(id="modPool", track_id="trkPool", name_es="M", name_en="M", order=0)
        db.add(module)
        db.add(Skill(id=skill_id, module_id="modPool", name_es="S", name_en="S", order=0))
        db.add(
            Question(
                id="q_practica",
                skill_id=skill_id,
                type="mcq",
                question_es="p", question_en="p",
                options_es=["a", "b"], options_en=["a", "b"],
                correct_index=0,
                pool="practica",
            )
        )
        db.add(
            Question(
                id="q_simulacro",
                skill_id=skill_id,
                type="mcq",
                question_es="s", question_en="s",
                options_es=["a", "b"], options_en=["a", "b"],
                correct_index=0,
                pool="simulacro",
            )
        )
        await db.commit()

    @pytest.mark.asyncio
    @pytest.mark.parametrize("flag", [True, False])
    async def test_reserved_question_is_never_returned_regardless_of_the_flag(
        self, db_session, user: User, monkeypatch: pytest.MonkeyPatch, flag: bool
    ) -> None:
        """The exclusion is unconditional (37.18 correction): practice and
        review must never leak a reserved question into duels, placement,
        the track final exam, or here — whatever MOCK_EXAM_RESERVED_POOL_ENABLED
        is set to. That flag only gates mock_exam.py's "draw only from the
        reserved pool" requirement, which is the opposite direction."""
        monkeypatch.setattr(settings, "MOCK_EXAM_RESERVED_POOL_ENABLED", flag)
        skill_id = f"skPool{flag}"
        await self._seed(db_session, skill_id)
        seen: set[str] = set()
        for _ in range(20):
            question, _ = await _select_question(db_session, user, skill_id)
            assert question is not None
            seen.add(question.id)
        assert seen == {"q_practica"}


# ── 46.11: el comodín gastado lo dice el servidor ────────────────────────────


class TestStreakFreezeUsed:
    def test_update_streak_dice_si_gasto_un_comodin(self) -> None:
        # Martes con último día el domingo de la semana anterior: llega el comodín
        # semanal y se gasta en el lunes perdido. El saldo queda igual (0 → 1 → 0):
        # por eso el aviso sale de `_update_streak`, no de comparar saldos.
        u = make_user(last_active=NOW - timedelta(days=2), current_streak=9, max_streak=9)
        assert _update_streak(u, NOW) is True
        assert u.streak_freeze_available == 0

    def test_sin_hueco_no_se_gasta_nada(self) -> None:
        u = make_user(last_active=NOW - timedelta(days=1), current_streak=4, streak_freeze_available=2)
        assert _update_streak(u, NOW) is False
        assert u.streak_freeze_available == 2

    def test_evento_streak_freeze_used(self) -> None:
        common: dict[str, object] = {
            "combo": 0, "level_before": 1, "level": 1, "streak_before": 9, "streak": 10,
            "missions_done": [], "badges_new": [],
        }
        assert _fx_events(**common, freeze_used=True) == [  # type: ignore[arg-type]
            FxEvent(type="streak_freeze_used", payload={"days": 10})
        ]
        assert _fx_events(**common, freeze_used=False) == []  # type: ignore[arg-type]


# ── /quiz/start acotado por módulo o dominio (Hoy por dominios, 2026-10-26) ───


@pytest.mark.asyncio
async def test_quiz_start_rejects_more_than_one_scope(client, auth_headers) -> None:
    """`skill_id`, `module_id` y `domain_id` se excluyen: dos a la vez es un error
    del cliente, no una elección del servidor."""
    for body in (
        {"skill_id": "s", "module_id": "m"},
        {"skill_id": "s", "domain_id": "d"},
        {"module_id": "m", "domain_id": "d"},
    ):
        res = await client.post("/api/v1/quiz/start", json=body, headers=auth_headers)
        assert res.status_code == 422, body


async def _seed_scoped_track(db) -> None:
    """`trkA` con módulo 0 dominado (desbloquea el 1), lecciones vistas en los
    cuatro skills, dos preguntas por skill y un dominio `dom_a` que cubre solo
    los skills del módulo 0.

    Con el módulo 0 dominado, sin alcance el candidato son los skills NO
    dominados (módulo 1): una sesión que pierda el alcance se sale de él de
    forma determinista, sin depender del azar de `_select_skill`.
    """
    await build_track(db)
    db.add(Domain(id="dom_a", track_id="trkA", name_es="D", name_en="D", weight_pct=100.0, order=0))
    await db.flush()
    for sid in ("trkA_m0_s0", "trkA_m0_s1"):
        skill = await db.get(Skill, sid)
        assert skill is not None
        skill.domain_id = "dom_a"
    for m in (0, 1):
        for s in (0, 1):
            for i in (1, 2):
                db.add(Question(
                    id=f"q_scope_m{m}s{s}_{i}",
                    skill_id=f"trkA_m{m}_s{s}",
                    type="mcq",
                    difficulty_tier="easy",
                    question_es=f"P{m}{s}{i}", question_en=f"Q{m}{s}{i}",
                    options_es=["a", "b"], options_en=["a", "b"],
                    correct_index=0,
                    explanation_es="e", explanation_en="e",
                    source="test",
                    elo_rating=1200.0,
                ))
    await db.commit()


async def _answer_chain(client, auth_headers, db, user, body: dict, rounds: int = 4) -> tuple[str, list[str]]:
    """Abre una sesión con `body`, responde `rounds` preguntas encadenando cada
    `next_question` y devuelve (session_id, skill de cada pregunta servida)."""
    await _seed_scoped_track(db)
    await mark_lesson_seen(db, user.id, "trkA_m0_s0", "trkA_m0_s1", "trkA_m1_s0", "trkA_m1_s1")
    await set_mastery(db, user.id, "trkA_m0_s0", 1.0)
    await set_mastery(db, user.id, "trkA_m0_s1", 1.0)
    res = await client.post("/api/v1/quiz/start", json=body, headers=auth_headers)
    assert res.status_code == 200, res.text
    data = res.json()
    served = [data["question"]["skill_id"]]
    for _ in range(rounds):
        res = await client.post(
            "/api/v1/quiz/answer",
            json={
                "session_id": data["session_id"],
                "question_id": data["question"]["id"],
                "selected_index": 0,
                "response_time_ms": 1000,
            },
            headers=auth_headers,
        )
        assert res.status_code == 200, res.text
        nxt = res.json()["next_question"]
        assert nxt is not None
        served.append(nxt["skill_id"])
        data["question"] = nxt
    return data["session_id"], served


async def test_quiz_module_scope_holds_after_the_first_answer(
    client, auth_headers, user, db_session
) -> None:
    """`module_id` rige TODAS las preguntas de la sesión, no solo la primera:
    `submit_answer` reconstruía los candidatos sin él y desde la segunda
    pregunta salía de cualquier módulo desbloqueado."""
    sid, served = await _answer_chain(
        client, auth_headers, db_session, user, {"mode": "study", "module_id": "trkA_m0"}
    )
    assert set(served) <= {"trkA_m0_s0", "trkA_m0_s1"}, served

    from sqlalchemy import select

    from app.models.session import StudySession

    row = (await db_session.scalars(select(StudySession).where(StudySession.id == uuid.UUID(sid)))).one()
    assert (row.module_id, row.domain_id) == ("trkA_m0", None)


async def test_quiz_domain_scope_holds_after_the_first_answer(
    client, auth_headers, user, db_session
) -> None:
    sid, served = await _answer_chain(
        client, auth_headers, db_session, user, {"mode": "study", "domain_id": "dom_a"}
    )
    assert set(served) <= {"trkA_m0_s0", "trkA_m0_s1"}, served

    from sqlalchemy import select

    from app.models.session import StudySession

    row = (await db_session.scalars(select(StudySession).where(StudySession.id == uuid.UUID(sid)))).one()
    assert (row.module_id, row.domain_id) == (None, "dom_a")


async def test_quiz_without_scope_does_leave_the_mastered_module(
    client, auth_headers, user, db_session
) -> None:
    """Control de los dos de arriba: sin alcance, la misma siembra sirve el
    módulo 1. Si esto dejara de cumplirse, los tests de alcance no vigilarían nada."""
    _, served = await _answer_chain(client, auth_headers, db_session, user, {"mode": "study"})
    assert set(served) <= {"trkA_m1_s0", "trkA_m1_s1"}, served


def test_quiz_start_request_treats_empty_strings_as_no_scope() -> None:
    from app.schemas.session import QuizStartRequest

    req = QuizStartRequest(module_id="", skill_id="s")
    assert (req.skill_id, req.module_id, req.domain_id) == ("s", None, None)
    req = QuizStartRequest(module_id="", domain_id="", skill_id="")
    assert (req.skill_id, req.module_id, req.domain_id) == (None, None, None)


async def test_quiz_start_accepts_empty_scope_strings(client, auth_headers) -> None:
    """Un cliente que manda `""` por «sin alcance» no es un 422, y `""` no cuenta
    como alcance al contar la exclusión mutua."""
    for body in (
        {"module_id": "", "skill_id": "s"},
        {"module_id": "", "domain_id": ""},
        {"module_id": "", "domain_id": "", "skill_id": ""},
    ):
        res = await client.post("/api/v1/quiz/start", json=body, headers=auth_headers)
        assert res.status_code == 200, (body, res.text)
