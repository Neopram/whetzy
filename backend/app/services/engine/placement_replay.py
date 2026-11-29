"""Deterministic replay for the EAP ability updates in a CAT placement sitting.

This verifies the historical posterior sequence from frozen delivered item
parameters and per-step outcomes. It deliberately does not claim to replay
randomized item selection: the historical candidate pool/RNG seed is not yet
part of the delivery contract.
"""
from __future__ import annotations

import math
from typing import Any

from app.services.engine.placement import IRTItem, PlacementEngine

SUPPORTED_VERSION = "cat-eap-grid-v1"


class PlacementReplayError(ValueError):
    """Raised when a placement event lacks a supported frozen replay contract."""


def replay_placement_sequence(events: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(events, list) or not events:
        raise PlacementReplayError("placement replay requires at least one event")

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
            state = engine.__class__.__module__  # replaced below; keep construction explicit
            from app.services.engine.placement import PlacementState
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
        ability_ok = math.isclose(state.ability_estimate, expected.get("ability_estimate_after"), rel_tol=1e-12, abs_tol=1e-12)
        se_ok = math.isclose(state.ability_se, expected.get("ability_se_after"), rel_tol=1e-12, abs_tol=1e-12)
        count_ok = len(state.responses) == expected.get("responses_after")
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
