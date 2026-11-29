from __future__ import annotations

import math
import random

import pytest

from app.models.bkt import SkillBKTParams
from app.models.session import Response, StudySession
import app.services.engine.bkt_calibration as bkt_calibration
from app.services.engine.bkt_params import _parameter_metadata
from app.services.engine.bkt import BKTModel, SkillParams, SkillState
from app.services.engine.bkt_calibration import (
    MIN_RESPONSES,
    collect_practice_sequences,
    Observation,
    Sequence,
    _predictive_log_likelihood,
    _split_by_user,
    fit_parameters,
)


def _synthetic_sequences() -> list[Sequence]:
    rng = random.Random(42)
    sequences: list[Sequence] = []
    for user_index in range(300):
        known = 0.35
        observations: list[Observation] = []
        for _ in range(12):
            p_guess, p_slip = 0.25, 0.10
            p_correct = known * (1.0 - p_slip) + (1.0 - known) * p_guess
            correct = rng.random() < p_correct
            observations.append(Observation(correct, p_guess, p_slip))
            if correct:
                posterior = known * (1.0 - p_slip) / p_correct
            else:
                posterior = known * p_slip / (1.0 - p_correct)
            known = posterior + (1.0 - posterior) * 0.08
        sequences.append(Sequence(f"user-{user_index}", tuple(observations)))
    return sequences


def test_bkt_predictive_likelihood_matches_forward_probability() -> None:
    observation = Observation(correct=True, p_guess=0.25, p_slip=0.10)
    sequence = Sequence("user-a", (observation,))
    expected = math.log(0.1 * 0.9 + 0.9 * 0.25)
    assert math.isclose(
        _predictive_log_likelihood([sequence], 0.1, 0.2),
        expected,
        rel_tol=1e-12,
        abs_tol=1e-12,
    )


def test_bkt_calibration_splits_by_user_not_by_response() -> None:
    sequences = _synthetic_sequences()
    train, validation = _split_by_user(sequences)
    train_users = {sequence.user_key for sequence in train}
    validation_users = {sequence.user_key for sequence in validation}
    assert train_users.isdisjoint(validation_users)
    assert train_users | validation_users == {sequence.user_key for sequence in sequences}


def test_bkt_calibration_recovers_synthetic_parameters_and_holdout_gain() -> None:
    result = fit_parameters(
        _synthetic_sequences(),
        baseline_p_l0=0.10,
        baseline_p_t=0.20,
    )
    assert result["status"] == "accepted"
    assert result["sample_size"] == 3600
    assert result["user_count"] == 300
    assert result["fitted"]["p_l0"] == pytest.approx(0.35, abs=0.08)
    assert result["fitted"]["p_t"] == pytest.approx(0.08, abs=0.08)
    assert result["validation"]["improvement_per_response"] >= 0.005


def test_bkt_calibration_refuses_insufficient_samples() -> None:
    result = fit_parameters(
        _synthetic_sequences()[:10],
        baseline_p_l0=0.10,
        baseline_p_t=0.20,
    )
    assert result["status"] == "insufficient_data"
    assert result["sample_size"] < MIN_RESPONSES


@pytest.mark.parametrize(
    ("assistance_audit_version", "expected_sequence_count"),
    [(1, 1), (None, 0)],
    ids=["versioned-assistance-audit", "legacy-session-excluded"],
)
@pytest.mark.asyncio
async def test_collection_uses_only_contiguous_frozen_practice_sequences(
    db_session, user, content_seed, assistance_audit_version, expected_sequence_count
) -> None:
    session = StudySession(
        user_id=user.id,
        mode="study",
        track_id=content_seed["track_id"],
        assistance_audit_version=assistance_audit_version,
    )
    db_session.add(session)
    await db_session.flush()

    params = SkillParams(p_l0=0.1, p_t=0.2, p_g=0.25, p_s=0.1)
    model = BKTModel(params)
    state = SkillState(skill_id=content_seed["skill_id"], p_known=params.p_l0)
    responses = []
    for correct in (True, False, True):
        attempts_before = state.attempts
        p_known_before = state.p_known
        model.update(state, correct, p_guess=0.25)
        responses.append(Response(
            session_id=session.id,
            question_id=content_seed["question_id"],
            correct=correct,
            grade=4 if correct else 1,
            response_time_ms=1000,
            engine_transition_snapshot={
                "snapshot_version": 1,
                "source": "practice",
                "declared_unknown": False,
                "calibration_eligible": True,
                "assistance_context": {
                    "hints_used": False, "tutor_used": False, "solution_seen": False,
                },
                "outcome": {"correct": correct, "response_time_ms": 1000},
                "question": {"id": content_seed["question_id"], "skill_id": content_seed["skill_id"]},
                "bkt": {
                    "version": "bkt-hmm-v1",
                    "params": {
                        "p_l0": params.p_l0, "p_t": params.p_t,
                        "p_g": params.p_g, "p_s": params.p_s,
                        "p_dk_known": params.p_dk_known,
                        "p_dk_unknown": params.p_dk_unknown,
                    },
                    "p_known_before": p_known_before,
                    "p_known_after_policy_bound": state.p_known,
                    "p_known_unbounded_after": state.p_known,
                    "parameter_metadata": {
                        "parameter_version": "bkt-content-prior-v1",
                        "source": "prior",
                        "status": "derived",
                        "provenance_sha256": "b" * 64,
                    },
                    "p_guess_override": 0.25,
                    "attempts_before": attempts_before,
                    "attempts_after": state.attempts,
                },
            },
        ))
    db_session.add_all(responses)
    await db_session.commit()

    sequences, digest = await collect_practice_sequences(
        db_session, content_seed["skill_id"], baseline_p_l0=0.1, baseline_p_t=0.2
    )
    assert len(sequences) == expected_sequence_count
    if expected_sequence_count:
        assert len(sequences[0].observations) == 3
    assert len(digest) == 64


@pytest.mark.asyncio
async def test_calibration_promotion_preserves_content_guess_and_slip_priors(
    db_session, content_seed, monkeypatch
) -> None:
    async def fake_collect(_db, _skill_id, *, baseline_p_l0, baseline_p_t):
        return _synthetic_sequences(), "a" * 64

    def fake_fit(_sequences, *, baseline_p_l0, baseline_p_t):
        return {
            "status": "accepted",
            "sample_size": 3600,
            "user_count": 300,
            "sequence_count": 300,
            "train_user_count": 240,
            "validation_user_count": 60,
            "baseline": {"p_l0": baseline_p_l0, "p_t": baseline_p_t},
            "fitted": {"p_l0": 0.31, "p_t": 0.09},
            "validation": {
                "response_count": 720,
                "baseline_log_likelihood": -500.0,
                "fitted_log_likelihood": -450.0,
                "improvement_per_response": 50.0 / 720,
            },
            "method": "bkt-user-holdout-grid-v1",
        }

    monkeypatch.setattr(bkt_calibration, "collect_practice_sequences", fake_collect)
    monkeypatch.setattr(bkt_calibration, "fit_parameters", fake_fit)

    result = await bkt_calibration.calibrate_skill(
        db_session, content_seed["skill_id"], promote=True
    )
    await db_session.commit()
    row = await db_session.get(SkillBKTParams, content_seed["skill_id"])

    assert result["promoted"] is True
    assert row is not None
    assert row.source == "calibrated"
    assert row.parameter_version == "bkt-calibrated-v1"
    assert row.p_l0 == pytest.approx(0.31)
    assert row.p_t == pytest.approx(0.09)
    assert row.p_g == pytest.approx(1 / 3)
    assert row.provenance["status"] == "verified"
    assert _parameter_metadata(row)["status"] == "verified"
    assert row.calibration_sample_size == 3600
    assert row.calibration_user_count == 300


@pytest.mark.asyncio
async def test_collection_fails_closed_when_assistance_context_is_not_recorded(
    db_session, user, content_seed
) -> None:
    session = StudySession(
        user_id=user.id,
        mode="study",
        track_id=content_seed["track_id"],
    )
    db_session.add(session)
    await db_session.flush()
    for _ in range(3):
        db_session.add(Response(
            session_id=session.id,
            question_id=content_seed["question_id"],
            correct=True,
            grade=4,
            response_time_ms=1000,
            engine_transition_snapshot={
                "snapshot_version": 1,
                "source": "practice",
                "declared_unknown": False,
                "question": {
                    "id": content_seed["question_id"],
                    "skill_id": content_seed["skill_id"],
                },
            },
        ))
    await db_session.commit()

    sequences, _digest = await collect_practice_sequences(
        db_session, content_seed["skill_id"], baseline_p_l0=0.1, baseline_p_t=0.2
    )
    assert sequences == []


def _valid_calibrated_parameter_row() -> SkillBKTParams:
    from datetime import UTC, datetime

    defaults = SkillParams()
    calibrated_at = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    return SkillBKTParams(
        skill_id="sk_bkt_metadata",
        p_l0=0.31,
        p_t=0.09,
        p_g=defaults.p_g,
        p_s=defaults.p_s,
        p_dk_known=defaults.p_dk_known,
        p_dk_unknown=defaults.p_dk_unknown,
        source="calibrated",
        parameter_version="bkt-calibrated-v1",
        provenance={
            "status": "verified",
            "method": "bkt-user-holdout-grid-v1",
            "sample_size": 3600,
            "user_count": 300,
            "sequence_count": 300,
            "train_user_count": 240,
            "validation_user_count": 60,
            "fitted": {"p_l0": 0.31, "p_t": 0.09},
            "preserved_parameters": {
                "p_g": defaults.p_g,
                "p_s": defaults.p_s,
                "p_dk_known": defaults.p_dk_known,
                "p_dk_unknown": defaults.p_dk_unknown,
            },
            "validation": {
                "response_count": 720,
                "baseline_log_likelihood": -500.0,
                "fitted_log_likelihood": -450.0,
                "improvement_per_response": 50.0 / 720,
            },
            "data_digest_sha256": "a" * 64,
            "calibrated_at": calibrated_at.isoformat(),
        },
        calibration_sample_size=3600,
        calibration_user_count=300,
        calibrated_at=calibrated_at,
    )


@pytest.mark.parametrize(
    "invalid_improvement",
    [True, float("inf"), float("nan"), -0.01],
    ids=["boolean", "positive_infinity", "nan", "negative_gain"],
)
def test_calibrated_registry_rejects_non_finite_or_invalid_holdout_gain(
    invalid_improvement,
) -> None:
    row = _valid_calibrated_parameter_row()
    row.provenance = {
        **row.provenance,
        "validation": {
            **row.provenance["validation"],
            "improvement_per_response": invalid_improvement,
        },
    }

    assert _parameter_metadata(row)["status"] == "unverified"


def test_calibrated_registry_rejects_inconsistent_sample_and_holdout_counts() -> None:
    row = _valid_calibrated_parameter_row()
    row.calibration_sample_size = 800
    row.provenance = {
        **row.provenance,
        "sample_size": 800,
        "validation": {
            **row.provenance["validation"],
            "response_count": 14,
        },
    }

    assert _parameter_metadata(row)["status"] == "unverified"


def test_calibrated_registry_accepts_well_formed_verified_provenance() -> None:
    row = _valid_calibrated_parameter_row()
    assert _parameter_metadata(row)["status"] == "verified"


@pytest.mark.asyncio
async def test_collection_rejects_a_frozen_transition_with_a_tampered_bkt_posterior(
    db_session, user, content_seed
) -> None:
    session = StudySession(
        user_id=user.id,
        mode="study",
        track_id=content_seed["track_id"],
        assistance_audit_version=1,
    )
    db_session.add(session)
    await db_session.flush()

    params = SkillParams(p_l0=0.1, p_t=0.2, p_g=0.25, p_s=0.1)
    model = BKTModel(params)
    state = SkillState(skill_id=content_seed["skill_id"], p_known=params.p_l0)
    responses = []
    for index, correct in enumerate((True, False, True)):
        attempts_before = state.attempts
        p_known_before = state.p_known
        model.update(state, correct, p_guess=0.25)
        snapshot = {
            "snapshot_version": 1,
            "source": "practice",
            "declared_unknown": False,
            "calibration_eligible": True,
            "assistance_context": {
                "hints_used": False,
                "tutor_used": False,
                "solution_seen": False,
            },
            "outcome": {"correct": correct, "response_time_ms": 1000},
            "question": {
                "id": content_seed["question_id"],
                "skill_id": content_seed["skill_id"],
            },
            "bkt": {
                "version": "bkt-hmm-v1",
                "params": {
                    "p_l0": params.p_l0,
                    "p_t": params.p_t,
                    "p_g": params.p_g,
                    "p_s": params.p_s,
                    "p_dk_known": params.p_dk_known,
                    "p_dk_unknown": params.p_dk_unknown,
                },
                "p_known_before": p_known_before,
                "p_known_after_policy_bound": state.p_known,
                "p_known_unbounded_after": state.p_known,
                "parameter_metadata": {
                    "parameter_version": "bkt-content-prior-v1",
                    "source": "prior",
                    "status": "derived",
                    "provenance_sha256": "c" * 64,
                },
                "p_guess_override": 0.25,
                "attempts_before": attempts_before,
                "attempts_after": state.attempts,
            },
        }
        if index == 1:
            snapshot["bkt"]["p_known_unbounded_after"] = 0.123
            snapshot["bkt"]["p_known_after_policy_bound"] = 0.123
        responses.append(
            Response(
                session_id=session.id,
                question_id=content_seed["question_id"],
                correct=correct,
                grade=4 if correct else 1,
                response_time_ms=1000,
                engine_transition_snapshot=snapshot,
            )
        )
    db_session.add_all(responses)
    await db_session.commit()

    sequences, _digest = await collect_practice_sequences(
        db_session,
        content_seed["skill_id"],
        baseline_p_l0=0.1,
        baseline_p_t=0.2,
    )

    # The invalid middle transition breaks the contiguous chain; the later
    # row cannot bridge across the rejected evidence.
    assert sequences == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sample_size", True),
        ("user_count", True),
        ("train_user_count", True),
        ("validation_user_count", True),
        ("sequence_count", True),
    ],
)
def test_calibrated_registry_rejects_boolean_population_counts(field, value) -> None:
    row = _valid_calibrated_parameter_row()
    row.provenance = {**row.provenance, field: value}

    assert _parameter_metadata(row)["status"] == "unverified"


def test_calibrated_registry_rejects_gain_that_does_not_match_log_likelihoods() -> None:
    row = _valid_calibrated_parameter_row()
    row.provenance = {
        **row.provenance,
        "validation": {
            **row.provenance["validation"],
            "improvement_per_response": 0.25,
        },
    }

    assert _parameter_metadata(row)["status"] == "unverified"


def test_calibrated_registry_rejects_multiple_or_missing_user_sequences() -> None:
    row = _valid_calibrated_parameter_row()
    row.provenance = {**row.provenance, "sequence_count": 301}

    assert _parameter_metadata(row)["status"] == "unverified"


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("p_l0", 0.02),
        ("p_l0", 0.60),
        ("p_t", 0.01),
        ("p_t", 0.50),
        ("p_l0", float("nan")),
        ("p_t", float("inf")),
    ],
    ids=[
        "p_l0-at-lower-bound",
        "p_l0-at-upper-bound",
        "p_t-at-lower-bound",
        "p_t-at-upper-bound",
        "p_l0-nan",
        "p_t-infinity",
    ],
)
def test_calibrated_registry_rejects_parameters_outside_fit_acceptance_range(
    parameter, value
) -> None:
    row = _valid_calibrated_parameter_row()
    row.provenance = {
        **row.provenance,
        "fitted": {
            **row.provenance["fitted"],
            parameter: value,
        },
    }
    setattr(row, parameter, value)

    assert _parameter_metadata(row)["status"] == "unverified"
