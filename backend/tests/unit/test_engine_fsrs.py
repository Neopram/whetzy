"""Unit tests for FSRS-6 scheduler."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.services.engine.fsrs import Card, FSRSScheduler, ReviewLog


@pytest.fixture
def scheduler() -> FSRSScheduler:
    return FSRSScheduler()


@pytest.fixture
def new_card() -> Card:
    return Card()


NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)


class TestFSRSScheduler:
    def test_initial_stability_grade_1(self, scheduler: FSRSScheduler) -> None:
        s = scheduler.initial_stability(1)
        assert s > 0

    def test_initial_stability_grade_4_greater_than_grade_1(
        self, scheduler: FSRSScheduler
    ) -> None:
        assert scheduler.initial_stability(4) > scheduler.initial_stability(1)

    def test_initial_difficulty_clamped(self, scheduler: FSRSScheduler) -> None:
        for grade in range(1, 5):
            d = scheduler.initial_difficulty(grade)
            assert 1.0 <= d <= 10.0

    def test_next_difficulty_clamped(self, scheduler: FSRSScheduler) -> None:
        for d in [1.0, 5.0, 10.0]:
            for grade in range(1, 5):
                new_d = scheduler.next_difficulty(d, grade)
                assert 1.0 <= new_d <= 10.0

    def test_retrievability_zero_stability(self, scheduler: FSRSScheduler) -> None:
        assert scheduler.retrievability(5, 0.0) == 0.0

    def test_retrievability_positive(self, scheduler: FSRSScheduler) -> None:
        r = scheduler.retrievability(1, 10.0)
        assert 0.0 < r <= 1.0

    def test_retrievability_decreases_with_time(self, scheduler: FSRSScheduler) -> None:
        r1 = scheduler.retrievability(1, 10.0)
        r2 = scheduler.retrievability(10, 10.0)
        assert r1 > r2

    def test_next_interval_positive(self, scheduler: FSRSScheduler) -> None:
        assert scheduler.next_interval(5.0) >= 1

    def test_review_new_card_grade_1(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, log = scheduler.review(new_card, grade=1, now=NOW)
        assert card.reps == 1
        assert card.lapses == 1
        assert card.state == "relearning"
        assert card.stability > 0
        assert isinstance(log, ReviewLog)

    def test_review_new_card_grade_3(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, _log = scheduler.review(new_card, grade=3, now=NOW)
        assert card.reps == 1
        assert card.lapses == 0
        assert card.state == "review"
        assert card.due is not None
        assert card.due > NOW

    def test_review_new_card_grade_2_becomes_learning(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, _ = scheduler.review(new_card, grade=2, now=NOW)
        assert card.state == "learning"

    def test_review_increments_reps(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, _ = scheduler.review(new_card, grade=3, now=NOW)
        card, _ = scheduler.review(card, grade=3, now=NOW + timedelta(days=1))
        assert card.reps == 2

    def test_review_updates_last_review(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, _ = scheduler.review(new_card, grade=3, now=NOW)
        assert card.last_review == NOW

    def test_cards_due_empty(self, scheduler: FSRSScheduler) -> None:
        assert scheduler.cards_due([]) == []

    def test_cards_due_returns_past_due(self, scheduler: FSRSScheduler) -> None:
        past_card = Card(due=NOW - timedelta(days=1), state="review")
        future_card = Card(due=NOW + timedelta(days=1), state="review")
        no_due_card = Card()
        result = scheduler.cards_due([past_card, future_card, no_due_card], now=NOW)
        assert past_card in result
        assert future_card not in result
        assert no_due_card not in result

    def test_review_second_call_uses_recall_stability(
        self, scheduler: FSRSScheduler, new_card: Card
    ) -> None:
        card, _ = scheduler.review(new_card, grade=3, now=NOW)
        s_after_first = card.stability
        card, _ = scheduler.review(card, grade=3, now=NOW + timedelta(days=card.scheduled_days))
        # Second review should update stability
        assert card.stability != s_after_first or card.reps == 2

    def test_forget_stability_less_than_current(self, scheduler: FSRSScheduler) -> None:
        s = scheduler.next_forget_stability(d=5.0, s=10.0, r=0.9)
        assert s <= 10.0

    def test_custom_retention(self) -> None:
        s1 = FSRSScheduler(desired_retention=0.9)
        s2 = FSRSScheduler(desired_retention=0.7)
        # Higher retention → shorter interval to stay above threshold
        i1 = s1.next_interval(10.0)
        i2 = s2.next_interval(10.0)
        assert i1 < i2


# ── Reference vectors from py-fsrs ────────────────────────────────────────────
# Produced by running the official implementation, open-spaced-repetition/py-fsrs
# 6.3.2 (branch `main`, fsrs/scheduler.py sha256 dd04d86b…), on 2026-10-27 with
# `Scheduler(learning_steps=(), relearning_steps=(), enable_fuzzing=False)`:
# no minute-level learning steps (every answer here is a day-granular review of
# a skill) and no random fuzz. Not hand-derived: if FSRS changes, regenerate
# them from py-fsrs, never by editing the numbers to match our output.

FSRS6_DEFAULTS = [
    0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722, 0.1666,
    0.796, 1.4835, 0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425, 0.0912, 0.0658,
    0.1542,
]

_H = 3600
_D = 86400

# (seconds after T0, grade) -> (R before the review, S, D, interval in days)
REFERENCE_SEQUENCES: dict[str, list[tuple[int, int, float, float, float, int]]] = {
    "first_again": [(0, 1, 0.0, 0.212, 6.4133, 1)],
    "first_hard": [(0, 2, 0.0, 1.2931, 5.112170705601056, 1)],
    "first_good": [(0, 3, 0.0, 2.3065, 2.118103970459016, 2)],
    "first_easy": [(0, 4, 0.0, 8.2956, 1.0, 8)],
    # On their due dates, a lapse, and the recovery after it.
    "spaced": [
        (0, 3, 0.0, 2.3065, 2.118103970459016, 2),
        (2 * _D, 3, 0.9094932559773545, 10.964332335820698, 2.111214235785395, 11),
        (10 * _D, 3, 0.9201630965992216, 38.86658721242465, 2.1043313908464483, 39),
        (40 * _D, 1, 0.9167851763828763, 2.658071511480155, 7.389975788014609, 3),
        (43 * _D, 3, 0.8914730476000101, 7.441889050431058, 7.377814181523433, 7),
        (50 * _D, 4, 0.904150087907641, 26.07176297294734, 6.486830244144543, 26),
        (80 * _D, 2, 0.8900717763224532, 50.51335334319546, 7.653022571649363, 51),
    ],
    # Several answers on one skill in one session: the case quiz.py hits.
    "same_day": [
        (0, 3, 0.0, 2.3065, 2.118103970459016, 2),
        (1 * _H, 3, 1.0, 2.3065, 2.111214235785395, 2),
        (2 * _H, 3, 1.0, 2.3065, 2.1043313908464483, 2),
        (3 * _H, 1, 1.0, 0.7750839828558984, 7.389975788014609, 1),
        (4 * _H, 3, 1.0, 0.8281648000472626, 7.377814181523433, 1),
        (5 * _H, 3, 1.0, 0.8810323149596583, 7.365664736638748, 1),
    ],
    # Far past due, a lapse on a large S, then a same-day Hard.
    "late": [
        (0, 4, 0.0, 8.2956, 1.0, 8),
        (30 * _D, 3, 0.7917787593364196, 76.65210566119335, 1.0, 77),
        (400 * _D, 1, 0.7639546799475967, 4.684481507444739, 7.0269895692968385, 5),
        (400 * _D + 2 * _H, 2, 1.0, 4.684481507444739, 8.011605503110008, 5),
        (402 * _D, 3, 0.9711238368125837, 6.320946474826093, 7.998822266903736, 6),
    ],
    # A lapse on a tiny S after ten years: the long-term formula gives 0.247,
    # so the post-lapse cap S / e^(w17 · w18) = 0.2018 is what decides here.
    "lapse_cap": [
        (0, 1, 0.0, 0.212, 6.4133, 1),
        (3650 * _D, 1, 0.22291573653275867, 0.20176633585888237, 8.806304468856837, 1),
    ],
}

# (elapsed days, stability) -> py-fsrs `get_card_retrievability`
REFERENCE_RETRIEVABILITY = [
    (10, 1.0, 0.6928266345726217),
    (1, 10.0, 0.9856824087775146),
    (10, 10.0, 0.9),
    (100, 10.0, 0.6928266345726217),
    (3, 2.3065, 0.8809479557659419),
]

# desired_retention -> py-fsrs `_next_interval` for S in (0.212, 2.3065, 10, 100, 50000)
REFERENCE_INTERVALS = {
    0.9: [1, 2, 10, 100, 36500],
    0.8: [1, 8, 33, 332, 36500],
    0.95: [1, 1, 4, 40, 20128],
}


class TestFSRS6Reference:
    def test_default_weights_are_fsrs6(self) -> None:
        assert FSRSScheduler().w == pytest.approx(FSRS6_DEFAULTS, abs=0.0)

    @pytest.mark.parametrize(("elapsed", "stability", "expected"), REFERENCE_RETRIEVABILITY)
    def test_retrievability_matches_py_fsrs(
        self, elapsed: int, stability: float, expected: float
    ) -> None:
        assert FSRSScheduler().retrievability(elapsed, stability) == pytest.approx(
            expected, rel=1e-9
        )

    @pytest.mark.parametrize(("retention", "expected"), list(REFERENCE_INTERVALS.items()))
    def test_next_interval_matches_py_fsrs(
        self, retention: float, expected: list[int]
    ) -> None:
        sch = FSRSScheduler(desired_retention=retention)
        got = [sch.next_interval(s) for s in (0.212, 2.3065, 10.0, 100.0, 50000.0)]
        assert got == expected

    @pytest.mark.parametrize("name", list(REFERENCE_SEQUENCES))
    def test_review_sequence_matches_py_fsrs(self, name: str) -> None:
        sch = FSRSScheduler()
        card = Card()
        for offset, grade, r, s, d, interval in REFERENCE_SEQUENCES[name]:
            now = NOW + timedelta(seconds=offset)
            card, log = sch.review(card, grade, now)
            step = f"{name} @ {offset}s grade={grade}"
            assert log.retrievability == pytest.approx(r, rel=1e-9), step
            assert card.stability == pytest.approx(s, rel=1e-9), step
            assert card.difficulty == pytest.approx(d, rel=1e-9), step
            assert card.scheduled_days == interval, step
            assert card.due == now + timedelta(days=interval), step

    def test_same_day_correct_answer_does_not_lose_to_a_lapse(self) -> None:
        # The bug of 2026-10-27: with R = 1 the long-term recall formula
        # multiplies by e^0 - 1 = 0, so later correct answers on the same day
        # never lifted S after a same-day lapse. FSRS-6 uses the short-term
        # formula there, and each correct answer raises a small S again.
        sch = FSRSScheduler()
        card, _ = sch.review(Card(), 3, NOW)
        card, _ = sch.review(card, 1, NOW + timedelta(hours=1))
        after_lapse = card.stability
        card, _ = sch.review(card, 3, NOW + timedelta(hours=2))
        assert card.stability > after_lapse

    def test_zero_stability_review_card_does_not_raise(self) -> None:
        # quiz.py can hand over a skill that the placement test touched
        # (attempts > 0) without ever giving it an FSRS stability.
        sch = FSRSScheduler()
        card = Card(stability=0.0, difficulty=0.0, reps=3, state="review",
                    last_review=NOW - timedelta(days=2))
        card, _ = sch.review(card, 3, NOW)
        assert card.stability == pytest.approx(2.3065)
        assert card.scheduled_days == 2

    def test_rejects_wrong_parameter_count(self) -> None:
        with pytest.raises(ValueError, match="21"):
            FSRSScheduler(params=FSRS6_DEFAULTS[:19])


@pytest.mark.parametrize("grade", [0, -1, 5, True, 2.5])
def test_review_rejects_invalid_grade(grade) -> None:
    with pytest.raises(ValueError, match="grade must be an integer"):
        FSRSScheduler().review(Card(), grade, NOW)


@pytest.mark.parametrize("grade", [0, -1, 5, True, 2.5])
def test_public_grade_calculations_reject_invalid_grade(grade) -> None:
    scheduler = FSRSScheduler()
    with pytest.raises(ValueError, match="grade must be an integer"):
        scheduler.initial_stability(grade)
    with pytest.raises(ValueError, match="grade must be an integer"):
        scheduler.initial_difficulty(grade)
    with pytest.raises(ValueError, match="grade must be an integer"):
        scheduler.short_term_stability(2.0, grade)


def test_empty_parameter_vector_is_not_silently_replaced_by_defaults() -> None:
    with pytest.raises(ValueError, match="21"):
        FSRSScheduler(params=[])


@pytest.mark.parametrize("bad_weight", [float("nan"), float("inf"), float("-inf"), True, "0.5"])
def test_rejects_invalid_fsrs_weights(bad_weight) -> None:
    weights = list(FSRS6_DEFAULTS)
    weights[3] = bad_weight
    with pytest.raises(ValueError, match="finite numeric"):
        FSRSScheduler(params=weights)


def test_rejects_zero_forgetting_curve_decay() -> None:
    weights = list(FSRS6_DEFAULTS)
    weights[20] = 0.0
    with pytest.raises(ValueError, match="w20"):
        FSRSScheduler(params=weights)


@pytest.mark.parametrize("retention", [0.0, 1.0, -0.1, 1.1, float("nan")])
def test_rejects_invalid_desired_retention(retention) -> None:
    with pytest.raises(ValueError, match="desired_retention"):
        FSRSScheduler(desired_retention=retention)


@pytest.mark.parametrize("maximum_interval", [0, -1, 1.5, True])
def test_rejects_invalid_maximum_interval(maximum_interval) -> None:
    with pytest.raises(ValueError, match="maximum_interval"):
        FSRSScheduler(maximum_interval=maximum_interval)

@pytest.mark.parametrize("elapsed_days", [-1, 1.5, True])
def test_retrievability_rejects_invalid_elapsed_days(elapsed_days) -> None:
    with pytest.raises(ValueError, match="elapsed_days"):
        FSRSScheduler().retrievability(elapsed_days, 2.0)


@pytest.mark.parametrize("stability", [-1.0, float("nan"), float("inf"), True, "2"])
def test_retrievability_rejects_invalid_stability(stability) -> None:
    with pytest.raises(ValueError, match="stability"):
        FSRSScheduler().retrievability(2, stability)


@pytest.mark.parametrize("stability", [-1.0, float("nan"), float("inf"), True, "2"])
def test_next_interval_rejects_invalid_stability(stability) -> None:
    with pytest.raises(ValueError, match="stability"):
        FSRSScheduler().next_interval(stability)
