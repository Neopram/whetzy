"""FSRS-6 (Free Spaced Repetition Scheduler) — 21-parameter DSR model.

Port of the scheduling maths of the official implementation,
open-spaced-repetition/py-fsrs 6.3.2 (`fsrs/scheduler.py`, branch `main`,
read on 2026-10-27), without its minute-level learning steps or interval
fuzz: here every answer is a day-granular review of a whole skill.

- Default weights are py-fsrs's `DEFAULT_PARAMETERS`; w20 is the decay of
  the forgetting curve, R(t) = (1 + FACTOR · t / S) ^ -w20, where FACTOR is
  chosen so that R(S) = 0.9.
- A review less than one day after the previous one (`timedelta.days < 1`,
  py-fsrs's rule) uses the short-term stability formula (w17-w19). The
  long-term formulas would see R = 1 there, and the recall update multiplies
  by e^(w10 · (1 - R)) - 1 = 0: a lapse dropped S but no correct answer on
  the same day could lift it back up.
- After a lapse S is capped by S / e^(w17 · w18).

Tests replay py-fsrs reference vectors (`tests/unit/test_engine_fsrs.py`).

Grades: 1=Again, 2=Hard, 3=Good, 4=Easy
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

DEFAULTS: list[float] = [
    0.212, 1.2931, 2.3065, 8.2956,           # w0-w3: initial stability per grade
    6.4133, 0.8334, 3.0194, 0.001,           # w4-w7: difficulty params
    1.8722, 0.1666, 0.796,                   # w8-w10: recall stability update
    1.4835, 0.0614, 0.2629, 1.6483,          # w11-w14: lapse stability update
    0.6014, 1.8729,                          # w15-w16: hard penalty, easy bonus
    0.5425, 0.0912, 0.0658,                  # w17-w19: short-term stability
    0.1542,                                  # w20: forgetting-curve decay
]

STABILITY_MIN = 0.001
MAXIMUM_INTERVAL = 36500


@dataclass
class Card:
    stability: float = 0.0
    difficulty: float = 0.0
    elapsed_days: int = 0
    scheduled_days: int = 0
    reps: int = 0
    lapses: int = 0
    state: str = "new"  # new | learning | review | relearning
    due: datetime | None = None
    last_review: datetime | None = None


@dataclass
class ReviewLog:
    card_id: str
    grade: int
    elapsed_days: int
    scheduled_days: int
    review_time: datetime
    stability: float
    difficulty: float
    retrievability: float


class FSRSScheduler:
    def __init__(
        self,
        params: list[float] | None = None,
        desired_retention: float = 0.9,
        maximum_interval: int = MAXIMUM_INTERVAL,
    ):
        self.w = list(DEFAULTS if params is None else params)
        if len(self.w) != 21:
            raise ValueError(f"FSRS-6 expects 21 parameters, got {len(self.w)}")
        if not all(
            isinstance(weight, (int, float))
            and not isinstance(weight, bool)
            and math.isfinite(weight)
            for weight in self.w
        ):
            raise ValueError("FSRS-6 parameters must be finite numeric values")
        if self.w[20] <= 0:
            raise ValueError("FSRS-6 forgetting-curve decay w20 must be greater than zero")
        if not math.isfinite(desired_retention) or not 0.0 < desired_retention < 1.0:
            raise ValueError("desired_retention must be strictly between 0 and 1")
        if (
            isinstance(maximum_interval, bool)
            or not isinstance(maximum_interval, int)
            or maximum_interval < 1
        ):
            raise ValueError("maximum_interval must be a positive integer")
        self.desired_retention = desired_retention
        self.maximum_interval = maximum_interval
        self._decay = -self.w[20]
        self._factor = 0.9 ** (1.0 / self._decay) - 1.0

    @staticmethod
    def _validate_grade(grade: int) -> None:
        if (
            isinstance(grade, bool)
            or not isinstance(grade, int)
            or grade not in (1, 2, 3, 4)
        ):
            raise ValueError("FSRS grade must be an integer from 1 (Again) to 4 (Easy)")

    def _clamp(self, v: float, lo: float, hi: float) -> float:
        return max(lo, min(hi, v))

    def retrievability(self, elapsed_days: int, stability: float) -> float:
        if (
            isinstance(elapsed_days, bool)
            or not isinstance(elapsed_days, int)
            or elapsed_days < 0
        ):
            raise ValueError("elapsed_days must be a non-negative integer")
        if (
            isinstance(stability, bool)
            or not isinstance(stability, (int, float))
            or not math.isfinite(stability)
            or stability < 0
        ):
            raise ValueError("stability must be a finite non-negative number")
        if stability == 0:
            return 0.0
        return (1.0 + self._factor * elapsed_days / stability) ** self._decay  # type: ignore[no-any-return]

    def initial_stability(self, grade: int) -> float:
        self._validate_grade(grade)
        return max(STABILITY_MIN, self.w[grade - 1])

    def _raw_initial_difficulty(self, grade: int) -> float:
        self._validate_grade(grade)
        return self.w[4] - math.exp(self.w[5] * (grade - 1)) + 1

    def initial_difficulty(self, grade: int) -> float:
        return self._clamp(self._raw_initial_difficulty(grade), 1.0, 10.0)

    def next_difficulty(self, d: float, grade: int) -> float:
        self._validate_grade(grade)
        delta = -self.w[6] * (grade - 3)
        d_prime = d + delta * (10.0 - d) / 9.0
        # Mean reversion targets the *unclamped* D0(Easy), as py-fsrs does;
        # with the FSRS-6 weights it is negative, and clamping it to 1 first
        # pulls every card's difficulty towards a different point.
        d_out = self.w[7] * self._raw_initial_difficulty(4) + (1 - self.w[7]) * d_prime
        return self._clamp(d_out, 1.0, 10.0)

    def next_recall_stability(
        self, d: float, s: float, r: float, grade: int,
    ) -> float:
        self._validate_grade(grade)
        hard_penalty = self.w[15] if grade == 2 else 1.0
        easy_bonus = self.w[16] if grade == 4 else 1.0
        return s * (  # type: ignore[no-any-return]
            1.0
            + math.exp(self.w[8])
            * (11.0 - d)
            * pow(s, -self.w[9])
            * (math.exp(self.w[10] * (1.0 - r)) - 1.0)
            * hard_penalty
            * easy_bonus
        )

    def next_forget_stability(
        self, d: float, s: float, r: float,
    ) -> float:
        long_term = (
            self.w[11]
            * pow(d, -self.w[12])
            * (pow(s + 1.0, self.w[13]) - 1.0)
            * math.exp(self.w[14] * (1.0 - r))
        )
        return min(long_term, s / math.exp(self.w[17] * self.w[18]))  # type: ignore[no-any-return]

    def short_term_stability(self, s: float, grade: int) -> float:
        """Stability after a review less than a day after the previous one."""
        self._validate_grade(grade)
        increase: float = math.exp(self.w[17] * (grade - 3 + self.w[18])) * pow(s, -self.w[19])
        if grade >= 2:
            # A pass on the same day never lowers S.
            increase = max(increase, 1.0)
        return s * increase

    def next_interval(self, stability: float) -> int:
        if (
            isinstance(stability, bool)
            or not isinstance(stability, (int, float))
            or not math.isfinite(stability)
            or stability < 0
        ):
            raise ValueError("stability must be a finite non-negative number")
        interval: float = (stability / self._factor) * (
            self.desired_retention ** (1.0 / self._decay) - 1.0
        )
        return min(max(1, round(interval)), self.maximum_interval)

    def review(
        self, card: Card, grade: int, now: datetime | None = None,
    ) -> tuple[Card, ReviewLog]:
        self._validate_grade(grade)
        now = now or datetime.utcnow()
        elapsed = 0
        if card.last_review:
            elapsed = max(0, (now - card.last_review).days)

        # No stability means nothing to update (the placement test adds
        # `attempts` without touching FSRS): treat it as a first review.
        first = card.state == "new" or card.reps == 0 or card.stability <= 0
        # py-fsrs reads R as 0 when there is no previous review to measure from.
        r = 0.0 if first or card.last_review is None else self.retrievability(
            elapsed, card.stability,
        )

        if first:
            new_s = self.initial_stability(grade)
            new_d = self.initial_difficulty(grade)
        else:
            new_d = self.next_difficulty(card.difficulty, grade)
            if card.last_review is not None and elapsed < 1:
                new_s = self.short_term_stability(card.stability, grade)
            elif grade == 1:
                new_s = self.next_forget_stability(card.difficulty, card.stability, r)
            else:
                new_s = self.next_recall_stability(card.difficulty, card.stability, r, grade)
            new_s = max(STABILITY_MIN, new_s)

        interval = self.next_interval(new_s)

        log = ReviewLog(
            card_id="",
            grade=grade,
            elapsed_days=elapsed,
            scheduled_days=card.scheduled_days,
            review_time=now,
            stability=new_s,
            difficulty=new_d,
            retrievability=r,
        )

        card.stability = new_s
        card.difficulty = new_d
        card.elapsed_days = elapsed
        card.scheduled_days = interval
        card.reps += 1
        card.last_review = now
        card.due = now + timedelta(days=interval)

        if grade == 1:
            card.lapses += 1
            card.state = "relearning"
        elif card.state in ("new", "learning"):
            card.state = "learning" if grade == 2 else "review"
        else:
            card.state = "review"

        return card, log

    def cards_due(
        self, cards: list[Card], now: datetime | None = None,
    ) -> list[Card]:
        now = now or datetime.utcnow()
        return [c for c in cards if c.due and c.due <= now]
