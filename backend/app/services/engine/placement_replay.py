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
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0 or seed >= 2**128:
        raise PlacementReplayError("CAT RNG seed is invalid")
    if (
        isinstance(candidate_count, bool)
        or not isinstance(candidate_count, int)
        or not 1 <= candidate_count <= 2**64
    ):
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
    if any(
        isinstance(event.get("step"), bool) or not isinstance(event.get("step"), int)
        for event in events
    ):
        raise PlacementReplayError("placement replay contains an invalid step")
    ordered = sorted(events, key=lambda event: event["step"])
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
    state: PlacementState | None = None
    checks: list[dict[str, Any]] = []

    for index, event in enumerate(ordered, start=1):
        if isinstance(event.get("step"), bool) or event.get("step") != index or event.get("version") != version or event.get("config") != config:
            raise PlacementReplayError("placement sequence has a gap or mixed replay contracts")
        item_data = event.get("item")
        if not isinstance(item_data, dict):
            raise PlacementReplayError(f"step {index}: missing frozen item parameters")
        item_id = item_data.get("item_id")
        if not isinstance(item_id, str) or not item_id:
            raise PlacementReplayError(f"step {index}: invalid item id")
        try:
            item = IRTItem(
                item_id=item_id,
                difficulty=item_data["difficulty"],
                discrimination=item_data["discrimination"],
                guessing=item_data["guessing"],
                skill_ids=list(item_data.get("skill_ids", [])),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise PlacementReplayError(f"step {index}: frozen IRT item is malformed") from exc
        if engine is None:
            try:
                engine = PlacementEngine(items=[item], **config)
            except (TypeError, ValueError) as exc:
                raise PlacementReplayError("placement EAP engine config is invalid") from exc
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
        if engine is None or state is None:
            raise PlacementReplayError("placement replay engine state was not initialized")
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

    if state is None:
        raise PlacementReplayError("placement replay did not reconstruct any posterior state")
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
    """Verify one frozen CAT selection and its decision inputs."""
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
        raise PlacementReplayError("CAT selection evidence has no frozen candidate pool")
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
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise PlacementReplayError(f"CAT candidate {field} is invalid")

    try:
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
        engine = PlacementEngine(items=items, **config)
    except (KeyError, TypeError, ValueError) as exc:
        raise PlacementReplayError("CAT item or engine configuration is invalid") from exc
    step = decision.get("step")
    if isinstance(step, bool) or not isinstance(step, int) or not 1 <= step <= 20:
        raise PlacementReplayError("CAT selection step is invalid")

    administered = decision.get("administered_ids")
    if (
        not isinstance(administered, list)
        or any(not isinstance(value, str) or not value for value in administered)
        or administered != sorted(set(administered))
        or len(administered) != step - 1
        or set(ids).intersection(administered)
    ):
        raise PlacementReplayError("CAT administered-item history is inconsistent")

    band_counts = decision.get("available_band_counts")
    if not isinstance(band_counts, dict) or set(band_counts) - set(_BANDS):
        raise PlacementReplayError("CAT available-band counts are missing or invalid")
    if any(
        isinstance(value, bool) or not isinstance(value, int) or value < 0
        for value in band_counts.values()
    ):
        raise PlacementReplayError("CAT available-band counts contain invalid values")

    candidate_counts: dict[str, int] = {}
    for row in available_data:
        candidate_counts[row["band"]] = candidate_counts.get(row["band"], 0) + 1
    nonempty_bands = [
        band for band in _BANDS if band_counts.get(band, 0) > 0
    ]
    if not nonempty_bands:
        raise PlacementReplayError("CAT frozen available-band counts are empty")
    policy = decision.get("policy")
    requested_band = decision.get("requested_band")
    if requested_band not in _BANDS:
        raise PlacementReplayError("CAT requested band is invalid")
    nearest_distance = min(
        abs(_BANDS.index(band) - _BANDS.index(requested_band))
        for band in nonempty_bands
    )
    expected_bands = {
        band for band in nonempty_bands
        if abs(_BANDS.index(band) - _BANDS.index(requested_band)) == nearest_distance
    }
    if set(candidate_counts) != expected_bands or any(
        candidate_counts.get(band, 0) != band_counts.get(band, 0)
        for band in expected_bands
    ):
        raise PlacementReplayError("CAT candidate pool does not match nearest-band fallback")
    frontier = decision.get("frontier_evidence")
    if not isinstance(frontier, list) or len(frontier) != min(step - 1, 15):
        raise PlacementReplayError("CAT frontier evidence length does not match the administered history")
    frontier_ids: set[str] = set()
    for row in frontier:
        if not isinstance(row, dict):
            raise PlacementReplayError("CAT frontier evidence contains a non-object row")
        question_id, band, correct = row.get("question_id"), row.get("band"), row.get("correct")
        if (
            not isinstance(question_id, str) or not question_id
            or question_id in frontier_ids
            or question_id not in administered
            or (band is not None and band not in _BANDS)
            or not isinstance(correct, bool)
        ):
            raise PlacementReplayError("CAT frontier evidence contains invalid values")
        frontier_ids.add(question_id)

    if policy == "stratified-module-balance":
        if step > 15:
            raise PlacementReplayError("stratified policy is invalid after step 15")
        if requested_band != _BANDS[(step - 1) // 5]:
            raise PlacementReplayError("stratified requested band does not match fixed step schedule")
        candidates = available_data
        usage = decision.get("module_usage")
        if not isinstance(usage, dict) or any(
            not isinstance(module_id, str)
            or not module_id
            or isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
            for module_id, value in usage.items()
        ):
            raise PlacementReplayError("CAT module usage evidence is missing or invalid")
        try:
            usage_values = []
            for row in candidates:
                value = usage.get(row["module_id"], 0)
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    raise ValueError
                usage_values.append(value)
            fewest = min(usage_values)
        except (ValueError, TypeError):
            raise PlacementReplayError("CAT module usage evidence is invalid") from None
        candidates = [
            row for row in candidates
            if usage.get(row["module_id"], 0) == fewest
        ]
        minimum_usage = decision.get("minimum_module_usage")
        if (
            isinstance(minimum_usage, bool)
            or not isinstance(minimum_usage, int)
            or minimum_usage != fewest
        ):
            raise PlacementReplayError("CAT minimum module usage does not match candidates")
        if decision.get("candidates") != [row["item_id"] for row in candidates]:
            raise PlacementReplayError("CAT stratified candidate list does not match frozen pool")
        seed = decision.get("rng_seed")
        index = decision.get("chosen_index")
        if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0 or seed >= 2**128:
            raise PlacementReplayError("CAT RNG seed is invalid")
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(candidates):
            raise PlacementReplayError("CAT RNG index is invalid")
        if index != cat_rng_index(seed, len(candidates)):
            raise PlacementReplayError("CAT RNG draw does not match frozen seed")
        selected = candidates[index]["item_id"]

    elif policy == "fisher-information":
        if step <= 15:
            raise PlacementReplayError("adaptive policy is invalid during stratified steps")
        expected_band = _BANDS[-1]
        for band in _BANDS:
            outcomes = [row["correct"] for row in frontier if row["band"] == band]
            if outcomes and sum(outcomes) / len(outcomes) < 0.6:
                expected_band = band
                break
        if requested_band != expected_band:
            raise PlacementReplayError("CAT requested band does not match frozen frontier evidence")

        ability = decision.get("ability_estimate_before")
        if (
            isinstance(ability, bool)
            or not isinstance(ability, (int, float))
            or not math.isfinite(ability)
        ):
            raise PlacementReplayError("CAT pre-selection ability estimate is invalid")
        item_by_id = {item.item_id: item for item in items}
        scores = [
            {
                "item_id": row["item_id"],
                "fisher_information": engine.fisher_information(ability, item_by_id[row["item_id"]]),
            }
            for row in available_data
        ]
        recorded = decision.get("candidate_scores")
        if not isinstance(recorded, list) or len(recorded) != len(scores):
            raise PlacementReplayError("CAT Fisher candidate score list is incomplete")
        for actual, expected in zip(recorded, scores, strict=True):
            if not isinstance(actual, dict):
                raise PlacementReplayError("CAT Fisher score evidence contains a non-object row")
            recorded_score = actual.get("fisher_information")
            if (
                actual.get("item_id") != expected["item_id"]
                or isinstance(recorded_score, bool)
                or not isinstance(recorded_score, (int, float))
                or not math.isfinite(recorded_score)
                or not math.isclose(
                    recorded_score, expected["fisher_information"],
                    rel_tol=1e-12, abs_tol=1e-12,
                )
            ):
                raise PlacementReplayError("CAT Fisher information evidence mismatch")
        best_score = max(row["fisher_information"] for row in scores)
        best = [
            row for row in scores
            if math.isclose(
                row["fisher_information"], best_score,
                rel_tol=1e-14, abs_tol=1e-14,
            )
        ]
        selected = best[0]["item_id"]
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


def replay_placement_sitting(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Replay CAT selection and EAP as one linked historical sitting.

    Each row contains the frozen selection attached to the delivered question
    and the EAP transition recorded after its answer. The link checks ensure
    the selected item was the item answered, the administered history is
    continuous, the CAT ability input equals the preceding EAP output, and the
    adaptive frontier is derived from the first 15 recorded outcomes.
    """
    if not isinstance(events, list) or not events:
        raise PlacementReplayError("placement sitting replay requires events")
    if any(not isinstance(event, dict) for event in events):
        raise PlacementReplayError("placement sitting contains a non-object event")
    for event in events:
        selection = event.get("selection")
        if (
            not isinstance(selection, dict)
            or isinstance(selection.get("step"), bool)
            or not isinstance(selection.get("step"), int)
        ):
            raise PlacementReplayError("placement sitting contains an invalid CAT step")
    ordered = sorted(events, key=lambda event: event["selection"]["step"])
    posterior_events: list[dict[str, Any]] = []
    selection_checks: list[dict[str, Any]] = []

    for index, event in enumerate(ordered, start=1):
        selection = event.get("selection")
        posterior = event.get("posterior")
        if not isinstance(selection, dict) or not isinstance(posterior, dict):
            raise PlacementReplayError(f"step {index}: missing selection or posterior evidence")
        if selection.get("step") != index or posterior.get("step") != index:
            raise PlacementReplayError("placement sitting has a missing or duplicated step")
        selection_result = verify_cat_selection(selection)
        if selection_result.get("replay_status") != "verified":
            raise PlacementReplayError(f"step {index}: CAT selection evidence does not replay")
        item = posterior.get("item")
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("item_id"), str)
            or not item["item_id"]
        ):
            raise PlacementReplayError(f"step {index}: posterior item identity is invalid")
        selected_id = selection_result.get("selected_item_id")
        if selected_id != item["item_id"]:
            raise PlacementReplayError(f"step {index}: CAT-selected item differs from answered item")

        # CAT selection and the EAP update must refer to the exact same frozen
        # IRT parameters. Verifying each snapshot independently is insufficient:
        # otherwise a selected question could be replayed with different
        # difficulty/discrimination/guessing values and both halves would pass.
        available = selection.get("available")
        selected_candidate = next(
            (
                row for row in available
                if isinstance(row, dict) and row.get("item_id") == selected_id
            ),
            None,
        )
        if not isinstance(selected_candidate, dict):
            raise PlacementReplayError(f"step {index}: selected CAT candidate is missing")
        if selection.get("engine_config") != posterior.get("config"):
            raise PlacementReplayError(f"step {index}: CAT/EAP engine configuration differs")
        for field in ("difficulty", "discrimination", "guessing"):
            candidate_value = selected_candidate.get(field)
            posterior_value = item.get(field)
            if (
                isinstance(candidate_value, bool)
                or not isinstance(candidate_value, (int, float))
                or not math.isfinite(candidate_value)
                or isinstance(posterior_value, bool)
                or not isinstance(posterior_value, (int, float))
                or not math.isfinite(posterior_value)
                or not math.isclose(
                    float(candidate_value),
                    float(posterior_value),
                    rel_tol=1e-12,
                    abs_tol=1e-12,
                )
            ):
                raise PlacementReplayError(
                    f"step {index}: posterior IRT {field} differs from selected CAT candidate"
                )
        candidate_skills = selected_candidate.get("skill_ids", [])
        posterior_skills = item.get("skill_ids", [])
        if (
            not isinstance(candidate_skills, list)
            or not isinstance(posterior_skills, list)
            or candidate_skills != posterior_skills
            or any(not isinstance(skill_id, str) or not skill_id for skill_id in candidate_skills)
        ):
            raise PlacementReplayError(
                f"step {index}: posterior IRT skill mapping differs from selected CAT candidate"
            )

        prior_ids = [
            row["posterior"]["item"]["item_id"]
            for row in ordered[: index - 1]
        ]
        if selection.get("administered_ids") != sorted(prior_ids):
            raise PlacementReplayError(f"step {index}: CAT administered history does not match sitting")

        expected_module_usage: dict[str, int] = {}
        for prior in ordered[: index - 1]:
            prior_selection = prior["selection"]
            prior_posterior = prior["posterior"]
            prior_item_id = prior_posterior["item"]["item_id"]
            prior_pool = prior_selection["available"]
            prior_item = next(
                (row for row in prior_pool if row.get("item_id") == prior_item_id),
                None,
            )
            if not isinstance(prior_item, dict) or not isinstance(prior_item.get("module_id"), str):
                raise PlacementReplayError("prior CAT evidence cannot reconstruct module usage")
            module_id = prior_item["module_id"]
            expected_module_usage[module_id] = expected_module_usage.get(module_id, 0) + 1
        if selection.get("module_usage") != dict(sorted(expected_module_usage.items())):
            raise PlacementReplayError(f"step {index}: CAT module usage differs from administered history")

        frontier_expected: list[dict[str, Any]] = []
        for prior in ordered[: min(index - 1, 15)]:
            prior_selection = prior.get("selection")
            prior_posterior = prior.get("posterior")
            prior_item = prior_posterior.get("item") if isinstance(prior_posterior, dict) else None
            prior_available = prior_selection.get("available") if isinstance(prior_selection, dict) else None
            if not isinstance(prior_item, dict) or not isinstance(prior_available, list) or not prior_available:
                raise PlacementReplayError("prior CAT evidence cannot reconstruct frontier bands")
            band = next(
                (row.get("band") for row in prior_available if row.get("item_id") == prior_item.get("item_id")),
                None,
            )
            frontier_expected.append({
                "question_id": prior_item["item_id"],
                "band": band,
                "correct": prior_posterior.get("correct"),
            })
        if selection.get("frontier_evidence") != frontier_expected:
            raise PlacementReplayError(f"step {index}: frozen frontier differs from prior delivered outcomes")

        expected_ability = 0.0
        if index > 1:
            previous_expected = ordered[index - 2]["posterior"].get("expected")
            if not isinstance(previous_expected, dict):
                raise PlacementReplayError("previous EAP posterior is missing")
            expected_ability = previous_expected.get("ability_estimate_after")
        actual_ability = selection.get("ability_estimate_before")
        if (
            isinstance(actual_ability, bool)
            or not isinstance(actual_ability, (int, float))
            or not math.isfinite(actual_ability)
            or isinstance(expected_ability, bool)
            or not isinstance(expected_ability, (int, float))
            or not math.isfinite(expected_ability)
            or not math.isclose(actual_ability, expected_ability, rel_tol=1e-12, abs_tol=1e-12)
        ):
            raise PlacementReplayError(f"step {index}: CAT ability input differs from preceding EAP output")

        posterior_events.append(posterior)
        selection_checks.append({
            "step": index,
            "check": "cat_eap_linkage",
            "passed": True,
        })

    eap_result = replay_placement_sequence(posterior_events)
    passed = eap_result["replay_status"] == "verified" and all(
        check["passed"] for check in selection_checks
    )
    return {
        "replay_status": "verified" if passed else "mismatch",
        "selection_checks": selection_checks,
        "eap_replay": eap_result,
        "passed_checks": sum(check["passed"] for check in selection_checks) + eap_result["passed_checks"],
        "total_checks": len(selection_checks) + eap_result["total_checks"],
    }
