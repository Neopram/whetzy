"""Deterministic user-level holdout regressions for BKT calibration. NOT RUN."""
from __future__ import annotations

import copy

import pytest

from app.services.engine.bkt_calibration import (
    Observation,
    Sequence,
    _split_by_user,
    fit_parameters,
)


def _sequence(user_key: str, *, length: int = 4) -> Sequence:
    observations = tuple(
        Observation(
            correct=(index % 2 == 0),
            p_guess=0.25,
            p_slip=0.10,
        )
        for index in range(length)
    )
    return Sequence(user_key=user_key, observations=observations)


def test_user_holdout_partitions_are_disjoint_and_cover_every_user() -> None:
    sequences = [_sequence(f"learner-{index:03d}") for index in range(80)]
    sequences.extend([_sequence("learner-004"), _sequence("learner-017")])

    train, validation = _split_by_user(sequences)
    train_users = {item.user_key for item in train}
    validation_users = {item.user_key for item in validation}
    all_users = {item.user_key for item in sequences}

    assert train_users.isdisjoint(validation_users)
    assert train_users | validation_users == all_users
    assert len(train) + len(validation) == len(sequences)


def test_all_sequences_for_one_user_stay_in_the_same_holdout_bucket() -> None:
    sequences = [
        _sequence("learner-a"),
        _sequence("learner-b"),
        _sequence("learner-a"),
        _sequence("learner-c"),
        _sequence("learner-b"),
    ]

    train, validation = _split_by_user(sequences)
    locations: dict[str, set[str]] = {}
    for bucket_name, bucket in (("train", train), ("validation", validation)):
        for item in bucket:
            locations.setdefault(item.user_key, set()).add(bucket_name)

    assert all(len(bucket_names) == 1 for bucket_names in locations.values())
    assert set(locations) == {"learner-a", "learner-b", "learner-c"}


def test_user_holdout_is_deterministic_for_identical_keys() -> None:
    sequences = [_sequence(f"learner-{index:03d}") for index in range(60)]

    first_train, first_validation = _split_by_user(sequences)
    second_train, second_validation = _split_by_user(sequences)

    assert [item.user_key for item in first_train] == [item.user_key for item in second_train]
    first_validation_users = [item.user_key for item in first_validation]
    second_validation_users = [item.user_key for item in second_validation]
    assert first_validation_users == second_validation_users


def test_insufficient_sample_does_not_fit_or_promote_parameters() -> None:
    sequences = [_sequence(f"learner-{index:03d}", length=3) for index in range(12)]

    result = fit_parameters(
        sequences,
        baseline_p_l0=0.10,
        baseline_p_t=0.12,
    )

    assert result["status"] == "insufficient_data"
    assert result["sample_size"] == 36
    assert result["user_count"] == 12
    assert "fitted" not in result
    assert "validation" not in result


def test_invalid_sequences_are_excluded_from_calibration_sample() -> None:
    valid = _sequence("valid-learner", length=4)
    too_short = _sequence("short-learner", length=2)
    empty_key = Sequence(user_key="", observations=valid.observations)
    wrong_observation = Sequence(
        user_key="wrong-observation",
        observations=(
            Observation(True, 0.2, 0.1),
            "not-an-observation",
            Observation(False, 0.2, 0.1),
        ),  # type: ignore[arg-type]
    )

    result = fit_parameters(
        [valid, too_short, empty_key, wrong_observation],
        baseline_p_l0=0.10,
        baseline_p_t=0.12,
    )

    assert result["status"] == "insufficient_data"
    assert result["sample_size"] == 4
    assert result["user_count"] == 1
    assert result["sequence_count"] == 1


def test_boolean_probability_is_not_silently_coerced() -> None:
    sequence = Sequence(
        user_key="learner-bool",
        observations=(
            Observation(correct=True, p_guess=True, p_slip=0.1),  # type: ignore[arg-type]
            Observation(correct=False, p_guess=0.2, p_slip=0.1),
            Observation(correct=True, p_guess=0.2, p_slip=0.1),
        ),
    )
    with pytest.raises(TypeError, match="p_guess must be a numeric probability"):
        fit_parameters([sequence], baseline_p_l0=0.1, baseline_p_t=0.1)


def test_out_of_range_observation_probability_is_rejected() -> None:
    sequence = Sequence(
        user_key="learner-range",
        observations=(
            Observation(correct=True, p_guess=0.2, p_slip=0.1),
            Observation(correct=False, p_guess=0.2, p_slip=1.1),
            Observation(correct=True, p_guess=0.2, p_slip=0.1),
        ),
    )
    with pytest.raises(ValueError, match="p_slip must be in"):
        fit_parameters([sequence], baseline_p_l0=0.1, baseline_p_t=0.1)


def test_baseline_transition_probability_must_be_strictly_inside_unit_interval() -> None:
    with pytest.raises(ValueError, match="baseline_p_t must be strictly between"):
        fit_parameters([_sequence("learner-boundary")], baseline_p_l0=0.1, baseline_p_t=1.0)


def test_calibration_does_not_mutate_input_sequences() -> None:
    sequences = [_sequence(f"learner-{index:03d}") for index in range(20)]
    before = copy.deepcopy(sequences)

    fit_parameters(sequences, baseline_p_l0=0.1, baseline_p_t=0.1)

    assert sequences == before
