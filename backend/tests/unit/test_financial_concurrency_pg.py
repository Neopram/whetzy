"""PostgreSQL-only concurrency regressions for Whetzy financial ledgers.

SQLite does not enforce row locks. These tests are skipped unless
WHETZY_PG_TEST_URL points to a disposable, fully migrated PostgreSQL database.
They intentionally use independent sessions/pool connections.
"""
from __future__ import annotations

import asyncio
import os
import uuid

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.economy import CreditLedger, PromoCode, PromoCodeRedemption
from app.models.user import User
from app.services.economy import CreditsService, PromoCodeService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _new_user() -> User:
    uid = uuid.uuid4()
    return User(
        id=uid,
        email=f"finance-race-{uid.hex[:10]}@whetzy.test",
        username=f"fr{uid.hex[:10]}",
        hashed_password="test-only",
        display_name="Financial race test",
        language="en",
    )


@pytest.mark.asyncio
async def test_two_concurrent_spends_cannot_overdraw_one_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user()
    try:
        async with factory() as session:
            session.add(user)
            await session.flush()
            await CreditsService.grant_credits(
                session, user.id, 100, "admin_adjust", ref_id="pg-spend-race"
            )
            await session.commit()

        original_balance = CreditsService.get_balance

        async def slow_balance(db, user_id):  # type: ignore[no-untyped-def]
            value = await original_balance(db, user_id)
            # Widen the read→write window. The user-row FOR UPDATE lock must
            # serialize the second caller before it can read the balance.
            await asyncio.sleep(0.20)
            return value

        monkeypatch.setattr(CreditsService, "get_balance", staticmethod(slow_balance))
        gate = asyncio.Barrier(2)

        async def spend(ref_id: str) -> bool:
            async with factory() as session:
                await gate.wait()
                ok = await CreditsService.spend_fifo(
                    session, user.id, 80, "concurrent_spend", ref_id=ref_id
                )
                await session.commit()
                return ok

        results = await asyncio.gather(spend("pg-race-a"), spend("pg-race-b"))
        assert results.count(True) == 1, results

        async with factory() as session:
            balance = await CreditsService.get_balance(session, user.id)
            assert balance == 20
    finally:
        async with factory() as session:
            await session.execute(delete(CreditLedger).where(CreditLedger.user_id == user.id))
            await session.execute(delete(User).where(User.id == user.id))
            await session.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_promo_max_uses_is_atomic_across_independent_sessions() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    users = [_new_user(), _new_user()]
    promo_code = f"R{uuid.uuid4().hex[:8].upper()}"
    promo = PromoCode(
        code=promo_code,
        code_type="campaign",
        credits=25,
        max_uses=1,
        current_uses=0,
        created_by="pg-concurrency-test",
    )
    try:
        async with factory() as session:
            session.add_all([*users, promo])
            await session.commit()

        gate = asyncio.Barrier(2)

        async def redeem(user_id: uuid.UUID) -> int | None:
            async with factory() as session:
                await gate.wait()
                credits = await PromoCodeService.redeem_code(session, user_id, promo_code)
                await session.commit()
                return credits

        results = await asyncio.gather(*(redeem(user.id) for user in users))
        assert results.count(25) == 1, results
        assert results.count(None) == 1, results

        async with factory() as session:
            current_uses = await session.scalar(
                select(PromoCode.current_uses).where(PromoCode.id == promo.id)
            )
            redemptions = await session.scalar(
                select(func.count()).select_from(PromoCodeRedemption).where(
                    PromoCodeRedemption.promo_code_id == promo.id
                )
            )
            total_credits = await session.scalar(
                select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(
                    CreditLedger.user_id.in_([user.id for user in users]),
                    CreditLedger.reason == "promo_code",
                )
            )
            assert current_uses == 1
            assert redemptions == 1
            assert total_credits == 25
    finally:
        async with factory() as session:
            await session.execute(
                delete(PromoCodeRedemption).where(PromoCodeRedemption.promo_code_id == promo.id)
            )
            await session.execute(delete(CreditLedger).where(CreditLedger.user_id.in_([u.id for u in users])))
            await session.execute(delete(PromoCode).where(PromoCode.id == promo.id))
            await session.execute(delete(User).where(User.id.in_([u.id for u in users])))
            await session.commit()
        await engine.dispose()
