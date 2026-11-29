"""Pure regression tests for the adaptive transition audit payload."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from app.services.quiz import _apply_engines


def _state(*, attempts: int, stability: float, last_review: datetime | None):
    return SimpleNamespace(
        p_known=0.4,
        attempts=attempts,
        correct_count=0,
        unknown_count=0,
        practice_attempts=attempts,
        elo_rating=1500.0,
        fsrs_stability=stability,
        fsrs_difficulty=5.0 if stability else 0.0,
        fsrs_due=None,
        updated_at=last_review,
    )


def _question():
    return SimpleNamespace(
        id="q-transition-test",
        skill_id="sk-transition-test",
        type="mcq",
        options_es=["a", "b", "c", "d"],
        correct_index=1,
        elo_rating=1500.0,
        elo_updates=0,
    )


def test_transition_snapshot_records_same_day_fsrs_grade_cap():
    now = datetime.now(UTC)
    state = _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2))
    transition = {}

    grade, _expected = _apply_engines(
        state,
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )

    assert grade == 4  # base grade remains the XP/Response grade
    assert transition["fsrs"]["grade_base"] == 4
    assert transition["fsrs"]["grade_effective"] == 3
    assert transition["fsrs"]["same_day_cap_applied"] is True
    assert transition["fsrs"]["after"]["review_grade"] == 3
    assert transition["fsrs"]["before"]["stability"] == 10.0
    assert transition["fsrs"]["after"]["stability"] > 0


def test_transition_snapshot_records_unmodified_fsrs_grade_after_day_boundary():
    now = datetime.now(UTC)
    state = _state(attempts=1, stability=10.0, last_review=now - timedelta(days=1, minutes=1))
    transition = {}

    grade, _expected = _apply_engines(
        state,
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )

    assert grade == 4
    assert transition["fsrs"]["grade_base"] == 4
    assert transition["fsrs"]["grade_effective"] == 4
    assert transition["fsrs"]["same_day_cap_applied"] is False
    assert transition["fsrs"]["after"]["review_grade"] == 4
