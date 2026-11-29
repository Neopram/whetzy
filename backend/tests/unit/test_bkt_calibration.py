from __future__ import annotations

import math
import random

import pytest

from app.services.engine.bkt_calibration import (
    MIN_RESPONSES,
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
