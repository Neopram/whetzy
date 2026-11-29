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
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise TransitionReplayError("invalid ISO datetime in transition snapshot") from exc


def _close(left: Any, right: Any, *, abs_tol: float = 1e-9) -> bool:
    if isinstance(left, (int, float)) and not isinstance(left, bool):
        if not isinstance(right, (int, float)) or isinstance(right, bool):
            return False
        return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=abs_tol)
    return left == right


def replay_engine_transition(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Recompute a captured transition without reading mutable live state."""
    if not isinstance(snapshot, dict) or snapshot.get("snapshot_version") != 1:
        raise TransitionReplayError("unsupported engine transition snapshot version")

    required = {"captured_at", "source", "declared_unknown", "outcome", "question", "bkt", "elo", "fsrs"}
    missing = required - snapshot.keys()
    if missing:
        raise TransitionReplayError(f"incomplete transition snapshot: {sorted(missing)}")

    outcome = snapshot["outcome"]
    question = snapshot["question"]
    bkt_data = snapshot["bkt"]
    elo_data = snapshot["elo"]
    fsrs_data = snapshot["fsrs"]
    source = snapshot["source"]
    if source not in {"practice", "duel", "test_out", "placement"}:
        raise TransitionReplayError("unsupported evidence source")
    if (
        bkt_data.get("version") != "bkt-hmm-v1"
        or elo_data.get("version") != "two-sided-dynamic-k-v1"
        or fsrs_data.get("version") != "fsrs-6-local-v1"
    ):
        raise TransitionReplayError("unsupported adaptive engine algorithm version")
    declared_unknown = bool(snapshot["declared_unknown"])
    correct = bool(outcome["correct"])
    now = _datetime(snapshot["captured_at"])
    if now is None:
        raise TransitionReplayError("captured_at is required")

    # BKT: all six skill parameters and per-observation guess override are frozen.
    bkt_params = bkt_data.get("params")
    if not isinstance(bkt_params, dict):
        raise TransitionReplayError("BKT parameters are missing")
    bkt_model = BKTModel(SkillParams(**bkt_params))
    skill_id = question.get("skill_id")
    if not skill_id:
        raise TransitionReplayError("question skill_id is missing")
    bkt_state = SkillState(
        skill_id=str(skill_id),
        p_known=float(bkt_data["p_known_before"]),
        attempts=int(bkt_data["attempts_before"]),
        correct=int(bkt_data["correct_before"]),
    )
    if declared_unknown:
        bkt_model.update_unknown(bkt_state)
    else:
        bkt_model.update(bkt_state, correct, p_guess=bkt_data.get("p_guess_override"))
    bkt_unbounded = bkt_state.p_known
    bkt_bounded = bound_evidence(source, float(bkt_data["p_known_before"]), bkt_unbounded)

    # Elo: recreate each entity's dynamic K schedule from the captured config.
    user_data = elo_data["user"]
    item_data = elo_data["item"]
    user_entity = EloEntity(
        rating=float(user_data["rating_before"]),
        interactions=int(user_data["interactions_before"]),
        k_init=float(user_data["k_init"]),
        k_stable=float(user_data["k_stable"]),
        k_decay_n=int(user_data["k_decay_n"]),
    )
    item_entity = EloEntity(
        rating=float(item_data["rating_before"]),
        interactions=int(item_data["interactions_before"]),
        k_init=float(item_data["k_init"]),
        k_stable=float(item_data["k_stable"]),
        k_decay_n=int(item_data["k_decay_n"]),
    )
    scale = float(elo_data["scale"])
    rating_min = float(elo_data["rating_min"])
    rating_max = float(elo_data["rating_max"])
    expected_probability = 1.0 / (
        1.0 + math.pow(10, (item_entity.rating - user_entity.rating) / scale)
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
    before = fsrs_data.get("before")
    if not isinstance(before, dict):
        raise TransitionReplayError("FSRS pre-state is missing")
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
    missing_after = required_after - fsrs_data.get("after", {}).keys()
    if missing_after:
        raise TransitionReplayError(
            f"incomplete FSRS result: {sorted(missing_after)}"
        )
    weights = fsrs_data.get("weights")
    if not isinstance(weights, list) or len(weights) != 21:
        raise TransitionReplayError("FSRS-6 weights are incomplete")
    scheduler = FSRSScheduler(
        params=[float(value) for value in weights],
        desired_retention=float(fsrs_data["desired_retention"]),
        maximum_interval=int(fsrs_data["maximum_interval"]),
    )
    card = Card(
        stability=float(before["stability"] or 0.0),
        difficulty=float(before["difficulty"] or 0.0),
        elapsed_days=int(before["elapsed_days"]),
        scheduled_days=int(before["scheduled_days"]),
        reps=int(before["reps"]),
        lapses=int(before["lapses"]),
        state=str(before["state"]),
        due=_datetime(before.get("due")),
        last_review=_datetime(before.get("last_review")),
    )
    response_time_ms = int(outcome["response_time_ms"])
    expected_time_ms = max(1, int(question["expected_time_ms"]))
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
        "elo_expected_probability": _close(expected_probability, elo_data["expected_probability"]),
        "elo_dynamic_user_k": _close(user_data["k_effective"], _expected_k(user_data)),
        "elo_dynamic_item_k": _close(item_data["k_effective"], _expected_k(item_data)),
        "elo_user_interactions": user_entity.interactions == int(user_data["interactions_before"]) + 1,
        "fsrs_base_grade": expected_base_grade == int(fsrs_data["grade_base"]),
        "fsrs_same_day_cap": (
            expected_effective_grade == effective_grade
            and bool(fsrs_data["same_day_cap_applied"]) == (expected_base_grade != expected_effective_grade)
        ),
        "elo_user_rating": _close(user_entity.rating, user_data["rating_after"]),
        "elo_item_rating": _close(persisted_item_rating, item_data["rating_after"]),
        "elo_item_interactions": persisted_item_interactions == item_data["interactions_after"],
        "fsrs_stability": _close(replayed_card.stability, fsrs_data["after"]["stability"]),
        "fsrs_difficulty": _close(replayed_card.difficulty, fsrs_data["after"]["difficulty"]),
        "fsrs_due": replayed_card.due.isoformat() == fsrs_data["after"]["due"],
        "fsrs_effective_grade": replay_log.grade == effective_grade == fsrs_data["after"]["review_grade"],
        "fsrs_elapsed_days": replay_log.elapsed_days == fsrs_data["after"]["elapsed_days"],
        "fsrs_scheduled_days": replay_log.scheduled_days == fsrs_data["after"]["scheduled_days"],
        "fsrs_retrievability": _close(replay_log.retrievability, fsrs_data["after"]["retrievability"]),
    }
    return {
        "snapshot_version": 1,
        "replay_status": "verified" if all(checks.values()) else "mismatch",
        "checks": checks,
        "passed_checks": sum(checks.values()),
        "total_checks": len(checks),
    }
