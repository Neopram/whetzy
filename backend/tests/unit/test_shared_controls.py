"""Atomic PostgreSQL-backed nonce and daily tutor-budget contracts."""

from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.config import settings
from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget, SharedRateLimitBucket
from app.services.shared_controls import SharedControlStore


@pytest.fixture
def store(db_engine) -> SharedControlStore:
    return SharedControlStore(
        async_sessionmaker(db_engine, expire_on_commit=False)
    )


@pytest.mark.asyncio
async def test_admin_nonce_is_single_use_and_reclaimable_only_after_expiry(
    store: SharedControlStore,
) -> None:
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    nonce = "nonce-0123456789abcdef"

    assert await store.claim_admin_nonce("test", nonce, now=now)
    assert not await store.claim_admin_nonce("test", nonce, now=now)
    # Nonce claims are intentionally scoped to the deployment environment.
    assert await store.claim_admin_nonce(
        "production", nonce, now=now
    )
    assert await store.claim_admin_nonce(
        "test", nonce, now=now + timedelta(seconds=601)
    )


@pytest.mark.asyncio
async def test_admin_nonce_persists_only_sha256_digest(
    store: SharedControlStore,
) -> None:
    nonce = "nonce-secret-value-012345"
    assert await store.claim_admin_nonce("test", nonce)

    async with store._session_factory() as session:
        digest = await session.scalar(
            select(AdminRequestNonce.nonce_hash).where(
                AdminRequestNonce.environment == "test"
            )
        )

    assert digest == hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    assert nonce not in str(digest)


@pytest.mark.asyncio
async def test_daily_llm_budget_never_exceeds_limit(
    store: SharedControlStore,
) -> None:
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
async def test_daily_budget_isolated_by_environment_and_utc_date(
    store: SharedControlStore,
) -> None:
    today = date(2026, 11, 28)
    tomorrow = date(2026, 11, 29)

    assert await store.take_daily_llm_budget("staging", today, limit=1)
    assert await store.take_daily_llm_budget("production", today, limit=1)
    assert await store.take_daily_llm_budget("staging", tomorrow, limit=1)
    assert not await store.take_daily_llm_budget("staging", today, limit=1)


@pytest.mark.asyncio
async def test_negative_budget_is_rejected_and_zero_is_explicit_opt_out(
    store: SharedControlStore,
) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        await store.take_daily_llm_budget(
            "production", date(2026, 11, 28), limit=-1
        )

    assert await store.take_daily_llm_budget(
        "production", date(2026, 11, 28), limit=0
    )
    async with store._session_factory() as session:
        calls = await session.scalar(
            select(LLMDailyBudget.calls).where(
                LLMDailyBudget.environment == "production"
            )
        )
    assert calls is None


@pytest.mark.asyncio
async def test_nonce_contract_rejects_invalid_ttl_and_values(
    store: SharedControlStore,
) -> None:
    with pytest.raises(ValueError, match="ttl_seconds"):
        await store.claim_admin_nonce(
            "test", "nonce-0123456789abcdef", ttl_seconds=0
        )
    with pytest.raises(ValueError, match="environment"):
        await store.claim_admin_nonce(
            "environment-name-too-long", "nonce-0123456789abcdef"
        )
    with pytest.raises(ValueError, match="16–128"):
        await store.claim_admin_nonce("test", "short")


@pytest.mark.asyncio
async def test_rate_limit_bucket_is_atomic_per_environment_and_fixed_window(
    store: SharedControlStore,
) -> None:
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
    key = "203.0.113.8:auth"

    assert await store.consume_rate_limit_bucket("staging", key, 1, 60, now=now)
    assert not await store.consume_rate_limit_bucket("staging", key, 1, 60, now=now)
    assert await store.consume_rate_limit_bucket("production", key, 1, 60, now=now)
    assert await store.consume_rate_limit_bucket(
        "staging", key, 1, 60, now=now + timedelta(seconds=60)
    )

    async with store._session_factory() as session:
        rows = list((await session.scalars(select(SharedRateLimitBucket))).all())

    assert len(rows) == 3
    assert {row.environment for row in rows} == {"staging", "production"}
    assert all(row.hits == 1 for row in rows)


@pytest.mark.asyncio
async def test_rate_limit_bucket_stores_hmac_not_raw_or_plain_ip_hash(
    store: SharedControlStore,
) -> None:
    environment = "production"
    key = "203.0.113.44:auth"
    window_seconds = 60
    now = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)

    assert await store.consume_rate_limit_bucket(
        environment, key, 5, window_seconds, now=now
    )

    async with store._session_factory() as session:
        row = (await session.scalars(select(SharedRateLimitBucket))).one()

    material = f"{environment}:{window_seconds}:{key}".encode("utf-8")
    expected = hmac.new(
        settings.SECRET_KEY.encode("utf-8"), material, hashlib.sha256
    ).hexdigest()
    assert row.bucket_hash == expected
    assert row.bucket_hash != hashlib.sha256(key.encode("utf-8")).hexdigest()
    assert key not in row.bucket_hash
