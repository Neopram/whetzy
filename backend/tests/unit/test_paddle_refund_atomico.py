"""Pg-1: un reembolso completo que retira la certificación y el plan es todo o nada.

`_apply_refund` hacía `commit` tras retirar la certificación. Ese commit confirmaba
también la fila de `paddle_events`; si la retirada del plan fallaba después, Paddle
reintentaba, el reintento se descartaba como duplicado y el plan no se retiraba nunca.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.api.v1.endpoints import webhooks
from app.core.config import settings
from app.models.content import Track
from app.models.exam import CertificationPurchase
from app.models.paddle_event import PaddleEvent
from app.services import certification, paddle_billing

SECRET = "pdl_ntfset_test_secret"
PLUS = "pri_plus_test"
WEBHOOK = "/api/v1/webhooks/paddle"


@pytest.fixture(autouse=True)
def paddle_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(settings, "PADDLE_PRICE_PLUS", PLUS)
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_TOLERANCE_SECONDS", 5)


def _body(event_type: str, data: dict, event_id: str) -> bytes:
    return json.dumps({
        "event_id": event_id, "event_type": event_type,
        "occurred_at": datetime.now(UTC).isoformat(), "notification_id": "ntf_01test", "data": data,
    }).encode()


async def _post(client, body: bytes):
    ts = int(time.time())
    h1 = hmac.new(SECRET.encode(), f"{ts}:".encode() + body, hashlib.sha256).hexdigest()
    return await client.post(WEBHOOK, content=body, headers={"Paddle-Signature": f"ts={ts};h1={h1}"})


def _sub(user_id) -> dict:
    ends = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    return {
        "id": "sub_01pg1", "status": "active", "items": [{"price": {"id": PLUS}}],
        "current_billing_period": {"starts_at": datetime.now(UTC).isoformat(), "ends_at": ends},
        "scheduled_change": None, "custom_data": {"user_id": str(user_id)}, "canceled_at": None,
    }


async def _setup(client, db_session, user) -> dict:
    db_session.add(Track(id="trkPG1", name_es="C", name_en="C", order=96, is_certification=True))
    await db_session.commit()
    await certification.grant(db_session, user.id, "trkPG1", source="paddle", external_ref="txn_pg1")
    await db_session.commit()
    assert (await _post(client, _body("subscription.created", _sub(user.id), "evt_pg1_sub"))).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is True
    return {
        "action": "refund", "type": "full", "status": "approved",
        "transaction_id": "txn_pg1", "subscription_id": "sub_01pg1",
    }


@pytest.mark.asyncio
async def test_si_falla_la_retirada_del_plan_el_reintento_la_aplica(client, db_session, user, monkeypatch) -> None:
    refund = await _setup(client, db_session, user)
    real = paddle_billing.revoke_refunded_subscription

    def boom(_user):
        raise RuntimeError("fallo a mitad de la retirada")

    monkeypatch.setattr(paddle_billing, "revoke_refunded_subscription", boom)
    body = _body("adjustment.created", refund, "evt_pg1_refund")
    assert (await _post(client, body)).status_code == 500  # Paddle reintentará

    # Nada del primer intento quedó confirmado a medias.
    db_session.expire_all()
    assert await db_session.get(PaddleEvent, "evt_pg1_refund") is None
    assert (await db_session.scalars(
        select(CertificationPurchase).where(CertificationPurchase.external_ref == "txn_pg1")
    )).first() is not None

    # Paddle reintenta el mismo evento y ahora funciona.
    monkeypatch.setattr(paddle_billing, "revoke_refunded_subscription", real)

    async def fake_cancel(sub_id: str, *, immediately: bool = False) -> bool:
        return True

    monkeypatch.setattr(paddle_billing, "cancel_subscription", fake_cancel)
    assert (await _post(client, body)).status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False
    assert (await db_session.scalars(
        select(CertificationPurchase).where(CertificationPurchase.external_ref == "txn_pg1")
    )).first() is None



@pytest.mark.asyncio
async def test_manual_review_subscription_event_does_not_advance_paddle_watermark(
    db_session,
):
    now = datetime.now(UTC)
    db_session.add(
        PaddleEvent(
            event_id="evt_paddle_manual_watermark",
            event_type="subscription.updated",
            entity_id="sub_watermark",
            occurred_at=now + timedelta(minutes=5),
            processing_status="manual_review",
            review_reason="missing_subscription_period_end",
        )
    )
    await db_session.commit()

    # An older but valid event is not stale because the newer event never
    # changed entitlement; it was retained for manual review only.
    assert await webhooks._is_stale(
        db_session, "sub_watermark", now
    ) is False



@pytest.mark.asyncio
async def test_failed_provider_cancellation_after_refund_is_manual_review(
    client, db_session, user, monkeypatch
) -> None:
    refund = await _setup(client, db_session, user)

    async def cancel_fails(sub_id: str, *, immediately: bool = False) -> bool:
        return False

    monkeypatch.setattr(paddle_billing, "cancel_subscription", cancel_fails)
    body = _body("adjustment.created", refund, "evt_pg1_cancel_failed")
    response = await _post(client, body)

    assert response.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is False
    assert (await db_session.scalars(
        select(CertificationPurchase).where(CertificationPurchase.external_ref == "txn_pg1")
    )).first() is None
    row = await db_session.get(PaddleEvent, "evt_pg1_cancel_failed")
    assert row is not None
    assert row.processing_status == "manual_review"
    assert row.review_reason == "provider_cancel_after_refund_failed"
