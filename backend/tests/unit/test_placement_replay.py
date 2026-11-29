"""Regression tests for deterministic historical CAT/EAP posterior replay."""

import copy

import pytest

from app.services.engine.placement_replay import (
    PlacementReplayError,
    replay_placement_sequence,
)


CONFIG = {
    "min_questions": 20,
    "max_questions": 50,
    "se_threshold": 0.30,
    "skip_threshold": 0.70,
    "skip_min_questions": 8,
}


def _event(step: int, item_id: str, correct: bool) -> dict:
    from app.services.engine.placement import IRTItem, PlacementEngine, PlacementState

    item = IRTItem(item_id=item_id, difficulty=0.1 * step, discrimination=1.2, guessing=0.25, skill_ids=["skill-a"])
    engine = PlacementEngine(items=[item], **CONFIG)
    state = PlacementState()
    engine.update_ability(state, item, correct)
    return {
        "version": "cat-eap-grid-v1",
        "config": dict(CONFIG),
        "step": step,
        "item": {
            "item_id": item_id,
            "difficulty": item.difficulty,
            "discrimination": item.discrimination,
            "guessing": item.guessing,
            "skill_ids": item.skill_ids,
        },
        "correct": correct,
        "expected": {
            "ability_estimate_after": state.ability_estimate,
            "ability_se_after": state.ability_se,
            "responses_after": 1,
        },
    }


def test_placement_replay_verifies_frozen_eap_steps() -> None:
    # Generate expected cumulative values using the same frozen item parameters.
    from app.services.engine.placement import IRTItem, PlacementEngine, PlacementState

    items = [
        IRTItem(item_id="q1", difficulty=-0.2, discrimination=1.1, guessing=0.25, skill_ids=["s1"]),
        IRTItem(item_id="q2", difficulty=0.4, discrimination=1.4, guessing=0.25, skill_ids=["s2"]),
    ]
    engine = PlacementEngine(items=items, **CONFIG)
    state = PlacementState()
    events = []
    for index, (item, correct) in enumerate(zip(items, [True, False], strict=True), start=1):
        engine.update_ability(state, item, correct)
        events.append({
            "version": "cat-eap-grid-v1", "config": dict(CONFIG), "step": index,
            "item": {"item_id": item.item_id, "difficulty": item.difficulty,
                     "discrimination": item.discrimination, "guessing": item.guessing,
                     "skill_ids": item.skill_ids},
            "correct": correct,
            "expected": {"ability_estimate_after": state.ability_estimate,
                         "ability_se_after": state.ability_se,
                         "responses_after": index},
        })
    result = replay_placement_sequence(events)
    assert result["replay_status"] == "verified"
    assert result["passed_checks"] == result["total_checks"] == 6


def test_placement_replay_detects_tampered_posterior() -> None:
    event = _event(1, "q1", True)
    event["expected"]["ability_estimate_after"] += 0.25
    result = replay_placement_sequence([event])
    assert result["replay_status"] == "mismatch"


def test_placement_replay_rejects_mixed_or_unsupported_contract() -> None:
    event = _event(1, "q1", True)
    event["version"] = "future-cat"
    with pytest.raises(PlacementReplayError):
        replay_placement_sequence([event])


def test_placement_replay_rejects_sequence_gap() -> None:
    event = _event(2, "q2", True)
    with pytest.raises(PlacementReplayError):
        replay_placement_sequence([event])
