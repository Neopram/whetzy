from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget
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
