"""PostgreSQL-only concurrency contracts for QA-23-005.

SQLite is intentionally insufficient here: these contracts depend on real
unique-index arbitration and SELECT ... FOR UPDATE across independent sessions.
They are authored only; the final QA gate controls their execution.
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.requests import Request

from app.models.admin import AdminActionLog
from app.models.auth import UserSession
from app.models.economy import Referral
from app.models.user import User
from app.services.admin_action_idempotency import (
    complete_admin_action,
    reserve_admin_action,
)
from app.services.economy import ReferralService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _request(session_id: uuid.UUID, path: str) -> Request:
    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "server": ("localhost", 8000),
        "client": ("127.0.0.1", 41000),
        "root_path": "",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "headers": [],
    }
    request = Request(scope)
    request.state.auth_session_id = str(session_id)
    return request


async def _new_user(db: AsyncSession, prefix: str) -> User:
    uid = uuid.uuid4()
    user = User(
        id=uid,
        email=f"{prefix}-{uid.hex[:10]}@whetzy.test",
        username=f"{prefix}-{uid.hex[:10]}",
        hashed_password="synthetic-only",
        display_name="QA-23 synthetic actor",
        language="en",
    )
    db.add(user)
    await db.flush()
    return user


@pytest.mark.asyncio
async def test_two_independent_sessions_claim_one_idempotency_key_once() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=6, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    actor_id, session_id, key = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    path = "/api/v1/admin/qa23-synthetic-mutation"
    try:
        async with factory() as db:
            actor = await _new_user(db, "qa23-idem")
            actor_id = actor.id
            session = UserSession(
                id=session_id,
                user_id=actor_id,
                fingerprint="e" * 64,
                ip="127.0.0.1",
                user_agent="qa23-postgres-replay",
                device_name="synthetic replay session",
            )
            db.add(session)
            await db.commit()

        barrier = asyncio.Barrier(2)

        async def submit() -> str:
            async with factory() as db:
                await barrier.wait()
                claim = await reserve_admin_action(
                    db,
                    _request(session_id, path),
                    actor_id=actor_id,
                    target_user_id=actor_id,
                    target_ref="synthetic-target",
                    action="qa23_pg_race",
                    idempotency_key=key,
                    payload={"value": "same-canonical-command"},
                )
                if claim.replayed:
                    return "replayed"
                complete_admin_action(claim, {"accepted": True})
                await db.commit()
                return "created"

        outcomes = await asyncio.gather(submit(), submit())
        assert sorted(outcomes) == ["created", "replayed"], outcomes

        async with factory() as db:
            rows = (
                await db.execute(
                    select(AdminActionLog).where(AdminActionLog.idempotency_key == key)
                )
            ).scalars().all()
            assert len(rows) == 1
            assert rows[0].result == "success"
            assert rows[0].data == {"accepted": True}
    finally:
        async with factory() as db:
            await db.execute(delete(AdminActionLog).where(AdminActionLog.idempotency_key == key))
            await db.execute(delete(UserSession).where(UserSession.id == session_id))
            await db.execute(delete(User).where(User.id == actor_id))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_two_referral_clawbacks_for_one_beneficiary_recalculate_milestone_once() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=6, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    referrer_id = uuid.uuid4()
    referral_ids = [uuid.uuid4(), uuid.uuid4(), uuid.uuid4()]
    now = datetime.now(UTC)
    try:
        async with factory() as db:
            referrer = await _new_user(db, "qa23-referrer")
            referrer_id = referrer.id
            referrer.granted_tier = "plus"
            referrer.granted_tier_expires_at = now + timedelta(days=60)
            referred_users = [await _new_user(db, "qa23-referred") for _ in range(3)]
            db.add_all(
                Referral(
                    id=referral_id,
                    referrer_id=referrer_id,
                    referred_id=referred.id,
                    status="credited",
                    activated_at=now - timedelta(days=8),
                    credited_at=now - timedelta(days=1),
                )
                for referral_id, referred in zip(referral_ids, referred_users, strict=True)
            )
            await db.commit()
            referred_ids = [user.id for user in referred_users]

        async def clawback(referral_id: uuid.UUID) -> str | None:
            async with factory() as db:
                result = await ReferralService.clawback(
                    db, referral_id, "fraud", now=now
                )
                await db.commit()
                revoked = result["milestone_revoked"]
                assert revoked is None or isinstance(revoked, str)
                return revoked

        outcomes = await asyncio.gather(
            clawback(referral_ids[0]),
            clawback(referral_ids[1]),
        )
        assert outcomes.count("pro_month") == 1, outcomes
        assert outcomes.count(None) == 1, outcomes

        async with factory() as db:
            remaining = await db.scalar(
                select(func.count()).select_from(Referral).where(
                    Referral.referrer_id == referrer_id,
                    Referral.status == "credited",
                )
            )
            assert remaining == 1
    finally:
        async with factory() as db:
            await db.execute(delete(Referral).where(Referral.referrer_id == referrer_id))
            await db.execute(delete(User).where(User.id == referrer_id))
            await db.execute(delete(User).where(User.username.like("qa23-referred-%")))
            await db.commit()
        await engine.dispose()
