"""Elo clamps and the item's own K (BUILD-08, gap G5).

Two repairs, both in `app/services/engine/elo.py`:

- the item moves with its own K, not with the learner's. The item entity was
  built from `Question.elo_updates`, but the update used `user.k`, so the
  item's own learning rate was dead code and a question answered by a very
  active learner kept moving as much as a brand-new one.
- ratings are clamped. A long losing streak walks a learner's stored rating
  below zero and a question's difficulty upward without limit; `expected_score`
  then computes `10 ** ((item - user) / 400)` over an absurd gap.
"""

from __future__ import annotations

import pytest

from app.services.engine.elo import MAX_RATING, MIN_RATING, EloEntity, EloRating


@pytest.fixture
def elo() -> EloRating:
    return EloRating()


class TestItemUsesItsOwnK:
    def test_a_fresh_item_moves_more_than_a_well_seen_one(
        self, elo: EloRating
    ) -> None:
        user = EloEntity(rating=1500.0, interactions=0)
        fresh = EloEntity(rating=1500.0, interactions=0)
        seen = EloEntity(rating=1500.0, interactions=25)

        _, fresh_after, _ = elo.update(user, fresh, correct=True)
        # Same learner, same starting ratings: only the item's own history
        # differs, so the item's own K decides how far it moves.
        _, seen_after, _ = elo.update(user, seen, correct=True)

        assert abs(fresh_after.rating - 1500.0) > abs(seen_after.rating - 1500.0)

    def test_the_learner_k_still_decays_with_the_learner(self, elo: EloRating) -> None:
        fresh_user = EloEntity(rating=1500.0, interactions=0)
        seen_user = EloEntity(rating=1500.0, interactions=25)
        item_a = EloEntity(rating=1500.0, interactions=0)
        item_b = EloEntity(rating=1500.0, interactions=0)

        _, _, _ = elo.update(fresh_user, item_a, correct=True)
        _, _, _ = elo.update(seen_user, item_b, correct=True)

        assert abs(fresh_user.rating - 1500.0) > abs(seen_user.rating - 1500.0)


class TestClamps:
    def test_a_losing_streak_cannot_drive_the_rating_below_the_floor(
        self, elo: EloRating
    ) -> None:
        user = EloEntity(rating=1500.0, interactions=0)
        item = EloEntity(rating=1500.0, interactions=0)
        for _ in range(500):
            elo.update(user, item, correct=False)
        assert user.rating >= MIN_RATING

    def test_a_winning_streak_cannot_drive_the_rating_above_the_ceiling(
        self, elo: EloRating
    ) -> None:
        user = EloEntity(rating=1500.0, interactions=0)
        item = EloEntity(rating=1500.0, interactions=0)
        for _ in range(500):
            elo.update(user, item, correct=True)
        assert user.rating <= MAX_RATING

    def test_the_item_is_clamped_too(self, elo: EloRating) -> None:
        user = EloEntity(rating=1500.0, interactions=0)
        item = EloEntity(rating=1500.0, interactions=0)
        for _ in range(500):
            elo.update(user, item, correct=False)
        assert item.rating <= MAX_RATING
        assert item.rating >= MIN_RATING

    def test_the_clamp_never_binds_in_normal_play(self, elo: EloRating) -> None:
        # The scale is centred at 1500 and the seeded tiers live between
        # 1200 and 1900; a couple of answers must not touch the bounds.
        user = EloEntity(rating=1500.0, interactions=0)
        item = EloEntity(rating=1650.0, interactions=0)
        for _ in range(10):
            elo.update(user, item, correct=True)
        assert MIN_RATING < user.rating < MAX_RATING
        assert MIN_RATING < item.rating < MAX_RATING

    def test_expected_score_stays_conditioned_at_the_bounds(self, elo: EloRating) -> None:
        # Without the clamp an absurd gap overflows `10 ** (...)`.
        assert 0.0 <= elo.expected_score(MIN_RATING, MAX_RATING) <= 1.0
        assert 0.0 <= elo.expected_score(MAX_RATING, MIN_RATING) <= 1.0
