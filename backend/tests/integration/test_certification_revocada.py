"""A Paddle refund revokes certification access but preserves the financial audit row."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.content import Track
from app.models.exam import CertificationPurchase
from app.services import certification

pytestmark = pytest.mark.asyncio


@pytest.fixture()
async def cert_seed(db_session):
    db_session.add(Track(id="trkREV", name_es="C", name_en="C", order=97, is_certification=True))
    await db_session.commit()
    return {"track_id": "trkREV"}


async def _purchase(db, user_id, track_id, *, ref: str):
    return await certification.grant(
        db,
        user_id,
        track_id,
        source="paddle",
        price_usd=Decimal("39.99"),
        external_ref=ref,
    )


async def _rows(db, user_id):
    return (
        await db.scalars(
            select(CertificationPurchase)
            .where(CertificationPurchase.user_id == user_id)
            .order_by(CertificationPurchase.created_at)
        )
    ).all()


async def test_revoke_retains_row_and_removes_access(db_session, cert_seed, user) -> None:
    track_id = cert_seed["track_id"]
    await _purchase(db_session, user.id, track_id, ref="txn_a")
    assert await certification.purchase_for(db_session, user.id, track_id) is not None

    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_a") is True

    rows = await _rows(db_session, user.id)
    assert len(rows) == 1
    assert rows[0].revoked_at is not None
    assert rows[0].price_usd == Decimal("39.99")
    assert rows[0].external_ref == "txn_a"
    assert await certification.purchase_for(db_session, user.id, track_id) is None


async def test_repeated_refund_is_idempotent_and_does_not_change_timestamp(db_session, cert_seed, user) -> None:
    track_id = cert_seed["track_id"]
    await _purchase(db_session, user.id, track_id, ref="txn_b")

    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_b") is True
    first = (await _rows(db_session, user.id))[0].revoked_at
    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_b") is False
    assert (await _rows(db_session, user.id))[0].revoked_at == first


async def test_new_transaction_can_purchase_after_refund(db_session, cert_seed, user) -> None:
    track_id = cert_seed["track_id"]
    old = await _purchase(db_session, user.id, track_id, ref="txn_c")
    await certification.revoke_purchase_by_external_ref(db_session, "txn_c")

    new = await _purchase(db_session, user.id, track_id, ref="txn_d")

    assert new.id != old.id
    assert new.revoked_at is None
    assert await certification.purchase_for(db_session, user.id, track_id) == new
    rows = await _rows(db_session, user.id)
    assert len(rows) == 2
    assert sum(1 for row in rows if row.revoked_at is None) == 1


async def test_duplicate_active_purchase_remains_idempotent(db_session, cert_seed, user) -> None:
    track_id = cert_seed["track_id"]
    first = await _purchase(db_session, user.id, track_id, ref="txn_e")
    second = await _purchase(db_session, user.id, track_id, ref="txn_f")

    assert first.id == second.id
    assert len([row for row in await _rows(db_session, user.id) if row.revoked_at is None]) == 1


async def test_unrelated_refund_does_not_revoke_purchase(db_session, cert_seed, user) -> None:
    track_id = cert_seed["track_id"]
    await _purchase(db_session, user.id, track_id, ref="txn_g")

    assert await certification.revoke_purchase_by_external_ref(
        db_session, f"txn_{uuid.uuid4().hex}"
    ) is False
    assert await certification.purchase_for(db_session, user.id, track_id) is not None


async def test_redelivery_of_old_refund_does_not_restore_or_replace_new_purchase(
    db_session, cert_seed, user
) -> None:
    track_id = cert_seed["track_id"]
    refunded = await _purchase(db_session, user.id, track_id, ref="txn_old")
    await certification.revoke_purchase_by_external_ref(db_session, "txn_old")
    current = await _purchase(db_session, user.id, track_id, ref="txn_new")

    replayed = await certification.grant_paddle(db_session, user.id, track_id, "txn_old")

    assert replayed.id == refunded.id
    assert replayed.revoked_at is not None
    assert await certification.purchase_for(db_session, user.id, track_id) == current
    assert len(await _rows(db_session, user.id)) == 2
