"""Deterministic replay for versioned BKT/Elo/FSRS transition snapshots."""
from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from app.services.engine.bkt import BKTModel, SkillParams, SkillState
from app.services.engine.elo import EloEntity
from app.services.engine.evidence_policy import bound as bound_evidence
from app.services.engine.fsrs import Card, FSRSScheduler


class TransitionReplayError(ValueError):
    """Snapshot is incomplete, unsupported, or internally inconsistent."""


def _datetime(value: str | None) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TransitionReplayError("snapshot datetime must be an ISO string")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise TransitionReplayError("invalid ISO datetime in transition snapshot") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise TransitionReplayError("snapshot datetime must include a timezone")
    return parsed


def _close(left: Any, right: Any, *, abs_tol: float = 1e-9) -> bool:
    if isinstance(left, (int, float)) and not isinstance(left, bool):
        if not isinstance(right, (int, float)) or isinstance(right, bool):
            return False
        return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=abs_tol)
    return bool(left == right)


def _require_keys(value: Any, required: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TransitionReplayError(f"{label} must be an object")
    missing = required - value.keys()
    if missing:
        raise TransitionReplayError(f"incomplete {label}: {sorted(missing)}")
    return value




def _finite_number(value: Any, label: str, *, minimum: float | None = None,
                   maximum: float | None = None) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or (minimum is not None and value < minimum)
        or (maximum is not None and value > maximum)
    ):
        raise TransitionReplayError(f"{label} must be a finite number in the supported range")
    return float(value)


def _integer(value: Any, label: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise TransitionReplayError(f"{label} must be an integer >= {minimum}")
    return value


def replay_engine_transition(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Recompute a captured transition without reading mutable live state."""
    if (
        not isinstance(snapshot, dict)
        or isinstance(snapshot.get("snapshot_version"), bool)
        or not isinstance(snapshot.get("snapshot_version"), int)
        or snapshot["snapshot_version"] != 1
    ):
        raise TransitionReplayError("unsupported engine transition snapshot version")

    required = {"captured_at", "source", "declared_unknown", "outcome", "question", "bkt", "elo", "fsrs"}
    missing = required - snapshot.keys()
    if missing:
        raise TransitionReplayError(f"incomplete transition snapshot: {sorted(missing)}")

    outcome = _require_keys(
        snapshot["outcome"], {"correct", "response_time_ms"}, "outcome"
    )
    question = _require_keys(
        snapshot["question"], {"id", "skill_id", "expected_time_ms"}, "question"
    )
    bkt_data = _require_keys(
        snapshot["bkt"],
        {
            "version", "params", "p_known_before", "p_known_unbounded_after",
            "p_known_after_policy_bound", "p_guess_override", "attempts_before",
            "attempts_after", "correct_before", "correct_after", "unknown_before",
            "unknown_after", "practice_attempts_before", "practice_attempts_after",
        },
        "BKT snapshot",
    )
    elo_data = _require_keys(
        snapshot["elo"], {"version", "scale", "rating_min", "rating_max", "user", "item", "expected_probability"},
        "Elo snapshot",
    )
    fsrs_data = _require_keys(
        snapshot["fsrs"],
        {"version", "weights", "desired_retention", "maximum_interval", "grade_base", "grade_effective", "same_day_cap_applied", "before", "after"},
        "FSRS snapshot",
    )
    source = snapshot["source"]
    if not isinstance(source, str) or source not in {"practice", "duel", "test_out", "placement"}:
        raise TransitionReplayError("unsupported evidence source")
    if not isinstance(snapshot.get("declared_unknown"), bool):
        raise TransitionReplayError("declared_unknown must be a boolean")
    if not isinstance(outcome.get("correct"), bool):
        raise TransitionReplayError("outcome.correct must be a boolean")
    response_time_ms = outcome.get("response_time_ms")
    if (
        isinstance(response_time_ms, bool)
        or not isinstance(response_time_ms, int)
        or response_time_ms < 0
    ):
        raise TransitionReplayError("outcome.response_time_ms must be a non-negative integer")
    if not isinstance(question.get("id"), str) or not question["id"]:
        raise TransitionReplayError("question.id must be a non-empty string")
    if not isinstance(question.get("skill_id"), str) or not question["skill_id"]:
        raise TransitionReplayError("question.skill_id must be a non-empty string")
    expected_time_ms = question.get("expected_time_ms")
    if (
        isinstance(expected_time_ms, bool)
        or not isinstance(expected_time_ms, int)
        or expected_time_ms <= 0
    ):
        raise TransitionReplayError("question.expected_time_ms must be a positive integer")
    calibration_eligibility_ok = True
    if "calibration_eligible" in snapshot:
        assistance = snapshot.get("assistance_context")
        expected_eligible = (
            source == "practice"
            and not bool(snapshot.get("declared_unknown"))
            and isinstance(assistance, dict)
            and set(assistance) == {"hints_used", "tutor_used", "solution_seen"}
            and all(value is False for value in assistance.values())
        )
        calibration_eligibility_ok = (
            isinstance(snapshot.get("calibration_eligible"), bool)
            and snapshot["calibration_eligible"] == expected_eligible
        )
    if (
        bkt_data.get("version") != "bkt-hmm-v1"
        or elo_data.get("version") != "two-sided-dynamic-k-v1"
        or fsrs_data.get("version") != "fsrs-6-local-v1"
    ):
        raise TransitionReplayError("unsupported adaptive engine algorithm version")
    declared_unknown = snapshot["declared_unknown"]
    correct = outcome["correct"]
    now = _datetime(snapshot["captured_at"])
    if now is None:
        raise TransitionReplayError("captured_at is required")

    parameter_metadata = bkt_data.get("parameter_metadata")
    parameter_metadata_ok = parameter_metadata is None
    if parameter_metadata is not None:
        if isinstance(parameter_metadata, dict):
            parameter_version = parameter_metadata.get("parameter_version")
            parameter_source = parameter_metadata.get("source")
            parameter_status = parameter_metadata.get("status")
            provenance_digest = parameter_metadata.get("provenance_sha256")
            parameter_metadata_ok = (
                isinstance(parameter_version, str) and bool(parameter_version)
                and parameter_source in {"prior", "calibrated", "default"}
                and parameter_status in {"derived", "verified", "unverified"}
                and (
                    provenance_digest is None
                    or (
                        isinstance(provenance_digest, str)
                        and len(provenance_digest) == 64
                        and all(char in "0123456789abcdef" for char in provenance_digest)
                    )
                )
            )
            if parameter_source == "calibrated" and parameter_status == "verified":
                parameter_metadata_ok = parameter_metadata_ok and (
                    parameter_version == "bkt-calibrated-v1"
                    and isinstance(parameter_metadata.get("calibration_sample_size"), int)
                    and not isinstance(parameter_metadata.get("calibration_sample_size"), bool)
                    and parameter_metadata["calibration_sample_size"] > 0
                    and isinstance(parameter_metadata.get("calibration_user_count"), int)
                    and not isinstance(parameter_metadata.get("calibration_user_count"), bool)
                    and parameter_metadata["calibration_user_count"] > 0
                    and isinstance(parameter_metadata.get("calibrated_at"), str)
                    and bool(provenance_digest)
                )
            if parameter_source == "prior" and parameter_status == "derived":
                parameter_metadata_ok = parameter_metadata_ok and (
                    parameter_version == "bkt-content-prior-v1"
                    and bool(provenance_digest)
                )
        else:
            parameter_metadata_ok = False

    # BKT: all six skill parameters and per-observation guess override are frozen.
    bkt_params = _require_keys(
        bkt_data.get("params"),
        {"p_l0", "p_t", "p_g", "p_s", "p_dk_known", "p_dk_unknown"},
        "BKT parameters",
    )
    # Validate raw JSON types before any float()/int() conversion can normalize
    # a malformed historical event into a different transition.
    p_known_before = _finite_number(
        bkt_data["p_known_before"], "BKT p_known_before", minimum=0.0, maximum=1.0
    )
    for field in (
        "attempts_before", "attempts_after", "correct_before", "correct_after",
        "unknown_before", "unknown_after", "practice_attempts_before",
        "practice_attempts_after",
    ):
        _integer(bkt_data[field], f"BKT {field}")
    if bkt_data["correct_before"] > bkt_data["attempts_before"]:
        raise TransitionReplayError("BKT correct_before exceeds attempts_before")
    if bkt_data["correct_after"] > bkt_data["attempts_after"]:
        raise TransitionReplayError("BKT correct_after exceeds attempts_after")
    guess_override = bkt_data.get("p_guess_override")
    if guess_override is not None:
        _finite_number(guess_override, "BKT p_guess_override", minimum=0.0, maximum=1.0)
    try:
        bkt_model = BKTModel(SkillParams(**bkt_params))
    except (TypeError, ValueError) as exc:
        raise TransitionReplayError("BKT parameters are invalid") from exc
    skill_id = question.get("skill_id")
    if not skill_id:
        raise TransitionReplayError("question skill_id is missing")
    bkt_state = SkillState(
        skill_id=str(skill_id),
        p_known=p_known_before,
        attempts=bkt_data["attempts_before"],
        correct=bkt_data["correct_before"],
    )
    if declared_unknown:
        bkt_model.update_unknown(bkt_state)
    else:
        bkt_model.update(bkt_state, correct, p_guess=guess_override)
    bkt_unbounded = bkt_state.p_known
    bkt_bounded = bound_evidence(source, float(bkt_data["p_known_before"]), bkt_unbounded)

    # Elo: recreate each entity's dynamic K schedule from the captured config.
    user_data = _require_keys(
        elo_data["user"],
        {"rating_before", "rating_after", "interactions_before", "k_init", "k_stable", "k_decay_n", "k_effective"},
        "Elo user state",
    )
    item_data = _require_keys(
        elo_data["item"],
        {"rating_before", "rating_after", "interactions_before", "interactions_after", "k_init", "k_stable", "k_decay_n", "k_effective"},
        "Elo item state",
    )
    for label, entity in (("Elo user", user_data), ("Elo item", item_data)):
        for field in ("rating_before", "rating_after"):
            _finite_number(entity[field], f"{label} {field}")
        for field in ("k_init", "k_stable", "k_effective"):
            _finite_number(entity[field], f"{label} {field}", minimum=0.0)
        _integer(entity["interactions_before"], f"{label} interactions_before")
        _integer(entity["k_decay_n"], f"{label} k_decay_n", minimum=1)
    _integer(item_data["interactions_after"], "Elo item interactions_after")
    user_entity = EloEntity(
        rating=user_data["rating_before"],
        interactions=user_data["interactions_before"],
        k_init=user_data["k_init"],
        k_stable=user_data["k_stable"],
        k_decay_n=user_data["k_decay_n"],
    )
    item_entity = EloEntity(
        rating=item_data["rating_before"],
        interactions=item_data["interactions_before"],
        k_init=item_data["k_init"],
        k_stable=item_data["k_stable"],
        k_decay_n=item_data["k_decay_n"],
    )
    scale = _finite_number(elo_data["scale"], "Elo scale", minimum=1e-12)
    rating_min = _finite_number(elo_data["rating_min"], "Elo rating_min")
    rating_max = _finite_number(elo_data["rating_max"], "Elo rating_max")
    if not math.isfinite(scale) or scale <= 0 or not (
        math.isfinite(rating_min) and math.isfinite(rating_max) and rating_min < rating_max
    ):
        raise TransitionReplayError("invalid frozen Elo scale or rating bounds")
    if any(
        not rating_min <= entity.rating <= rating_max
        for entity in (user_entity, item_entity)
    ):
        raise TransitionReplayError("Elo pre-state rating is outside frozen bounds")
    expected_probability = 1.0 / (
        1.0 + math.pow(10, (item_entity.rating - user_entity.rating) / scale)
    )
    recorded_probability = _finite_number(
        elo_data["expected_probability"], "Elo expected_probability",
        minimum=0.0, maximum=1.0,
    )
    delta = (1.0 if correct else 0.0) - expected_probability
    user_entity.rating = max(
        rating_min, min(rating_max, user_entity.rating + user_entity.k * delta)
    )
    item_entity.rating = max(
        rating_min, min(rating_max, item_entity.rating - item_entity.k * delta)
    )
    user_entity.interactions += 1
    item_entity.interactions += 1
    persisted_item_rating = float(item_data["rating_before"]) if declared_unknown else item_entity.rating
    persisted_item_interactions = (
        int(item_data["interactions_before"])
        if declared_unknown else int(item_data["interactions_before"]) + 1
    )

    # FSRS: reconstruct the complete card state and exact scheduler configuration.
    before = _require_keys(
        fsrs_data.get("before"),
        {"stability", "difficulty", "due", "last_review", "reps", "lapses", "elapsed_days", "scheduled_days", "state"},
        "FSRS pre-state",
    )
    required_before = {
        "stability", "difficulty", "due", "last_review",
        "reps", "lapses", "elapsed_days", "scheduled_days", "state",
    }
    missing_before = required_before - before.keys()
    if missing_before:
        raise TransitionReplayError(
            f"incomplete FSRS pre-state: {sorted(missing_before)}"
        )
    required_after = {
        "stability", "difficulty", "due", "review_grade",
        "elapsed_days", "scheduled_days", "retrievability",
    }
    after = _require_keys(fsrs_data.get("after"), required_after, "FSRS result")
    same_day_cap_recorded = fsrs_data.get("same_day_cap_applied")
    if not isinstance(same_day_cap_recorded, bool):
        raise TransitionReplayError("FSRS same_day_cap_applied must be a boolean")
    for grade_field in ("grade_base", "grade_effective"):
        grade_value = fsrs_data.get(grade_field)
        if (
            isinstance(grade_value, bool)
            or not isinstance(grade_value, int)
            or not 1 <= grade_value <= 4
        ):
            raise TransitionReplayError(f"FSRS {grade_field} must be an integer from 1 to 4")
    for field in ("stability", "difficulty"):
        _finite_number(before[field], f"FSRS pre-state {field}", minimum=0.0)
    for field in ("reps", "lapses", "elapsed_days", "scheduled_days"):
        _integer(before[field], f"FSRS pre-state {field}")
    if (
        not isinstance(before["state"], str)
        or before["state"] not in {"new", "learning", "review", "relearning"}
    ):
        raise TransitionReplayError("FSRS pre-state has an unsupported card state")
    for field in ("stability", "difficulty", "retrievability"):
        _finite_number(after[field], f"FSRS result {field}", minimum=0.0)
    if after["retrievability"] > 1.0:
        raise TransitionReplayError("FSRS result retrievability must not exceed 1")
    if not isinstance(after["due"], str):
        raise TransitionReplayError("FSRS result due must be an ISO datetime string")
    _integer(after["review_grade"], "FSRS result review_grade", minimum=1)
    if after["review_grade"] > 4:
        raise TransitionReplayError("FSRS result review_grade must be from 1 to 4")
    _integer(after["elapsed_days"], "FSRS result elapsed_days")
    _integer(after["scheduled_days"], "FSRS result scheduled_days")
    weights = fsrs_data.get("weights")
    if not isinstance(weights, list) or len(weights) != 21:
        raise TransitionReplayError("FSRS-6 weights are incomplete")
    if not all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and math.isfinite(value) for value in weights
    ):
        raise TransitionReplayError("FSRS-6 weights must be finite numbers")
    desired_retention = _finite_number(
        fsrs_data["desired_retention"], "FSRS desired_retention",
        minimum=0.0, maximum=1.0,
    )
    if not 0.0 < desired_retention < 1.0:
        raise TransitionReplayError("FSRS desired_retention must be strictly between 0 and 1")
    maximum_interval = _integer(
        fsrs_data["maximum_interval"], "FSRS maximum_interval", minimum=1
    )
    scheduler = FSRSScheduler(
        params=[float(value) for value in weights],
        desired_retention=desired_retention,
        maximum_interval=maximum_interval,
    )
    card = Card(
        stability=float(before["stability"]),
        difficulty=float(before["difficulty"]),
        elapsed_days=before["elapsed_days"],
        scheduled_days=before["scheduled_days"],
        reps=before["reps"],
        lapses=before["lapses"],
        state=str(before["state"]),
        due=_datetime(before.get("due")),
        last_review=_datetime(before.get("last_review")),
    )
    # The input contract was type-checked above; never normalize malformed JSON
    # into a different historical event during replay.
    response_time_ms = outcome["response_time_ms"]
    expected_time_ms = question["expected_time_ms"]
    expected_base_grade = (
        1 if not correct
        else 4 if response_time_ms / expected_time_ms < 0.3
        else 3 if response_time_ms / expected_time_ms < 1.0
        else 2
    )
    same_day_cap = (
        card.state == "review"
        and card.last_review is not None
        and (now - card.last_review).days < 1
    )
    expected_effective_grade = min(expected_base_grade, 3) if same_day_cap else expected_base_grade
    effective_grade = int(fsrs_data["grade_effective"])
    replayed_card, replay_log = scheduler.review(card, effective_grade, now)

    def _expected_k(entity: dict[str, Any]) -> float:
        interactions = int(entity["interactions_before"])
        decay_n = int(entity["k_decay_n"])
        if decay_n < 1:
            raise TransitionReplayError("Elo k_decay_n must be positive")
        if interactions >= decay_n:
            return float(entity["k_stable"])
        ratio = interactions / decay_n
        return float(entity["k_init"]) + (
            float(entity["k_stable"]) - float(entity["k_init"])
        ) * ratio

    checks = {
        "calibration_eligibility": calibration_eligibility_ok,
        "bkt_parameter_metadata": parameter_metadata_ok,
        "bkt_unbounded_mastery": _close(bkt_unbounded, bkt_data["p_known_unbounded_after"]),
        "bkt_policy_bounded_mastery": _close(bkt_bounded, bkt_data["p_known_after_policy_bound"]),
        "bkt_attempts": bkt_state.attempts == bkt_data["attempts_after"],
        "bkt_correct_count": bkt_state.correct == bkt_data["correct_after"],
        "bkt_unknown_count": (
            int(bkt_data["unknown_before"]) + int(declared_unknown)
            == int(bkt_data["unknown_after"])
        ),
        "bkt_practice_attempts": (
            int(bkt_data["practice_attempts_before"])
            + int(source == "practice")
            == int(bkt_data["practice_attempts_after"])
        ),
        "elo_expected_probability": _close(expected_probability, recorded_probability),
        "elo_dynamic_user_k": _close(user_data["k_effective"], _expected_k(user_data)),
        "elo_dynamic_item_k": _close(item_data["k_effective"], _expected_k(item_data)),
        "elo_user_interactions": user_entity.interactions == int(user_data["interactions_before"]) + 1,
        "fsrs_base_grade": expected_base_grade == int(fsrs_data["grade_base"]),
        "fsrs_same_day_cap": (
            expected_effective_grade == effective_grade
            and same_day_cap_recorded == (expected_base_grade != expected_effective_grade)
        ),
        "elo_user_rating": _close(user_entity.rating, user_data["rating_after"]),
        "elo_item_rating": _close(persisted_item_rating, item_data["rating_after"]),
        "elo_item_interactions": persisted_item_interactions == item_data["interactions_after"],
        "fsrs_stability": _close(replayed_card.stability, after["stability"]),
        "fsrs_difficulty": _close(replayed_card.difficulty, after["difficulty"]),
        "fsrs_due": replayed_card.due is not None and replayed_card.due.isoformat() == after["due"],
        "fsrs_effective_grade": replay_log.grade == effective_grade == after["review_grade"],
        "fsrs_elapsed_days": replay_log.elapsed_days == after["elapsed_days"],
        "fsrs_scheduled_days": replay_log.scheduled_days == after["scheduled_days"],
        "fsrs_retrievability": _close(replay_log.retrievability, after["retrievability"]),
    }
    return {
        "snapshot_version": 1,
        "replay_status": "verified" if all(checks.values()) else "mismatch",
        "checks": checks,
        "passed_checks": sum(checks.values()),
        "total_checks": len(checks),
    }
