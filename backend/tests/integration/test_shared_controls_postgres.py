"""Real PostgreSQL concurrency tests for independent Whetzy API worker pools.

CI supplies TEST_SHARED_CONTROLS_DATABASE_URL and applies all Alembic
migrations before this suite. Tables are deliberately not created here:
a missing migration must fail the test, not be hidden by create_all().
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget
from app.services.shared_controls import SharedControlStore

TEST_DATABASE_URL = os.getenv("TEST_SHARED_CONTROLS_DATABASE_URL")


@pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="TEST_SHARED_CONTROLS_DATABASE_URL is set by the backend CI PostgreSQL service",
)
@pytest.mark.asyncio
async def test_nonce_and_daily_budget_are_atomic_across_independent_postgres_pools() -> None:
    assert TEST_DATABASE_URL is not None
    engine_a = create_async_engine(TEST_DATABASE_URL, pool_size=2, max_overflow=0)
    engine_b = create_async_engine(TEST_DATABASE_URL, pool_size=2, max_overflow=0)
    factory_a = async_sessionmaker(engine_a, expire_on_commit=False)
    factory_b = async_sessionmaker(engine_b, expire_on_commit=False)
    store_a = SharedControlStore(factory_a)
    store_b = SharedControlStore(factory_b)
    environment = f"ci{uuid.uuid4().hex[:12]}"
    nonce = f"nonce-{uuid.uuid4().hex}"
    nonce_hash = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    utc_day = datetime.now(UTC).date()
    try:
        # Distinct SQLAlchemy engines/pools model requests handled by separate
        # Gunicorn workers, with PostgreSQL enforcing uniqueness and the cap.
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
        assert stored_hash == nonce_hash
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
    finally:
        async with factory_a() as session:
            await session.execute(
                delete(AdminRequestNonce).where(
                    AdminRequestNonce.environment == environment
                )
            )
            await session.execute(
                delete(LLMDailyBudget).where(
                    LLMDailyBudget.environment == environment
                )
            )
            await session.commit()
        await engine_b.dispose()
        await engine_a.dispose()
