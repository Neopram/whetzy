"""Deterministic property-style tests for offline learning evaluation.

Authored during deferred validation; this module has NOT been executed.
"""
from __future__ import annotations

import random

import pytest

from app.ml.offline_eval import auc, ece, evaluate, reliability_table


def _synthetic_pairs(seed: int, count: int = 256) -> list[tuple[float, bool]]:
    """Build deterministic, balanced-enough synthetic labels without user data."""
    rng = random.Random(seed)
    pairs = [(rng.random(), rng.random() < 0.5) for _ in range(count)]
    # Include both probability extremes and guarantee both observed classes.
    pairs.extend([(0.0, False), (1.0, True), (0.5, False), (0.5, True)])
    return pairs


@pytest.mark.parametrize("seed", range(12))
def test_auc_is_invariant_to_input_permutation(seed: int) -> None:
    pairs = _synthetic_pairs(seed)
    shuffled = pairs.copy()
    random.Random(seed + 10_000).shuffle(shuffled)

    assert auc(shuffled) == auc(pairs)


@pytest.mark.parametrize("seed", range(12))
def test_auc_complement_is_symmetric_when_observed_classes_are_inverted(seed: int) -> None:
    pairs = _synthetic_pairs(seed)
    original = auc(pairs)
    inverted = auc([(probability, not observed) for probability, observed in pairs])

    assert original is not None
    assert inverted == pytest.approx(1.0 - original, abs=0.0001)


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("bins", [1, 2, 7, 10,  twenty := 20])
def test_reliability_table_partitions_all_rows_and_stays_in_probability_bounds(
    seed: int,
    bins: int,
) -> None:
    pairs = _synthetic_pairs(seed)
    rows = reliability_table(pairs, bins=bins)

    assert sum(row["n"] for row in rows) == len(pairs)
    assert all(0.0 <= row["lo"] <= row["hi"] <= 1.0 for row in rows)
    assert all(0.0 <= row["predicted"] <= 1.0 for row in rows)
    assert all(0.0 <= row["observed"] <= 1.0 for row in rows)


@pytest.mark.parametrize("seed", range(10))
def test_ece_and_brier_remain_bounded_for_deterministic_generated_samples(seed: int) -> None:
    pairs = _synthetic_pairs(seed)
    evaluation = evaluate(pairs, users=8)
    calibration_error = ece(pairs)

    assert calibration_error is not None
    assert 0.0 <= calibration_error <= 1.0
    assert evaluation.brier is not None
    assert 0.0 <= evaluation.brier <= 1.0
    assert evaluation.n == len(pairs)
    assert evaluation.users == 8


def test_probability_extremes_have_exact_perfect_predictions() -> None:
    pairs = [(0.0, False), (1.0, True)]

    assert auc(pairs) == 1.0
    assert ece(pairs) == 0.0
    evaluation = evaluate(pairs, users=2)
    assert evaluation.brier == 0.0


def test_empty_evaluation_is_explicitly_unknown_not_zero_quality() -> None:
    assert reliability_table([]) == []
    assert ece([]) is None
    result = evaluate([], users=0)

    assert result.n == 0
    assert result.auc is None
    assert result.ece is None
    assert result.brier is None
    assert result.enough is False


def test_evaluation_does_not_mutate_the_supplied_pair_sequence() -> None:
    pairs = _synthetic_pairs(91)
    before = pairs.copy()

    evaluate(pairs, users=4)
    reliability_table(pairs)
    auc(pairs)
    ece(pairs)

    assert pairs == before
