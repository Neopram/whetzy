"""Regression tests for deterministic historical CAT/EAP posterior replay."""

import pytest

from app.services.engine.placement_replay import (
    PlacementReplayError,
    replay_placement_sequence,
    replay_placement_sitting,
    verify_cat_selection,
    cat_rng_index,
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


def test_cat_selection_replays_stratified_seed_and_candidate_pool() -> None:
    seed = 987654321
    candidates = ["q-a", "q-b"]
    index = cat_rng_index(seed, len(candidates))
    decision = {
        "version": "cat-selection-v1",
        "rng_algorithm": "sha256-rejection-v1",
        "step": 1,
        "engine_config": dict(CONFIG),
        "policy": "stratified-module-balance",
        "requested_band": "basic",
        "available": [
            {"item_id": "q-a", "band": "basic", "module_id": "m1",
             "difficulty": -0.5, "discrimination": 1.0, "guessing": 0.25, "skill_ids": ["s1"]},
            {"item_id": "q-b", "band": "basic", "module_id": "m2",
             "difficulty": -0.3, "discrimination": 1.2, "guessing": 0.25, "skill_ids": ["s2"]},
        ],
        "module_usage": {"m1": 0, "m2": 0},
        "administered_ids": [],
        "available_band_counts": {"basic": 2},
        "frontier_evidence": [],
        "minimum_module_usage": 0,
        "candidates": candidates,
        "rng_seed": seed,
        "chosen_index": index,
        "selected_item_id": candidates[index],
        "ability_estimate_before": 0.0,
    }
    assert verify_cat_selection(decision)["replay_status"] == "verified"


def test_cat_selection_detects_rng_or_selected_item_tampering() -> None:
    seed = 42
    candidates = ["q-a", "q-b"]
    index = cat_rng_index(seed, 2)
    decision = {
        "version": "cat-selection-v1", "rng_algorithm": "sha256-rejection-v1",
        "step": 2, "engine_config": dict(CONFIG),
        "policy": "stratified-module-balance", "requested_band": "basic",
        "available": [
            {"item_id": item_id, "band": "basic", "module_id": module_id,
             "difficulty": 0.0, "discrimination": 1.0, "guessing": 0.25, "skill_ids": []}
            for item_id, module_id in zip(candidates, ["m1", "m2"], strict=True)
        ],
        "module_usage": {"m1": 0, "m2": 0}, "minimum_module_usage": 0,
        "administered_ids": ["q-prev"], "available_band_counts": {"basic": 2},
        "frontier_evidence": [
            {"question_id": "q-prev", "band": "basic", "correct": True},
        ],
        "candidates": candidates, "rng_seed": seed, "chosen_index": index,
        "selected_item_id": "tampered", "ability_estimate_before": 0.0,
    }
    assert verify_cat_selection(decision)["replay_status"] == "mismatch"
    decision["chosen_index"] = 1 - index
    with pytest.raises(PlacementReplayError):
        verify_cat_selection(decision)


def test_cat_selection_replays_fisher_information_policy() -> None:
    from app.services.engine.placement import IRTItem, PlacementEngine

    available = [
        {"item_id": "q-z", "band": "advanced", "module_id": "m2",
         "difficulty": 0.2, "discrimination": 1.4, "guessing": 0.2, "skill_ids": ["s2"]},
    ]
    engine = PlacementEngine(
        items=[IRTItem(item_id=row["item_id"], difficulty=row["difficulty"],
                       discrimination=row["discrimination"], guessing=row["guessing"],
                       skill_ids=row["skill_ids"]) for row in available],
        **CONFIG,
    )
    score = engine.fisher_information(0.35, IRTItem(
        item_id="q-z", difficulty=0.2, discrimination=1.4, guessing=0.2, skill_ids=["s2"]
    ))
    decision = {
        "version": "cat-selection-v1", "rng_algorithm": "sha256-rejection-v1",
        "step": 16, "engine_config": dict(CONFIG),
        "policy": "fisher-information", "requested_band": "advanced",
        "available": available, "module_usage": {},
        "administered_ids": [f"q-{i:02d}" for i in range(1, 16)],
        "available_band_counts": {"advanced": 1},
        "frontier_evidence": [
            {"question_id": f"q-{i:02d}", "band": "advanced", "correct": True}
            for i in range(1, 16)
        ],
        "ability_estimate_before": 0.35,
        "candidate_scores": [{"item_id": "q-z", "fisher_information": score}],
        "selected_item_id": "q-z",
    }
    assert verify_cat_selection(decision)["replay_status"] == "verified"


def test_placement_replay_rejects_malformed_posterior_without_type_error() -> None:
    event = _event(1, "q1", True)
    event["expected"]["ability_estimate_after"] = "not-a-number"
    with pytest.raises(PlacementReplayError, match="posterior fields are malformed"):
        replay_placement_sequence([event])


def test_cat_selection_rejects_incorrect_stratified_band_schedule() -> None:
    seed = 7
    decision = {
        "version": "cat-selection-v1", "rng_algorithm": "sha256-rejection-v1",
        "step": 1, "engine_config": dict(CONFIG),
        "policy": "stratified-module-balance", "requested_band": "advanced",
        "available": [
            {"item_id": "q-a", "band": "advanced", "module_id": "m1",
             "difficulty": 0.0, "discrimination": 1.0, "guessing": 0.25, "skill_ids": []},
        ],
        "module_usage": {"m1": 0}, "administered_ids": [],
        "available_band_counts": {"advanced": 1}, "minimum_module_usage": 0,
        "frontier_evidence": [],
        "candidates": ["q-a"], "rng_seed": seed, "chosen_index": 0,
        "selected_item_id": "q-a", "ability_estimate_before": 0.0,
    }
    with pytest.raises(PlacementReplayError, match="fixed step schedule"):
        verify_cat_selection(decision)


def test_cat_selection_replays_frontier_from_frozen_band_outcomes() -> None:
    decision = {
        "version": "cat-selection-v1", "rng_algorithm": "sha256-rejection-v1",
        "step": 16, "engine_config": dict(CONFIG),
        "policy": "fisher-information", "requested_band": "intermediate",
        "available": [
            {"item_id": "q-z", "band": "intermediate", "module_id": "m2",
             "difficulty": 0.2, "discrimination": 1.4, "guessing": 0.2, "skill_ids": ["s2"]},
        ],
        "module_usage": {}, "administered_ids": [f"q-{i:02d}" for i in range(1, 16)],
        "available_band_counts": {"intermediate": 1},
        "frontier_evidence": [
            *[
                {"question_id": f"q-{i:02d}", "band": "basic", "correct": True}
                for i in range(1, 6)
            ],
            {"question_id": "q-06", "band": "intermediate", "correct": False},
            {"question_id": "q-07", "band": "intermediate", "correct": True},
            *[
                {"question_id": f"q-{i:02d}", "band": "advanced", "correct": True}
                for i in range(8, 16)
            ],
        ],
        "ability_estimate_before": 0.1,
        "candidate_scores": [{"item_id": "q-z", "fisher_information": 0.0}],
        "selected_item_id": "q-z",
    }
    from app.services.engine.placement import IRTItem, PlacementEngine
    item = IRTItem(item_id="q-z", difficulty=0.2, discrimination=1.4, guessing=0.2, skill_ids=["s2"])
    decision["candidate_scores"][0]["fisher_information"] = PlacementEngine(items=[item], **CONFIG).fisher_information(0.1, item)
    assert verify_cat_selection(decision)["replay_status"] == "verified"
    decision["requested_band"] = "advanced"
    with pytest.raises(PlacementReplayError, match="frontier evidence"):
        verify_cat_selection(decision)


def test_full_placement_sitting_replays_stratified_cat_frontier_and_eap() -> None:
    from app.services.engine.placement import IRTItem, PlacementEngine, PlacementState

    items = []
    for step in range(1, 17):
        band = ("basic" if step <= 5 else "intermediate" if step <= 10 else "advanced")
        difficulty = -1.0 if band == "basic" else 0.0 if band == "intermediate" else 1.0
        items.append(IRTItem(
            item_id=f"q-{step:02d}",
            difficulty=difficulty,
            discrimination=1.1,
            guessing=0.25,
            skill_ids=["skill-a"],
        ))
    engine = PlacementEngine(items=items, **CONFIG)
    state = PlacementState()
    sitting = []
    frontier = []
    administered = []

    for step, item in enumerate(items, start=1):
        band = "basic" if step <= 5 else "intermediate" if step <= 10 else "advanced"
        selection = {
            "version": "cat-selection-v1",
            "rng_algorithm": "sha256-rejection-v1",
            "step": step,
            "engine_config": dict(CONFIG),
            "module_usage": {"module-a": step - 1} if step > 1 else {},
            "administered_ids": sorted(administered),
            "available_band_counts": {band: 1},
            "ability_estimate_before": state.ability_estimate,
            "frontier_evidence": list(frontier[:15]),
            "available": [{
                "item_id": item.item_id,
                "band": band,
                "module_id": "module-a",
                "difficulty": item.difficulty,
                "discrimination": item.discrimination,
                "guessing": item.guessing,
                "skill_ids": list(item.skill_ids),
            }],
            "requested_band": band,
            "selected_item_id": item.item_id,
        }
        if step <= 15:
            seed = 1000 + step
            selection.update({
                "policy": "stratified-module-balance",
                "minimum_module_usage": step - 1,
                "candidates": [item.item_id],
                "rng_seed": seed,
                "chosen_index": cat_rng_index(seed, 1),
            })
        else:
            score = engine.fisher_information(state.ability_estimate, item)
            selection.update({
                "policy": "fisher-information",
                "candidate_scores": [{
                    "item_id": item.item_id,
                    "fisher_information": score,
                }],
            })

        engine.update_ability(state, item, True)
        posterior = {
            "version": "cat-eap-grid-v1",
            "config": dict(CONFIG),
            "step": step,
            "item": {
                "item_id": item.item_id,
                "difficulty": item.difficulty,
                "discrimination": item.discrimination,
                "guessing": item.guessing,
                "skill_ids": list(item.skill_ids),
            },
            "correct": True,
            "expected": {
                "ability_estimate_after": state.ability_estimate,
                "ability_se_after": state.ability_se,
                "responses_after": step,
            },
        }
        sitting.append({"selection": selection, "posterior": posterior})
        frontier.append({
            "question_id": item.item_id,
            "band": band,
            "correct": True,
        })
        administered.append(item.item_id)

    replay = replay_placement_sitting(sitting)
    assert replay["replay_status"] == "verified"
    assert replay["passed_checks"] == replay["total_checks"]


def test_cat_selection_replays_equidistant_basic_and_advanced_fallback() -> None:
    seed = 991
    available = [
        {"item_id": "q-a", "band": "basic", "module_id": "m1",
         "difficulty": -0.5, "discrimination": 1.0, "guessing": 0.25, "skill_ids": []},
        {"item_id": "q-z", "band": "advanced", "module_id": "m2",
         "difficulty": 0.5, "discrimination": 1.1, "guessing": 0.25, "skill_ids": []},
    ]
    candidates = ["q-a", "q-z"]
    index = cat_rng_index(seed, len(candidates))
    administered = [f"prev-{i}" for i in range(1, 6)]
    decision = {
        "version": "cat-selection-v1",
        "rng_algorithm": "sha256-rejection-v1",
        "step": 6,
        "engine_config": dict(CONFIG),
        "policy": "stratified-module-balance",
        "requested_band": "intermediate",
        "available": available,
        "available_band_counts": {"basic": 1, "advanced": 1},
        "module_usage": {"m1": 0, "m2": 0},
        "administered_ids": administered,
        "frontier_evidence": [
            {"question_id": item_id, "band": "basic", "correct": True}
            for item_id in administered
        ],
        "minimum_module_usage": 0,
        "candidates": candidates,
        "rng_seed": seed,
        "chosen_index": index,
        "selected_item_id": candidates[index],
        "ability_estimate_before": 0.0,
    }
    assert verify_cat_selection(decision)["replay_status"] == "verified"


def test_cat_fisher_replay_preserves_stable_first_candidate_tie_break() -> None:
    available = [
        {"item_id": item_id, "band": "advanced", "module_id": "m1",
         "difficulty": 0.0, "discrimination": 1.0, "guessing": 0.25, "skill_ids": []}
        for item_id in ("q-a", "q-b")
    ]
    from app.services.engine.placement import IRTItem, PlacementEngine

    items = [
        IRTItem(
            item_id=row["item_id"], difficulty=row["difficulty"],
            discrimination=row["discrimination"], guessing=row["guessing"],
        )
        for row in available
    ]
    score = PlacementEngine(items=items, **CONFIG).fisher_information(0.0, items[0])
    decision = {
        "version": "cat-selection-v1", "rng_algorithm": "sha256-rejection-v1",
        "step": 16, "engine_config": dict(CONFIG),
        "policy": "fisher-information", "requested_band": "advanced",
        "available": available, "available_band_counts": {"advanced": 2},
        "module_usage": {"m1": 15},
        "administered_ids": [f"q-{i:02d}" for i in range(1, 16)],
        "frontier_evidence": [
            {"question_id": f"q-{i:02d}", "band": "advanced", "correct": True}
            for i in range(1, 16)
        ],
        "ability_estimate_before": 0.0,
        "candidate_scores": [
            {"item_id": "q-a", "fisher_information": score},
            {"item_id": "q-b", "fisher_information": score},
        ],
        "selected_item_id": "q-a",
    }
    assert verify_cat_selection(decision)["replay_status"] == "verified"
    decision["selected_item_id"] = "q-b"
    assert verify_cat_selection(decision)["replay_status"] == "mismatch"


def test_placement_sitting_rejects_eap_parameters_that_differ_from_selected_cat_item() -> None:
    """Independent CAT and EAP replays are not enough unless item params are linked."""
    seed = 123
    selected_item = {
        "item_id": "q1",
        "band": "basic",
        "module_id": "m1",
        "difficulty": -0.5,
        "discrimination": 1.2,
        "guessing": 0.25,
        "skill_ids": ["s1"],
    }
    selection = {
        "version": "cat-selection-v1",
        "rng_algorithm": "sha256-rejection-v1",
        "step": 1,
        "engine_config": dict(CONFIG),
        "policy": "stratified-module-balance",
        "requested_band": "basic",
        "available": [selected_item],
        "available_band_counts": {"basic": 1},
        "module_usage": {},
        "administered_ids": [],
        "frontier_evidence": [],
        "minimum_module_usage": 0,
        "candidates": ["q1"],
        "rng_seed": seed,
        "chosen_index": cat_rng_index(seed, 1),
        "selected_item_id": "q1",
        "ability_estimate_before": 0.0,
    }
    # _event builds a self-consistent EAP replay using difficulty=0.1 for step 1,
    # intentionally different from the selected CAT pool's difficulty=-0.5.
    posterior = _event(1, "q1", True)
    assert replay_placement_sequence([posterior])["replay_status"] == "verified"
    assert verify_cat_selection(selection)["replay_status"] == "verified"

    with pytest.raises(PlacementReplayError, match="posterior IRT difficulty differs"):
        replay_placement_sitting([{"selection": selection, "posterior": posterior}])
