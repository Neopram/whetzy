"""Elo Rating System adapted for educational item-difficulty calibration.

Two-sided Elo: users have ability ratings, questions have difficulty ratings.
Dynamic K-factor decays from K_init to K_stable over the first N interactions,
solving the cold-start problem for both new users and new items.

BUILD-08 (gap G5) — two repairs:

1. **The item moves with its own K.** `EloEntity` carries `k_init`,
   `k_stable`, `k_decay_n` and `interactions`, and the item entity is built
   from `Question.elo_updates`, but the update used the *learner's* K for the
   item. The item's own K was therefore dead code: a well-observed question
   kept swinging as much as a brand-new one, and a question whose rating was
   set by a very active learner moved further than one set by a casual one.
   `tests/unit/test_elo_learning_is_immutable.py::test_item_k_decays_with_real_interactions`
   documents the intended behaviour ("el ítem usa sus interacciones reales
   para la K"). This is the two-sided Elo standard: each side updates with
   its own learning rate.

2. **Ratings are clamped.** A rating could drift without bound. With the
   dynamic K (64 decaying to 12) a learner who keeps failing against items
   they are expected to answer correctly loses up to 64 points per answer
   early on and 12 later, so a long enough losing streak walks the stored
   rating below zero; the symmetric case walks a question's difficulty
   upward without limit. The clamp keeps both inside a band that is wide
   enough never to bind in normal play (the scale is centred at 1500 with
   `scale = 400`, and the seeded tiers live between 1200 and 1900) and tight
   enough that `expected_score` stays well conditioned: `10 ** ((item -
   user) / 400)` overflows for absurdly large gaps.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

#: Bounds for both sides of the rating. The scale is centred at 1500 with
#: `scale = 400`, so 100 is 3.5 scale units below the mean and 3000 is 3.75
#: above it: far outside anything real play reaches, and far enough from the
#: centre that the clamp never binds in practice.
MIN_RATING = 100.0
MAX_RATING = 3000.0


@dataclass
class EloEntity:
    rating: float = 1500.0
    interactions: int = 0
    k_init: float = 64.0
    k_stable: float = 12.0
    k_decay_n: int = 20

    @property
    def k(self) -> float:
        if self.interactions >= self.k_decay_n:
            return self.k_stable
        t = self.interactions / self.k_decay_n
        return self.k_init + (self.k_stable - self.k_init) * t


class EloRating:
    def __init__(
        self,
        default_user_rating: float = 1500.0,
        default_item_rating: float = 1500.0,
        scale: float = 400.0,
    ):
        self.default_user_rating = default_user_rating
        self.default_item_rating = default_item_rating
        self.scale = scale

    def expected_score(self, user_rating: float, item_rating: float) -> float:
        return 1.0 / (1.0 + math.pow(10, (item_rating - user_rating) / self.scale))

    @staticmethod
    def _clamp(rating: float) -> float:
        return max(MIN_RATING, min(MAX_RATING, rating))

    def update(
        self,
        user: EloEntity,
        item: EloEntity,
        correct: bool,
    ) -> tuple[EloEntity, EloEntity, float]:
        expected = self.expected_score(user.rating, item.rating)
        outcome = 1.0 if correct else 0.0
        delta = outcome - expected

        # Each side moves with its own learning rate: the learner with theirs,
        # the question with the number of answers it has actually collected.
        user.rating += user.k * delta
        item.rating -= item.k * delta

        user.rating = self._clamp(user.rating)
        item.rating = self._clamp(item.rating)

        user.interactions += 1
        item.interactions += 1

        return user, item, expected

    def estimate_difficulty_tier(self, item_rating: float) -> str:
        if item_rating < 1200:
            return "easy"
        elif item_rating < 1500:
            return "medium"
        elif item_rating < 1800:
            return "hard"
        return "expert"

    def select_matched_items(
        self,
        user: EloEntity,
        items: list[tuple[str, EloEntity]],
        target_p: float = 0.75,
        n: int = 5,
    ) -> list[tuple[str, EloEntity, float]]:
        """Select items closest to a target success probability for the user."""
        scored = []
        for item_id, item in items:
            p = self.expected_score(user.rating, item.rating)
            distance = abs(p - target_p)
            scored.append((item_id, item, p, distance))
        scored.sort(key=lambda x: x[3])
        return [(s[0], s[1], s[2]) for s in scored[:n]]
