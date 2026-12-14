"""Generated domain-state properties for adaptive transitions and audit replay.

This is deterministic property-style coverage, not a statistical Hypothesis run.
Inputs are finite, synthetic and version-controlled in the matching fixture.
"""
from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app.services.engine_transition_replay import (
    TransitionReplayError,
    replay_engine_transition,
)
from app.services.quiz import _apply_engines


_FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "domain_state_properties.json"
_FIXTURE = json.loads(_FIXTURE_PATH.read_text(encoding="utf-8"))
_CASES = _FIXTURE["cases"]


def _domain_objects(case: dict[str, Any], now: datetime):
    hours_ago = case["updated_at_hours_ago"]
    last_review = now - timedelta(hours=hours_ago) if hours_ago is not None else None
    state = SimpleNamespace(
        p_known=case["p_known_before"],
        attempts=case["attempts_before"],
        correct_count=case["correct_before"],
        unknown_count=case["unknown_before"],
        practice_attempts=case["practice_attempts_before"],
        elo_rating=case["user_elo_before"],
        fsrs_stability=case["fsrs_stability_before"],
        fsrs_difficulty=case["fsrs_difficulty_before"],
        fsrs_due=None,
        updated_at=last_review,
    )
    question = SimpleNamespace(
        id=f"q-{case['id']}",
        skill_id=f"sk-{case['id']}",
        type="mcq",
        options_es=["a", "b", "c", "d"],
        correct_index=1,
        elo_rating=case["item_elo_before"],
        elo_updates=case["item_interactions_before"],
    )
    return state, question


def _apply_case(case: dict[str, Any], now: datetime):
    state, question = _domain_objects(case, now)
    before = {
        "attempts": state.attempts,
        "correct_count": state.correct_count,
        "unknown_count": state.unknown_count,
        "practice_attempts": state.practice_attempts,
        "item_elo_updates": question.elo_updates,
    }
    snapshot: dict[str, Any] = {}
    grade, expected_probability = _apply_engines(
        state,
        question,
        case["correct"],
        case["response_time_ms"],
        1000,
        now,
        source=case["source"],
        declared_unknown=case["declared_unknown"],
        transition_out=snapshot,
    )
    return state, question, before, grade, expected_probability, snapshot


@pytest.mark.parametrize("case", _CASES, ids=lambda case: case["id"])
def test_generated_valid_transitions_replay_exactly_and_without_side_effects(case):
    now = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    state, question, before, grade, expected_probability, snapshot = _apply_case(case, now)
    frozen_snapshot = deepcopy(snapshot)
    state_after = deepcopy(vars(state))
    question_after = deepcopy(vars(question))

    assert state.attempts == before["attempts"] + 1
    assert state.correct_count == before["correct_count"] + int(case["correct"])
    assert state.unknown_count == before["unknown_count"] + int(case["declared_unknown"])
    assert state.practice_attempts == before["practice_attempts"] + int(case["source"] == "practice")
    assert 0.0 <= state.p_known <= 1.0
    assert 1 <= grade <= 4
    assert 0.0 <= expected_probability <= 1.0
    assert question.elo_updates == before["item_elo_updates"] + int(not case["declared_unknown"])

    replay_one = replay_engine_transition(snapshot)
    replay_two = replay_engine_transition(snapshot)

    assert replay_one["replay_status"] == "verified"
    assert replay_one["passed_checks"] == replay_one["total_checks"]
    assert replay_two == replay_one
    assert snapshot == frozen_snapshot
    assert vars(state) == state_after
    assert vars(question) == question_after


@pytest.mark.parametrize(
    "tamper",
    ["bkt_attempt_count", "elo_user_rating", "fsrs_stability", "answer_outcome"],
)
def test_generated_transition_tampering_is_never_certified(tamper):
    case = next(item for item in _CASES if item["id"] == "practice-established-wrong")
    now = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    _state, _question, _before, _grade, _probability, original = _apply_case(case, now)
    tampered = deepcopy(original)

    if tamper == "bkt_attempt_count":
        tampered["bkt"]["attempts_after"] += 1
    elif tamper == "elo_user_rating":
        tampered["elo"]["user"]["rating_after"] += 1.0
    elif tamper == "fsrs_stability":
        tampered["fsrs"]["after"]["stability"] += 1.0
    else:
        tampered["outcome"]["correct"] = not tampered["outcome"]["correct"]

    replay = replay_engine_transition(tampered)
    assert replay["replay_status"] == "mismatch"
    assert replay["passed_checks"] < replay["total_checks"]


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("source", "admin_override", "unsupported evidence source"),
        ("captured_at", "2026-12-14T12:00:00", "snapshot datetime must include a timezone"),
        ("snapshot_version", 2, "unsupported engine transition snapshot version"),
    ],
)
def test_invalid_generated_transition_metadata_fails_closed(field, value, message):
    case = next(item for item in _CASES if item["id"] == "practice-first-correct")
    now = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
    _state, _question, _before, _grade, _probability, original = _apply_case(case, now)
    invalid = deepcopy(original)
    invalid[field] = value

    with pytest.raises(TransitionReplayError, match=message):
        replay_engine_transition(invalid)
