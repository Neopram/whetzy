"""Conservative, auditable BKT calibration from immutable practice transitions.

Only p_l0 and p_t are fitted. Guessing/slipping remain the content-derived
per-skill priors or per-item overrides already frozen on each event. Promotion
requires a user-level holdout improvement; dry-run is the default.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.bkt import SkillBKTParams
from app.models.content import Skill
from app.models.session import Response, StudySession
from app.services.engine.bkt_params import (
    SkillPopulation,
    collect_populations,
    derive_params,
)

CALIBRATION_VERSION = "bkt-calibrated-v1"
MIN_RESPONSES = 200
MIN_USERS = 30
MIN_SEQUENCE_LENGTH = 3
MIN_VALIDATION_USERS = 5
MIN_VALIDATION_IMPROVEMENT_PER_EVENT = 0.005
_EPS = 1e-9


@dataclass(frozen=True)
class Observation:
    correct: bool
    p_guess: float
    p_slip: float


@dataclass(frozen=True)
class Sequence:
    user_key: str
    observations: tuple[Observation, ...]


def _probability(value: object, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a numeric probability")
    result = float(value)
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be in [0, 1]")
    return result


def _predictive_log_likelihood(
    sequences: list[Sequence],
    p_l0: float,
    p_t: float,
) -> float:
    total = 0.0
    for sequence in sequences:
        known = p_l0
        for observation in sequence.observations:
            p_correct = (
                known * (1.0 - observation.p_slip)
                + (1.0 - known) * observation.p_guess
            )
            p_observed = p_correct if observation.correct else 1.0 - p_correct
            total += math.log(min(1.0 - _EPS, max(_EPS, p_observed)))
            if observation.correct:
                denominator = p_correct
                posterior = (
                    known * (1.0 - observation.p_slip) / denominator
                    if denominator > 0 else known
                )
            else:
                p_wrong = 1.0 - p_correct
                posterior = (
                    known * observation.p_slip / p_wrong
                    if p_wrong > 0 else known
                )
            known = posterior + (1.0 - posterior) * p_t
    return total


def _split_by_user(sequences: list[Sequence]) -> tuple[list[Sequence], list[Sequence]]:
    train: list[Sequence] = []
    validation: list[Sequence] = []
    for sequence in sequences:
        bucket = int(hashlib.sha256(sequence.user_key.encode()).hexdigest()[:2], 16) % 5
        (validation if bucket == 0 else train).append(sequence)
    return train, validation


def _grid_fit(sequences: list[Sequence], baseline_l0: float, baseline_t: float) -> tuple[float, float]:
    # Coarse grid followed by a local refinement. Deterministic and dependency-free.
    best = (baseline_l0, baseline_t)
    best_score = _predictive_log_likelihood(sequences, *best)
    coarse_l0 = [0.02 + i * 0.02 for i in range(30)]
    coarse_t = [0.01 + i * 0.02 for i in range(25)]
    for p_l0 in coarse_l0:
        for p_t in coarse_t:
            score = _predictive_log_likelihood(sequences, p_l0, p_t)
            if score > best_score:
                best, best_score = (p_l0, p_t), score
    center_l0, center_t = best
    for p_l0 in (
        min(0.60, max(0.02, center_l0 + offset * 0.005))
        for offset in range(-4, 5)
    ):
        for p_t in (
            min(0.50, max(0.01, center_t + offset * 0.005))
            for offset in range(-4, 5)
        ):
            score = _predictive_log_likelihood(sequences, p_l0, p_t)
            if score > best_score:
                best, best_score = (p_l0, p_t), score
    return best


def fit_parameters(
    sequences: list[Sequence],
    *,
    baseline_p_l0: float,
    baseline_p_t: float,
) -> dict[str, Any]:
    """Fit p_l0/p_t and validate against held-out users; never writes to DB."""
    baseline_p_l0 = _probability(baseline_p_l0, "baseline_p_l0")
    baseline_p_t = _probability(baseline_p_t, "baseline_p_t")
    if not 0.0 < baseline_p_t < 1.0:
        raise ValueError("baseline_p_t must be strictly between zero and one")

    valid: list[Sequence] = []
    for sequence in sequences:
        if (
            not isinstance(sequence, Sequence)
            or not isinstance(sequence.user_key, str)
            or not sequence.user_key
            or len(sequence.observations) < MIN_SEQUENCE_LENGTH
            or any(not isinstance(item, Observation) for item in sequence.observations)
            or any(not isinstance(item.correct, bool) for item in sequence.observations)
        ):
            continue
        observations = tuple(
            Observation(
                correct=observation.correct,
                p_guess=_probability(observation.p_guess, "p_guess"),
                p_slip=_probability(observation.p_slip, "p_slip"),
            )
            for observation in sequence.observations
        )
        valid.append(Sequence(sequence.user_key, observations))

    response_count = sum(len(sequence.observations) for sequence in valid)
    user_count = len({sequence.user_key for sequence in valid})
    train, validation = _split_by_user(valid)
    train_users = len({sequence.user_key for sequence in train})
    validation_users = len({sequence.user_key for sequence in validation})
    result: dict[str, Any] = {
        "status": "insufficient_data",
        "sample_size": response_count,
        "user_count": user_count,
        "sequence_count": len(valid),
        "train_user_count": train_users,
        "validation_user_count": validation_users,
        "baseline": {"p_l0": baseline_p_l0, "p_t": baseline_p_t},
    }
    if (
        response_count < MIN_RESPONSES
        or user_count < MIN_USERS
        or train_users < MIN_USERS - MIN_VALIDATION_USERS
        or validation_users < MIN_VALIDATION_USERS
    ):
        return result

    fitted_l0, fitted_t = _grid_fit(train, baseline_p_l0, baseline_p_t)
    baseline_ll = _predictive_log_likelihood(validation, baseline_p_l0, baseline_p_t)
    fitted_ll = _predictive_log_likelihood(validation, fitted_l0, fitted_t)
    validation_count = sum(len(sequence.observations) for sequence in validation)
    improvement = (fitted_ll - baseline_ll) / max(1, validation_count)
    accepted = (
        improvement >= MIN_VALIDATION_IMPROVEMENT_PER_EVENT
        and 0.02 < fitted_l0 < 0.60
        and 0.01 < fitted_t < 0.50
    )
    result.update({
        "status": "accepted" if accepted else "rejected",
        "fitted": {"p_l0": fitted_l0, "p_t": fitted_t},
        "validation": {
            "response_count": validation_count,
            "baseline_log_likelihood": baseline_ll,
            "fitted_log_likelihood": fitted_ll,
            "improvement_per_response": improvement,
        },
        "method": "bkt-user-holdout-grid-v1",
    })
    return result


async def collect_practice_sequences(
    db: AsyncSession,
    skill_id: str,
    *,
    baseline_p_l0: float,
    baseline_p_t: float,
) -> tuple[list[Sequence], str]:
    """Build only contiguous, first-attempt practice sequences from frozen events."""
    rows = (
        await db.execute(
            select(
                Response,
                StudySession.user_id,
                StudySession.assistance_audit_version,
            )
            .join(StudySession, StudySession.id == Response.session_id)
            .where(
                StudySession.assistance_audit_version == 1,
                Response.engine_transition_snapshot.is_not(None),
                Response.engine_transition_snapshot["source"].as_string() == "practice",
                Response.engine_transition_snapshot["question"]["skill_id"].as_string() == skill_id,
            )
            .order_by(StudySession.user_id, Response.created_at, Response.id)
        )
    ).all()

    by_user: dict[str, list[dict[str, Any]]] = {}
    digest_rows: list[dict[str, Any]] = []
    for response, user_id, assistance_audit_version in rows:
        if assistance_audit_version != 1:
            continue
        event = response.engine_transition_snapshot
        if not isinstance(event, dict) or event.get("source") != "practice":
            continue
        if (
            event.get("snapshot_version") != 1
            or event.get("declared_unknown") is not False
            or response.declared_unknown
            or event.get("calibration_eligible") is not True
        ):
            continue
        assistance = event.get("assistance_context")
        if (
            not isinstance(assistance, dict)
            or set(assistance) != {"hints_used", "tutor_used", "solution_seen"}
            or any(value is not False for value in assistance.values())
        ):
            continue
        question = event.get("question")
        bkt = event.get("bkt")
        outcome = event.get("outcome")
        if (
            not isinstance(question, dict)
            or question.get("skill_id") != skill_id
            or question.get("id") != str(response.question_id)
        ):
            continue
        if (
            not isinstance(bkt, dict)
            or bkt.get("version") != "bkt-hmm-v1"
            or not isinstance(outcome, dict)
        ):
            continue
        params = bkt.get("params")
        parameter_metadata = bkt.get("parameter_metadata")
        if not isinstance(params, dict) or not isinstance(parameter_metadata, dict):
            continue
        parameter_source = parameter_metadata.get("source")
        parameter_status = parameter_metadata.get("status")
        parameter_version = parameter_metadata.get("parameter_version")
        provenance_digest = parameter_metadata.get("provenance_sha256")
        digest_valid = (
            isinstance(provenance_digest, str)
            and len(provenance_digest) == 64
            and all(char in "0123456789abcdef" for char in provenance_digest)
        )
        if not digest_valid:
            continue
        if parameter_source == "prior":
            if parameter_status != "derived" or parameter_version != "bkt-content-prior-v1":
                continue
        elif parameter_source == "calibrated":
            if (
                parameter_status != "verified"
                or parameter_version != CALIBRATION_VERSION
                or not isinstance(parameter_metadata.get("calibration_sample_size"), int)
                or isinstance(parameter_metadata.get("calibration_sample_size"), bool)
                or parameter_metadata["calibration_sample_size"] <= 0
                or not isinstance(parameter_metadata.get("calibration_user_count"), int)
                or isinstance(parameter_metadata.get("calibration_user_count"), bool)
                or parameter_metadata["calibration_user_count"] <= 0
                or not isinstance(parameter_metadata.get("calibrated_at"), str)
            ):
                continue
        else:
            continue
        correct = outcome.get("correct")
        if not isinstance(correct, bool) or correct != response.correct:
            continue
        attempts_before = bkt.get("attempts_before")
        attempts_after = bkt.get("attempts_after")
        p_known_before = bkt.get("p_known_before")
        p_known_after = bkt.get("p_known_after_policy_bound")
        p_known_unbounded_after = bkt.get("p_known_unbounded_after")
        p_l0 = params.get("p_l0")
        p_t = params.get("p_t")
        if (
            isinstance(attempts_before, bool) or not isinstance(attempts_before, int)
            or isinstance(attempts_after, bool) or not isinstance(attempts_after, int)
            or attempts_after != attempts_before + 1
        ):
            continue
        try:
            p_known_before = _probability(p_known_before, "p_known_before")
            p_known_after = _probability(p_known_after, "p_known_after")
            p_known_unbounded_after = _probability(
                p_known_unbounded_after, "p_known_unbounded_after"
            )
            p_l0 = _probability(p_l0, "p_l0")
            p_t = _probability(p_t, "p_t")
            if (
                not math.isclose(p_l0, baseline_p_l0, rel_tol=1e-9, abs_tol=1e-9)
                or not math.isclose(p_t, baseline_p_t, rel_tol=1e-9, abs_tol=1e-9)
            ):
                continue
            p_guess = params.get("p_g") if bkt.get("p_guess_override") is None else bkt.get("p_guess_override")
            p_guess = _probability(p_guess, "p_guess")
            p_slip = _probability(params.get("p_s"), "p_s")
        except ValueError:
            continue

        # Independently replay the exact BKT forward update before admitting
        # this event into a calibration sample. The immutable snapshot's
        # posterior must agree with the recorded outcome, item guess override,
        # slip and learning parameters; a self-consistent sequence alone is
        # not enough if one row's posterior was corrupted.
        if correct:
            numerator = p_known_before * (1.0 - p_slip)
            denominator = numerator + (1.0 - p_known_before) * p_guess
        else:
            numerator = p_known_before * p_slip
            denominator = numerator + (1.0 - p_known_before) * (1.0 - p_guess)
        posterior = numerator / denominator if denominator > 0 else p_known_before
        expected_unbounded_after = posterior + (1.0 - posterior) * p_t
        if (
            not math.isclose(
                p_known_after,
                p_known_unbounded_after,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
            or not math.isclose(
                p_known_unbounded_after,
                expected_unbounded_after,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
        ):
            continue
        user_key = hashlib.sha256(str(user_id).encode()).hexdigest()
        row: dict[str, Any] = {
            "user_key": user_key,
            "response_id": str(response.id),
            "question_id": str(response.question_id),
            "attempts_before": attempts_before,
            "attempts_after": attempts_after,
            "calibration_eligible": True,
            "assistance_context": assistance,
            "p_known_before": p_known_before,
            "p_known_after": p_known_after,
            "p_l0": p_l0,
            "p_t": p_t,
            "parameter_metadata": parameter_metadata,
            "observation": Observation(correct, p_guess, p_slip),
        }
        by_user.setdefault(user_key, []).append(row)

    sequences: list[Sequence] = []
    for user_key, events in by_user.items():
        events.sort(key=lambda item: (item["attempts_before"], item["response_id"]))
        starts = [
            index for index, event in enumerate(events)
            if event["attempts_before"] == 0
            and math.isclose(event["p_known_before"], event["p_l0"], rel_tol=1e-6, abs_tol=1e-6)
        ]
        if not starts:
            continue
        start = starts[0]
        chain = [events[start]]
        for event in events[start + 1:]:
            previous = chain[-1]
            if (
                event["attempts_before"] != previous["attempts_before"] + 1
                or not math.isclose(
                    event["p_known_before"], previous["p_known_after"],
                    rel_tol=1e-6, abs_tol=1e-6,
                )
                or not math.isclose(event["p_l0"], previous["p_l0"], rel_tol=1e-6, abs_tol=1e-6)
                or not math.isclose(event["p_t"], previous["p_t"], rel_tol=1e-6, abs_tol=1e-6)
            ):
                break
            chain.append(event)
        if len(chain) >= MIN_SEQUENCE_LENGTH:
            sequences.append(Sequence(
                user_key=user_key,
                observations=tuple(item["observation"] for item in chain),
            ))
            digest_rows.extend({
                "response_id": item["response_id"],
                "question_id": item["question_id"],
                "user_key": item["user_key"],
                "attempts_before": item["attempts_before"],
                "attempts_after": item["attempts_after"],
                "calibration_eligible": item["calibration_eligible"],
                "assistance_context": item["assistance_context"],
                "correct": item["observation"].correct,
                "p_guess": item["observation"].p_guess,
                "p_slip": item["observation"].p_slip,
                "p_l0": item["p_l0"],
                "p_t": item["p_t"],
                "p_known_before": item["p_known_before"],
                "p_known_after": item["p_known_after"],
                "parameter_metadata": item["parameter_metadata"],
            } for item in chain)

    canonical = json.dumps(sorted(digest_rows, key=lambda row: row["response_id"]), sort_keys=True, separators=(",", ":"))
    return sequences, hashlib.sha256(canonical.encode()).hexdigest()


async def calibrate_skill(
    db: AsyncSession,
    skill_id: str,
    *,
    promote: bool = False,
) -> dict[str, Any]:
    """Evaluate one skill. Database mutation occurs only when promote=True."""
    # Lock the parent skill row even when no parameter row exists yet.
    # This serializes first-time promotions for the same skill and prevents two
    # concurrent calibrators from both observing an absent SkillBKTParams row.
    exists = await db.scalar(
        select(Skill.id).where(Skill.id == skill_id).with_for_update()
    )
    if exists is None:
        raise ValueError(f"unknown skill_id: {skill_id}")
    row = (
        await db.execute(
            select(SkillBKTParams).where(SkillBKTParams.skill_id == skill_id).with_for_update()
        )
    ).scalar_one_or_none()
    if row is None:
        populations = await collect_populations(db)
        content_prior = derive_params(
            populations.get(skill_id, SkillPopulation(skill_id=skill_id))
        )
        baseline = SkillBKTParams(
            skill_id=skill_id,
            p_l0=content_prior.p_l0,
            p_t=content_prior.p_t,
            p_g=content_prior.p_g,
            p_s=content_prior.p_s,
            p_dk_known=content_prior.p_dk_known,
            p_dk_unknown=content_prior.p_dk_unknown,
        )
    else:
        baseline = row
    if promote and row is not None and row.source == "calibrated":
        raise ValueError("skill already has calibrated parameters; replacement requires a separate reviewed workflow")

    sequences, data_digest = await collect_practice_sequences(
        db,
        skill_id,
        baseline_p_l0=baseline.p_l0,
        baseline_p_t=baseline.p_t,
    )
    result = fit_parameters(
        sequences,
        baseline_p_l0=baseline.p_l0,
        baseline_p_t=baseline.p_t,
    )
    result["skill_id"] = skill_id
    result["data_digest_sha256"] = data_digest
    result["promoted"] = False
    if not promote or result.get("status") != "accepted":
        return result

    fitted = result["fitted"]
    now = datetime.now(UTC)
    provenance = {
        "status": "verified",
        "method": result["method"],
        "data_digest_sha256": data_digest,
        "sample_size": result["sample_size"],
        "user_count": result["user_count"],
        "sequence_count": result["sequence_count"],
        "train_user_count": result["train_user_count"],
        "validation_user_count": result["validation_user_count"],
        "baseline": result["baseline"],
        "fitted": fitted,
        "validation": result["validation"],
        "fixed_parameters": {
            "p_g": "content_prior_or_frozen_item_override",
            "p_s": "content_prior",
            "p_dk_known": "unchanged",
            "p_dk_unknown": "unchanged",
        },
        "preserved_parameters": {
            "p_g": baseline.p_g,
            "p_s": baseline.p_s,
            "p_dk_known": baseline.p_dk_known,
            "p_dk_unknown": baseline.p_dk_unknown,
        },
        "calibrated_at": now.isoformat(),
    }
    if row is None:
        row = SkillBKTParams(
            skill_id=skill_id,
            p_l0=baseline.p_l0,
            p_t=baseline.p_t,
            p_g=baseline.p_g,
            p_s=baseline.p_s,
            p_dk_known=baseline.p_dk_known,
            p_dk_unknown=baseline.p_dk_unknown,
        )
        db.add(row)
    row.p_l0 = fitted["p_l0"]
    row.p_t = fitted["p_t"]
    row.source = "calibrated"
    row.parameter_version = CALIBRATION_VERSION
    row.provenance = provenance
    row.calibration_sample_size = result["sample_size"]
    row.calibration_user_count = result["user_count"]
    row.calibrated_at = now
    await db.flush()
    result["promoted"] = True
    result["provenance"] = provenance
    return result
