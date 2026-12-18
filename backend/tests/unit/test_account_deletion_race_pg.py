"""PostgreSQL race tests for account deletion lifecycle locking.

Run only against a disposable, fully migrated database via WHETZY_PG_TEST_URL.
These tests use independent connections; SQLite cannot prove FOR UPDATE behavior.
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.admin import GDPRRequest
from app.models.user import User
from app.services import account_deletion

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _new_user(tag: str) -> User:
    return User(
        id=uuid.uuid4(),
        email=f"gdpr-race-{tag}@example.com",
        username=f"gdprrace{tag}",
        hashed_password="not-a-real-password-hash",
        display_name="GDPR race",
        language="en",
    )


@pytest.mark.asyncio
async def test_concurrent_deletion_requests_create_one_pending_request() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user(uuid.uuid4().hex[:8])
    try:
        async with sessions() as db:
            db.add(user)
            await db.commit()
            user_id = user.id

        async def request_deletion() -> datetime:
            async with sessions() as db:
                current = await db.get(User, user_id)
                assert current is not None
                return await account_deletion.request_deletion(db, current)

        dates = await asyncio.gather(request_deletion(), request_deletion())
        assert dates[0] == dates[1]

        async with sessions() as db:
            rows = (
                await db.execute(
                    select(GDPRRequest).where(
                        GDPRRequest.user_id == user_id,
                        GDPRRequest.request_type == "deletion",
                        GDPRRequest.status == "pending",
                    )
                )
            ).scalars().all()
            current = await db.get(User, user_id)
            assert current is not None
            assert len(rows) == 1
            assert current.is_active is False
            assert current.jwt_version == 2

    finally:
        async with sessions() as db:
            await db.execute(
                delete(GDPRRequest).where(GDPRRequest.user_id == user.id)
            )
            await db.execute(delete(User).where(User.id == user.id))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_concurrent_restore_and_expired_purge_have_one_terminal_outcome() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user(uuid.uuid4().hex[:8])
    user.is_active = False
    try:
        async with sessions() as db:
            db.add(user)
            await db.flush()
            db.add(
                GDPRRequest(
                    user_id=user.id,
                    request_type="deletion",
                    status="pending",
                    created_at=datetime.now(UTC) - timedelta(days=31),
                )
            )
            await db.commit()
            user_id = user.id

        async def restore() -> bool:
            async with sessions() as db:
                current = await db.get(User, user_id)
                assert current is not None
                return await account_deletion.restore_if_pending(db, current)

        async def purge() -> int:
            async with sessions() as db:
                return await account_deletion.purge_due(db)

        restored, purged = await asyncio.gather(restore(), purge())
        assert restored is False
        assert purged == 1

        async with sessions() as db:
            current = await db.get(User, user_id)
            rows = (
                await db.execute(
                    select(GDPRRequest).where(
                        GDPRRequest.user_id == user_id,
                        GDPRRequest.request_type == "deletion",
                    )
                )
            ).scalars().all()
            assert current is not None
            # The purge may win either before or after restore checks the grace,
            # but a stale restore must never reactivate a purged identity.
            assert current.hashed_password is None
            assert current.is_active is False
            assert rows and {row.status for row in rows} == {"completed"}

    finally:
        async with sessions() as db:
            await db.execute(
                delete(GDPRRequest).where(GDPRRequest.user_id == user.id)
            )
            await db.execute(delete(User).where(User.id == user.id))
            await db.commit()
        await engine.dispose()
