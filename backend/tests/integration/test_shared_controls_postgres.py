"""Real PostgreSQL concurrency tests for Whetzy shared controls.

CI supplies TEST_SHARED_CONTROLS_DATABASE_URL. Each SharedControlStore gets
its own engine/pool to model separate Gunicorn workers rather than sharing a
single AsyncSession or connection.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget, RateLimitCounter
from app.services.shared_controls import SharedControlStore

TEST_DATABASE_URL = os.getenv("TEST_SHARED_CONTROLS_DATABASE_URL")


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_SHARED_CONTROLS_DATABASE_URL is set by the backend CI PostgreSQL service",
)
@pytest.mark.asyncio
async def test_nonce_daily_budget_and_rate_limit_are_atomic_across_independent_postgres_pools() -> None:
    assert TEST_DATABASE_URL is not None
    engine_a = create_async_engine(TEST_DATABASE_URL, pool_size=2, max_overflow=0)
    engine_b = create_async_engine(TEST_DATABASE_URL, pool_size=2, max_overflow=0)
    factory_a = async_sessionmaker(engine_a, expire_on_commit=False)
    factory_b = async_sessionmaker(engine_b, expire_on_commit=False)
    store_a = SharedControlStore(factory_a)
    store_b = SharedControlStore(factory_b)
    environment = f"ci{uuid.uuid4().hex[:12]}"
    nonce = f"nonce-{uuid.uuid4().hex}"
    utc_day = datetime.now(UTC).date()
    bucket_hash: str | None = None

    schema_ready = False
    try:
        async with engine_a.begin() as connection:
            await connection.run_sync(
                lambda sync: AdminRequestNonce.__table__.create(sync, checkfirst=True)
            )
            await connection.run_sync(
                lambda sync: LLMDailyBudget.__table__.create(sync, checkfirst=True)
            )
            await connection.run_sync(
                lambda sync: RateLimitCounter.__table__.create(sync, checkfirst=True)
            )
        schema_ready = True

        nonce_claims = await asyncio.gather(
            store_a.claim_admin_nonce(environment, nonce),
            store_b.claim_admin_nonce(environment, nonce),
        )
        assert sorted(nonce_claims) == [False, True]

        async with factory_a() as session:
            stored_hash = await session.scalar(
                select(AdminRequestNonce.nonce_hash).where(
                    AdminRequestNonce.environment == environment
                )
            )
        assert stored_hash == hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        assert nonce not in str(stored_hash)

        budget_claims = await asyncio.gather(
            *(
                (store_a if index % 2 == 0 else store_b).take_daily_llm_budget(
                    environment, utc_day, limit=3
                )
                for index in range(20)
            )
        )
        assert sum(budget_claims) == 3

        async with factory_a() as session:
            stored_calls = await session.scalar(
                select(LLMDailyBudget.calls).where(
                    LLMDailyBudget.environment == environment,
                    LLMDailyBudget.utc_date == utc_day,
                )
            )
        assert stored_calls == 3

        # Rate-limit counters are also shared between independent worker pools.
        # All concurrent calls use one captured instant so a slow CI runner cannot
        # cross a fixed-window boundary while the assertions are in flight.
        rate_key = f"{environment}:auth:{uuid.uuid4().hex}"
        # Compute the cleanup key before the first insert so finally can remove
        # partially-created test data even when a concurrency assertion fails.
        bucket_hash = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            f"{settings.ENVIRONMENT}:60:{rate_key}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        # Exercise PostgreSQL BIGINT storage beyond the signed 32-bit Unix-time limit.
        rate_now = datetime(2040, 1, 1, tzinfo=UTC)
        window_start = int(rate_now.timestamp()) // 60 * 60
        assert window_start > 2**31 - 1
        rate_claims = await asyncio.gather(
            *(
                (store_a if index % 2 == 0 else store_b).consume_rate_limit_bucket(
                    rate_key,
                    limit=4,
                    window_seconds=60,
                    cleanup=index == 0,
                    now=rate_now,
                )
                for index in range(20)
            )
        )
        assert sum(rate_claims) == 4
        window_start = int(rate_now.timestamp()) // 60 * 60
        async with factory_a() as session:
            stored_hits = await session.scalar(
                select(RateLimitCounter.hits).where(
                    RateLimitCounter.bucket_hash == bucket_hash,
                    RateLimitCounter.window_start == window_start,
                )
            )
        assert stored_hits == 4

        # The nonce can be reused only after the replay window expires. The
        # expired claim is deleted before a new unique insert is attempted.
        expired_nonce = f"expired-{uuid.uuid4().hex}"
        now = datetime.now(UTC)
        async with factory_a() as session:
            session.add(
                AdminRequestNonce(
                    environment=environment,
                    nonce_hash=hashlib.sha256(expired_nonce.encode()).hexdigest(),
                    created_at=now - timedelta(minutes=20),
                    expires_at=now - timedelta(minutes=10),
                )
            )
            await session.commit()
        assert await store_b.claim_admin_nonce(environment, expired_nonce, now=now)

    finally:
        if schema_ready:
            async with factory_a() as session:
                await session.execute(
                    delete(AdminRequestNonce).where(AdminRequestNonce.environment == environment)
                )
                await session.execute(
                    delete(LLMDailyBudget).where(LLMDailyBudget.environment == environment)
                )
                if bucket_hash is not None:
                    await session.execute(
                        delete(RateLimitCounter).where(RateLimitCounter.bucket_hash == bucket_hash)
                    )
                await session.commit()
        await engine_b.dispose()
        await engine_a.dispose()
