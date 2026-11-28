from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import settings
from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget, RateLimitCounter
from app.services.shared_controls import SharedControlStore


@pytest.fixture
def store(db_engine) -> SharedControlStore:
    return SharedControlStore(async_sessionmaker(db_engine, expire_on_commit=False))


@pytest.mark.asyncio
async def test_admin_nonce_is_single_use_and_can_be_reclaimed_after_expiry(store: SharedControlStore) -> None:
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)

    assert await store.claim_admin_nonce("test", "nonce-0123456789abcdef", now=now)
    assert not await store.claim_admin_nonce("test", "nonce-0123456789abcdef", now=now)
    assert await store.claim_admin_nonce(
        "test",
        "nonce-0123456789abcdef",
        now=now + timedelta(seconds=601),
    )


@pytest.mark.asyncio
async def test_llm_daily_budget_is_atomic_and_never_exceeds_limit(store: SharedControlStore) -> None:
    today = date(2026, 11, 28)

    assert await store.take_daily_llm_budget("test", today, limit=2)
    assert await store.take_daily_llm_budget("test", today, limit=2)
    assert not await store.take_daily_llm_budget("test", today, limit=2)

    async with store._session_factory() as session:
        calls = await session.scalar(
            select(LLMDailyBudget.calls).where(
                LLMDailyBudget.environment == "test",
                LLMDailyBudget.utc_date == today,
            )
        )
    assert calls == 2


@pytest.mark.asyncio
async def test_daily_budget_isolated_by_environment_and_utc_date(store: SharedControlStore) -> None:
    today = date(2026, 11, 28)
    tomorrow = date(2026, 11, 29)

    assert await store.take_daily_llm_budget("staging", today, limit=1)
    assert await store.take_daily_llm_budget("production", today, limit=1)
    assert await store.take_daily_llm_budget("staging", tomorrow, limit=1)
    assert not await store.take_daily_llm_budget("staging", today, limit=1)


@pytest.mark.asyncio
async def test_shared_control_store_rejects_invalid_ttl_and_environment(store: SharedControlStore) -> None:
    with pytest.raises(ValueError, match="ttl_seconds"):
        await store.claim_admin_nonce("test", "nonce-0123456789abcdef", ttl_seconds=0)

    with pytest.raises(ValueError, match="environment"):
        await store.claim_admin_nonce("environment-name-too-long", "nonce-0123456789abcdef")

@pytest.mark.asyncio
async def test_rate_limit_bucket_is_shared_per_key_and_fixed_window(store: SharedControlStore) -> None:
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    key = "198.51.100.8:auth"

    assert await store.consume_rate_limit_bucket(key, limit=2, window_seconds=60, now=now)
    assert await store.consume_rate_limit_bucket(key, limit=2, window_seconds=60, now=now)
    assert not await store.consume_rate_limit_bucket(key, limit=2, window_seconds=60, now=now)
    assert await store.consume_rate_limit_bucket(
        key, limit=2, window_seconds=60, now=now + timedelta(seconds=60)
    )


@pytest.mark.asyncio
async def test_rate_limit_bucket_stores_only_a_keyed_digest_and_cleans_old_windows(
    store: SharedControlStore,
) -> None:
    from app.models.shared_controls import RateLimitCounter

    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    key = "203.0.113.14:tutor"
    assert await store.consume_rate_limit_bucket(
        key, limit=1, window_seconds=60, cleanup=True, now=now
    )

    async with store._session_factory() as session:
        row = await session.scalar(select(RateLimitCounter))
    assert row is not None
    assert row.bucket_hash != key
    assert len(row.bucket_hash) == 64

    later = now + timedelta(minutes=5)
    assert await store.consume_rate_limit_bucket(
        "another-key", limit=1, window_seconds=60, cleanup=True, now=later
    )
    async with store._session_factory() as session:
        remaining_hashes = (
            await session.scalars(select(RateLimitCounter.bucket_hash))
        ).all()
    # The cleanup threshold is two windows behind `later`; the original
    # bucket must be absent, leaving only the bucket created by this request.
    assert row.bucket_hash not in remaining_hashes
    assert len(remaining_hashes) == 1


@pytest.mark.asyncio
async def test_negative_llm_budget_is_rejected_not_treated_as_unlimited(store: SharedControlStore) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        await store.take_daily_llm_budget("production", date(2026, 11, 28), limit=-1)

    # Zero is the documented explicit opt-out; it must not create a counter.
    assert await store.take_daily_llm_budget("production", date(2026, 11, 28), limit=0)
    async with store._session_factory() as session:
        calls = await session.scalar(select(LLMDailyBudget.calls))
    assert calls is None


@pytest.mark.asyncio
async def test_nonce_store_rejects_empty_or_out_of_contract_nonce(store: SharedControlStore) -> None:
    with pytest.raises(ValueError, match="16–128"):
        await store.claim_admin_nonce("test", "short")


@pytest.mark.asyncio
async def test_rate_limit_hashes_are_isolated_by_environment(
    store: SharedControlStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    key = "198.51.100.55:auth"
    monkeypatch.setattr(settings, "ENVIRONMENT", "staging")
    assert await store.consume_rate_limit_bucket(key, limit=1, window_seconds=60, now=now)
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    assert await store.consume_rate_limit_bucket(key, limit=1, window_seconds=60, now=now)

    async with store._session_factory() as session:
        hashes = (
            await session.scalars(select(RateLimitCounter.bucket_hash))
        ).all()
    assert len(set(hashes)) == 2


@pytest.mark.asyncio
async def test_rate_limit_window_start_supports_dates_after_2038(store: SharedControlStore) -> None:
    # Unix epoch seconds exceed signed 32-bit range in 2038. Keep the
    # bucket key representable for long-lived installations.
    future = datetime(2040, 1, 1, 0, 0, tzinfo=UTC)
    window_start = int(future.timestamp()) // 60 * 60
    assert window_start > 2**31 - 1

    assert await store.consume_rate_limit_bucket(
        "203.0.113.20:future",
        limit=1,
        window_seconds=60,
        now=future,
    )

    async with store._session_factory() as session:
        stored = await session.scalar(
            select(RateLimitCounter.window_start).where(
                RateLimitCounter.window_start == window_start
            )
        )
    assert stored == window_start
