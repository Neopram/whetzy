"""Pure regression tests for the adaptive transition audit payload."""
from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from app.services.quiz import _apply_engines
from app.services.engine_transition_replay import (
    TransitionReplayError,
    replay_engine_transition,
)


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


def test_transition_snapshot_replays_exactly_without_live_question_or_skill():
    now = datetime.now(UTC)
    state = _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2))
    question = _question()
    transition = {}

    _apply_engines(
        state,
        question,
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )

    replay = replay_engine_transition(transition)
    assert replay["replay_status"] == "verified"
    assert replay["passed_checks"] == replay["total_checks"]


def test_transition_replay_refuses_incomplete_or_unsupported_snapshots():
    with pytest.raises(TransitionReplayError, match="unsupported"):
        replay_engine_transition({"snapshot_version": 99})
    with pytest.raises(TransitionReplayError, match="incomplete"):
        replay_engine_transition({"snapshot_version": 1})


def test_transition_replay_handles_declared_unknown_and_non_practice_evidence():
    now = datetime.now(UTC)
    state = _state(attempts=2, stability=8.0, last_review=now - timedelta(days=2))
    question = _question()
    transition = {}

    _apply_engines(
        state,
        question,
        False,
        response_time_ms=900,
        expected_time_ms=1000,
        now=now,
        source="duel",
        declared_unknown=True,
        transition_out=transition,
    )

    replay = replay_engine_transition(transition)
    assert replay["replay_status"] == "verified"
    assert replay["checks"]["bkt_policy_bounded_mastery"] is True
    assert replay["checks"]["bkt_unknown_count"] is True
    assert replay["checks"]["bkt_practice_attempts"] is True
    assert replay["checks"]["elo_item_rating"] is True


def test_transition_replay_reports_tampered_result_as_mismatch():
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2)),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )
    tampered = deepcopy(transition)
    tampered["bkt"]["p_known_after_policy_bound"] = 0.123

    replay = replay_engine_transition(tampered)
    assert replay["replay_status"] == "mismatch"
    assert replay["checks"]["bkt_policy_bounded_mastery"] is False


def test_transition_replay_rejects_v1_snapshot_missing_new_fsrs_pre_state():
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2)),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )
    del transition["fsrs"]["before"]["lapses"]

    with pytest.raises(TransitionReplayError, match="incomplete FSRS pre-state"):
        replay_engine_transition(transition)


def test_transition_replay_rejects_malformed_parameter_provenance_metadata():
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2)),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )
    transition["bkt"]["parameter_metadata"] = {
        "parameter_version": "bkt-calibrated-v1",
        "source": "calibrated",
        "status": "verified",
        "provenance_sha256": "not-a-sha256-digest",
        "calibration_sample_size": 500,
        "calibration_user_count": 40,
        "calibrated_at": now.isoformat(),
    }
    replay = replay_engine_transition(transition)
    assert replay["replay_status"] == "mismatch"
    assert replay["checks"]["bkt_parameter_metadata"] is False


def test_transition_marks_only_explicit_unassisted_practice_as_calibration_eligible():
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=0, stability=0.0, last_review=None),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
        assistance_context={
            "hints_used": False,
            "tutor_used": False,
            "solution_seen": False,
        },
    )
    assert transition["calibration_eligible"] is True
    assert transition["fsrs"]["before"]["due"] is None
    assert transition["fsrs"]["before"]["last_review"] is None
    assert replay_engine_transition(transition)["replay_status"] == "verified"


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("outcome", "correct"), "false", "outcome.correct must be a boolean"),
        (("outcome", "response_time_ms"), True, "response_time_ms must be a non-negative integer"),
        (("question", "expected_time_ms"), "1000", "expected_time_ms must be a positive integer"),
        (("question", "expected_time_ms"), 1000.5, "expected_time_ms must be a positive integer"),
        (("snapshot_version",), True, "unsupported engine transition snapshot version"),
        (("source",), [], "unsupported evidence source"),
        (("captured_at",), "2026-11-29T12:00:00", "snapshot datetime must include a timezone"),
        (("fsrs", "same_day_cap_applied"), "false", "same_day_cap_applied must be a boolean"),
        (("fsrs", "grade_effective"), True, "grade_effective must be an integer from 1 to 4"),
        (("bkt", "p_known_before"), "0.5", "BKT p_known_before must be a finite number"),
        (("bkt", "attempts_before"), True, "BKT attempts_before must be an integer"),
        (("elo", "user", "rating_before"), "1500", "Elo user rating_before must be a finite number"),
        (("fsrs", "before", "reps"), True, "FSRS pre-state reps must be an integer"),
        (("fsrs", "before", "stability"), "10", "FSRS pre-state stability must be a finite number"),
        (("fsrs", "desired_retention"), "0.9", "FSRS desired_retention must be a finite number"),
        (("fsrs", "maximum_interval"), True, "FSRS maximum_interval must be an integer"),
    ],
)
def test_transition_replay_rejects_malformed_core_json_types(path, value, message):
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=1, stability=10.0, last_review=now - timedelta(hours=2)),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )
    target = transition
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value

    with pytest.raises(TransitionReplayError, match=message):
        replay_engine_transition(transition)


@pytest.mark.parametrize(
    ("captured_at", "message"),
    [
        (None, "captured_at is required"),
        ("2026-12-11T12:00:00", "snapshot datetime must include a timezone"),
    ],
)
def test_transition_replay_rejects_missing_or_timezone_naive_capture_timestamp(
    captured_at: str | None,
    message: str,
) -> None:
    now = datetime.now(UTC)
    transition = {}
    _apply_engines(
        _state(attempts=0, stability=0.0, last_review=None),
        _question(),
        True,
        response_time_ms=100,
        expected_time_ms=1000,
        now=now,
        source="practice",
        transition_out=transition,
    )
    transition["captured_at"] = captured_at

    with pytest.raises(TransitionReplayError, match=message):
        replay_engine_transition(transition)
