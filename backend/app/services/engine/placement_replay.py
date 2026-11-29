"""Deterministic replay for the EAP ability updates in a CAT placement sitting.

This verifies both historical EAP posterior updates and individual CAT
selection decisions from frozen candidate pools, parameters, policies and
seeded selection evidence. A selection proof establishes consistency with the
frozen pool; it cannot independently prove that the live database query
included every eligible item at delivery time.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any

from app.services.engine.placement import IRTItem, PlacementEngine, PlacementState

CAT_SELECTION_VERSION = "cat-selection-v1"
_BANDS = ("basic", "intermediate", "advanced")

SUPPORTED_VERSION = "cat-eap-grid-v1"


class PlacementReplayError(ValueError):
    """Raised when a placement event lacks a supported frozen replay contract."""


def cat_rng_index(seed: int, candidate_count: int) -> int:
    """Stable unbiased index from a cryptographically generated 128-bit seed."""
    if not isinstance(seed, int) or seed < 0 or seed >= 2**128:
        raise PlacementReplayError("CAT RNG seed is invalid")
    if not isinstance(candidate_count, int) or candidate_count < 1:
        raise PlacementReplayError("CAT RNG candidate count is invalid")
    limit = 2**64 - (2**64 % candidate_count)
    seed_bytes = seed.to_bytes(16, "big")
    counter = 0
    while True:
        digest = hashlib.sha256(
            b"whetzy-cat-selection-v1" + seed_bytes + counter.to_bytes(8, "big")
        ).digest()
        value = int.from_bytes(digest[:8], "big")
        if value < limit:
            return value % candidate_count
        counter += 1


def replay_placement_sequence(events: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(events, list) or not events:
        raise PlacementReplayError("placement replay requires at least one event")

    if any(not isinstance(event, dict) for event in events):
        raise PlacementReplayError("placement replay contains a non-object event")
    ordered = sorted(events, key=lambda event: event.get("step", -1))
    first = ordered[0]
    version = first.get("version")
    config = first.get("config")
    if version != SUPPORTED_VERSION or not isinstance(config, dict):
        raise PlacementReplayError("unsupported or missing placement replay version/config")

    expected_config_keys = {
        "min_questions", "max_questions", "se_threshold",
        "skip_threshold", "skip_min_questions",
    }
    if set(config) != expected_config_keys:
        raise PlacementReplayError("placement replay config is incomplete or has unknown fields")

    item_by_id: dict[str, IRTItem] = {}
    engine: PlacementEngine | None = None
    state = None
    checks: list[dict[str, Any]] = []

    for index, event in enumerate(ordered, start=1):
        if event.get("step") != index or event.get("version") != version or event.get("config") != config:
            raise PlacementReplayError("placement sequence has a gap or mixed replay contracts")
        item_data = event.get("item")
        if not isinstance(item_data, dict):
            raise PlacementReplayError(f"step {index}: missing frozen item parameters")
        item_id = item_data.get("item_id")
        if not isinstance(item_id, str) or not item_id:
            raise PlacementReplayError(f"step {index}: invalid item id")
        item = IRTItem(
            item_id=item_id,
            difficulty=item_data["difficulty"],
            discrimination=item_data["discrimination"],
            guessing=item_data["guessing"],
            skill_ids=list(item_data.get("skill_ids", [])),
        )
        if engine is None:
            engine = PlacementEngine(items=[item], **config)
            state = PlacementState()
        else:
            if item_id in item_by_id:
                raise PlacementReplayError(f"step {index}: duplicate administered item")
            engine.items[item_id] = item
            engine.item_list.append(item)
        if item_id in item_by_id:
            raise PlacementReplayError(f"step {index}: duplicate administered item")
        item_by_id[item_id] = item

        correct = event.get("correct")
        if not isinstance(correct, bool):
            raise PlacementReplayError(f"step {index}: missing boolean outcome")
        engine.update_ability(state, item, correct)
        expected = event.get("expected")
        if not isinstance(expected, dict):
            raise PlacementReplayError(f"step {index}: missing recorded posterior")
        expected_ability = expected.get("ability_estimate_after")
        expected_se = expected.get("ability_se_after")
        expected_count = expected.get("responses_after")
        if (
            isinstance(expected_ability, bool)
            or not isinstance(expected_ability, (int, float))
            or not math.isfinite(expected_ability)
            or isinstance(expected_se, bool)
            or not isinstance(expected_se, (int, float))
            or not math.isfinite(expected_se)
            or isinstance(expected_count, bool)
            or not isinstance(expected_count, int)
        ):
            raise PlacementReplayError(f"step {index}: recorded posterior fields are malformed")
        ability_ok = math.isclose(state.ability_estimate, expected_ability, rel_tol=1e-12, abs_tol=1e-12)
        se_ok = math.isclose(state.ability_se, expected_se, rel_tol=1e-12, abs_tol=1e-12)
        count_ok = len(state.responses) == expected_count
        checks.extend([
            {"step": index, "check": "ability_estimate", "passed": ability_ok},
            {"step": index, "check": "ability_se", "passed": se_ok},
            {"step": index, "check": "response_count", "passed": count_ok},
        ])

    passed = all(check["passed"] for check in checks)
    return {
        "replay_status": "verified" if passed else "mismatch",
        "passed_checks": sum(check["passed"] for check in checks),
        "total_checks": len(checks),
        "checks": checks,
        "final_ability_estimate": state.ability_estimate,
        "final_ability_se": state.ability_se,
    }


def verify_cat_selection(decision: dict[str, Any]) -> dict[str, Any]:
    """Verify one frozen CAT selection, including its candidate set and RNG draw.

    This proves the selected item follows the recorded candidate pool, policy,
    deterministic tie rules and (for stratified steps) Python RNG seed. It does
    not prove that the database supplied a complete/eligible pool at delivery;
    that pool is frozen as evidence for independent review.
    """
    if not isinstance(decision, dict) or decision.get("version") != CAT_SELECTION_VERSION:
        raise PlacementReplayError("unsupported CAT selection evidence version")
    if decision.get("rng_algorithm") != "sha256-rejection-v1":
        raise PlacementReplayError("unsupported CAT RNG algorithm")
    config = decision.get("engine_config")
    if not isinstance(config, dict) or set(config) != {
        "min_questions", "max_questions", "se_threshold",
        "skip_threshold", "skip_min_questions",
    }:
        raise PlacementReplayError("CAT selection evidence has incomplete engine config")
    available_data = decision.get("available")
    if not isinstance(available_data, list) or not available_data:
        raise PlacementReplayError("CAT selection evidence has no frozen available pool")
    ids = [row.get("item_id") for row in available_data if isinstance(row, dict)]
    if len(ids) != len(available_data) or any(not isinstance(x, str) or not x for x in ids):
        raise PlacementReplayError("CAT selection evidence contains invalid candidates")
    if ids != sorted(ids) or len(ids) != len(set(ids)):
        raise PlacementReplayError("CAT candidate pool is not uniquely sorted")
    for row in available_data:
        if row.get("band") not in _BANDS or not isinstance(row.get("module_id"), str):
            raise PlacementReplayError("CAT candidate band/module evidence is invalid")
        for field in ("difficulty", "discrimination", "guessing"):
            value = row.get(field)
            if not isinstance(value, (int, float)) or not math.isfinite(value):
                raise PlacementReplayError(f"CAT candidate {field} is invalid")
    items = [
        IRTItem(
            item_id=row["item_id"],
            difficulty=row["difficulty"],
            discrimination=row["discrimination"],
            guessing=row["guessing"],
            skill_ids=list(row.get("skill_ids", [])),
        )
        for row in available_data
    ]
    step = decision.get("step")
    if not isinstance(step, int) or step < 1:
        raise PlacementReplayError("CAT selection step is invalid")
    policy = decision.get("policy")
    requested_band = decision.get("requested_band")
    if requested_band not in _BANDS:
        raise PlacementReplayError("CAT requested band is invalid")

    def by_distance(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        target = _BANDS.index(requested_band)
        for distance in range(len(_BANDS)):
            near = [
                row for row in rows
                if isinstance(row.get("band"), str)
                and row["band"] in _BANDS
                and abs(_BANDS.index(row["band"]) - target) == distance
            ]
            if near:
                return near
        return []

    if policy == "stratified-module-balance":
        if step > 15:
            raise PlacementReplayError("stratified policy is invalid after step 15")
        candidates = by_distance(available_data)
        usage = decision.get("module_usage")
        if not isinstance(usage, dict):
            raise PlacementReplayError("CAT module usage evidence is missing")
        if not candidates:
            raise PlacementReplayError("CAT selection has no candidates after band filtering")
        try:
            usage_values = [int(usage.get(row["module_id"], 0)) for row in candidates]
            if any(value < 0 for value in usage_values):
                raise ValueError
            fewest = min(usage_values)
        except (ValueError, TypeError):
            raise PlacementReplayError("CAT module usage evidence is invalid") from None
        candidates = [
            row for row in candidates
            if int(usage.get(row["module_id"], 0)) == fewest
        ]
        if decision.get("minimum_module_usage") != fewest:
            raise PlacementReplayError("CAT minimum module usage does not match candidates")
        if decision.get("candidates") != [row["item_id"] for row in candidates]:
            raise PlacementReplayError("CAT stratified candidate list does not match frozen pool")
        seed = decision.get("rng_seed")
        index = decision.get("chosen_index")
        if not isinstance(seed, int) or seed < 0 or seed >= 2**128:
            raise PlacementReplayError("CAT RNG seed is invalid")
        if not isinstance(index, int) or not 0 <= index < len(candidates):
            raise PlacementReplayError("CAT RNG index is invalid")
        expected_index = cat_rng_index(seed, len(candidates))
        if index != expected_index:
            raise PlacementReplayError("CAT RNG draw does not match frozen seed")
        selected = candidates[index]["item_id"]
    elif policy == "fisher-information":
        if step <= 15:
            raise PlacementReplayError("adaptive policy is invalid during stratified steps")
        candidates = by_distance(available_data)
        if not candidates:
            raise PlacementReplayError("CAT adaptive selection has no candidates after band filtering")
        ability = decision.get("ability_estimate_before")
        if not isinstance(ability, (int, float)) or not math.isfinite(ability):
            raise PlacementReplayError("CAT pre-selection ability estimate is invalid")
        engine = PlacementEngine(items=items, **config)
        scores = [
            {
                "item_id": row["item_id"],
                "fisher_information": engine.fisher_information(
                    ability,
                    next(item for item in items if item.item_id == row["item_id"]),
                ),
            }
            for row in candidates
        ]
        recorded = decision.get("candidate_scores")
        if not isinstance(recorded, list) or len(recorded) != len(scores):
            raise PlacementReplayError("CAT Fisher candidate score list is incomplete")
        for actual, expected in zip(recorded, scores, strict=True):
            recorded_score = actual.get("fisher_information")
            if (
                actual.get("item_id") != expected["item_id"]
                or not isinstance(recorded_score, (int, float))
                or not math.isfinite(recorded_score)
                or not math.isclose(
                    recorded_score, expected["fisher_information"],
                    rel_tol=1e-12, abs_tol=1e-12,
                )
            ):
                raise PlacementReplayError("CAT Fisher information evidence mismatch")
        selected = max(scores, key=lambda row: row["fisher_information"])["item_id"]
    else:
        raise PlacementReplayError("unsupported CAT selection policy")

    passed = selected == decision.get("selected_item_id")
    return {
        "replay_status": "verified" if passed else "mismatch",
        "selected_item_id": selected,
        "recorded_item_id": decision.get("selected_item_id"),
        "checks": [
            {"check": "candidate_pool", "passed": True},
            {"check": "selection_policy", "passed": True},
            {"check": "selected_item", "passed": passed},
        ],
    }
