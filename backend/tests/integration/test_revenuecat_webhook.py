"""Integration tests for RevenueCat webhook (17.14 — mobile IAP, sandbox).

Event shapes and the Authorization-header auth mechanism match RevenueCat's
public docs (verified live 2026-09-27, see revenuecat_service.py's module
docstring) — no real RevenueCat credentials needed, these are recorded/
constructed sample events, not live calls.

Covers:
- POST /billing/revenuecat/webhook when not configured → 503
- POST /billing/revenuecat/webhook wrong/missing Authorization → 400
- INITIAL_PURCHASE → activates subscription, tier from entitlement_ids
- RENEWAL → refreshes expiry
- CANCELLATION → status=canceled, access NOT revoked immediately (39.31 handles the cutoff)
- EXPIRATION → is_premium False, status=expired
- unknown entitlement_id → no-op (200, user untouched)
- unknown app_user_id → no-op 200
- GET /billing/subscription reports subscription_provider
"""

from __future__ import annotations

import itertools
import json
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest

from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models.analytics import AnalyticsEvent
from app.models.user import User

BILLING = "/api/v1/billing"
_ip_counter = itertools.count(500)

FAKE_AUTH = "rc_whsec_test_fake"
ENTITLEMENT_PLUS = "plus_entitlement"
ENTITLEMENT_PRO = "pro_entitlement"


def _as_utc(value: datetime) -> datetime:
    """SQLite drops tzinfo on DateTime(timezone=True) reads; compare as UTC."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _ip() -> str:
    n = next(_ip_counter)
    return f"198.51.100.{n % 255 or 255}"


def _h(extra: dict | None = None) -> dict:
    headers = {"X-Forwarded-For": _ip()}
    if extra:
        headers.update(extra)
    return headers


def _auth(user: User) -> dict:
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


def _event(event_type: str, app_user_id: str, **extra) -> bytes:
    body = {
        "event": {
            "type": event_type,
            "id": str(uuid.uuid4()),
            "app_user_id": app_user_id,
            "environment": "SANDBOX",
            "event_timestamp_ms": int(time.time() * 1000),
            "store": "PLAY_STORE",
            **extra,
        },
        "api_version": "1.0",
    }
    return json.dumps(body).encode()


def _rc_headers(configured: bool = True) -> dict:
    return {**_h(), "Authorization": FAKE_AUTH if configured else "wrong-secret", "Content-Type": "application/json"}


async def test_webhook_returns_503_when_not_configured(client):
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    r = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers={**_h(), "Content-Type": "application/json"},
    )
    assert r.status_code == 503


async def test_webhook_wrong_authorization_returns_400(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    r = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(configured=False),
    )
    assert r.status_code == 400


async def test_webhook_missing_authorization_returns_400(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    r = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers={**_h(), "Content-Type": "application/json"},
    )
    assert r.status_code == 400


async def test_initial_purchase_activates_subscription(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)

    expires_ms = int(time.time() * 1000) + 30 * 86400 * 1000
    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=expires_ms,
    )

    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200, r.text
    assert r.json()["received"] is True

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_tier == "plus"
    assert user.subscription_status == "active"
    assert user.subscription_provider == "revenuecat"
    assert user.subscription_expires_at is not None

    # 37.20: the false->true transition fires subscription_started exactly once.
    events = (
        await db_session.execute(
            select(AnalyticsEvent).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event_type == "subscription_started",
            )
        )
    ).scalars().all()
    assert len(events) == 1


async def test_renewal_refreshes_expiry(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PRO", ENTITLEMENT_PRO)

    user.is_premium = True
    user.subscription_tier = "pro"
    user.subscription_status = "active"
    user.subscription_provider = "revenuecat"
    await db_session.commit()

    new_expiry_ms = int(time.time() * 1000) + 60 * 86400 * 1000
    payload = _event(
        "RENEWAL",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PRO],
        expiration_at_ms=new_expiry_ms,
    )
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.subscription_tier == "pro"
    assert user.is_premium is True

    # Already premium before the webhook fired — a renewal must not refire.
    events = (
        await db_session.execute(
            select(AnalyticsEvent).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event_type == "subscription_started",
            )
        )
    ).scalars().all()
    assert len(events) == 0


async def test_voluntary_cancellation_does_not_revoke_paid_period(
    client, user, db_session, monkeypatch
):
    """UNSUBSCRIBE turns off renewal; already-paid access continues."""
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)

    user.is_premium = True
    user.subscription_tier = "plus"
    user.subscription_status = "active"
    user.subscription_provider = "revenuecat"
    user.subscription_expires_at = datetime.now(UTC) + timedelta(days=30)
    await db_session.commit()

    payload = _event("CANCELLATION", str(user.id), cancel_reason="UNSUBSCRIBE")
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.subscription_status == "canceled"
    assert user.is_premium is True
    assert user.subscription_tier == "plus"
    assert user.subscription_expires_at is not None
    assert _as_utc(user.subscription_expires_at) > datetime.now(UTC)


async def test_customer_support_refund_revokes_the_refunded_period_immediately(
    client, user, db_session, monkeypatch
):
    """A support refund is not the same as a voluntary auto-renew cancellation."""
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)

    future_expiry = datetime.now(UTC) + timedelta(days=30)
    user.is_premium = True
    user.subscription_tier = "plus"
    user.subscription_status = "active"
    user.subscription_provider = "revenuecat"
    user.subscription_expires_at = future_expiry
    await db_session.commit()

    payload = _event(
        "CANCELLATION",
        str(user.id),
        cancel_reason="CUSTOMER_SUPPORT",
        expiration_at_ms=int(future_expiry.timestamp() * 1000),
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.subscription_status == "refunded"
    assert user.is_premium is False
    assert user.subscription_tier == "plus"  # retain tier history for a reversal
    assert user.subscription_expires_at is not None
    assert _as_utc(user.subscription_expires_at) <= datetime.now(UTC)


async def test_refund_reversed_restores_a_valid_revenuecat_entitlement(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)

    user.is_premium = False
    user.subscription_tier = "plus"
    user.subscription_status = "refunded"
    user.subscription_provider = "revenuecat"
    user.subscription_expires_at = datetime.now(UTC)
    await db_session.commit()

    expires_ms = int((datetime.now(UTC) + timedelta(days=30)).timestamp() * 1000)
    payload = _event(
        "REFUND_REVERSED",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=expires_ms,
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "processed"

    await db_session.refresh(user)
    assert user.subscription_status == "active"
    assert user.subscription_provider == "revenuecat"
    assert user.subscription_tier == "plus"
    assert user.is_premium is True
    assert user.subscription_expires_at is not None
    assert _as_utc(user.subscription_expires_at) > datetime.now(UTC)


async def test_expiration_revokes_access(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)

    user.is_premium = True
    user.subscription_tier = "plus"
    user.subscription_status = "canceled"
    user.subscription_provider = "revenuecat"
    await db_session.commit()

    payload = _event("EXPIRATION", str(user.id))
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.subscription_status == "expired"
    assert user.is_premium is False


async def test_unrecognized_entitlement_is_a_noop(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)

    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=["some_other_product_not_sold_here"],
        expiration_at_ms=int(time.time() * 1000) + 86400_000,
    )
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_tier is None


async def test_unknown_app_user_id_returns_200(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)

    payload = _event(
        "INITIAL_PURCHASE",
        str(uuid.uuid4()),  # no such user
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 86400_000,
    )
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200
    assert r.json()["received"] is True


async def test_malformed_app_user_id_is_a_noop(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    payload = _event("INITIAL_PURCHASE", "not-a-uuid")
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200




async def test_revenuecat_duplicate_event_is_applied_once(client, user, db_session, monkeypatch):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 30 * 86400 * 1000,
    )
    event_id = json.loads(payload)["event"]["id"]

    first = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    second = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert first.status_code == 200 and second.status_code == 200
    assert second.json().get("duplicate") is True

    rows = (
        await db_session.execute(
            select(BillingProviderEvent).where(
                BillingProviderEvent.provider == "revenuecat",
                BillingProviderEvent.event_id == event_id,
            )
        )
    ).scalars().all()
    assert len(rows) == 1
    assert rows[0].status == "processed"
    events = (
        await db_session.execute(
            select(AnalyticsEvent).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event_type == "subscription_started",
            )
        )
    ).scalars().all()
    assert len(events) == 1


async def test_revenuecat_older_expiration_cannot_revoke_newer_renewal(
    client, user, db_session, monkeypatch
):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    now_ms = int(time.time() * 1000)

    newer = _event(
        "RENEWAL",
        str(user.id),
        event_timestamp_ms=now_ms + 20_000,
        original_transaction_id="new-transaction",
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=now_ms + 60 * 86400 * 1000,
    )
    older = _event(
        "EXPIRATION",
        str(user.id),
        event_timestamp_ms=now_ms + 10_000,
        original_transaction_id="old-transaction",
    )
    first = await client.post(f"{BILLING}/revenuecat/webhook", content=newer, headers=_rc_headers())
    second = await client.post(f"{BILLING}/revenuecat/webhook", content=older, headers=_rc_headers())
    assert first.status_code == 200 and second.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_status == "active"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == json.loads(older)["event"]["id"],
        )
    )
    assert row is not None and row.status == "ignored_stale"


async def test_revenuecat_late_old_entity_expiration_cannot_revoke_new_purchase(
    client, user, db_session, monkeypatch
):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    now_ms = int(time.time() * 1000)

    current_purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        event_timestamp_ms=now_ms + 20_000,
        original_transaction_id="new-transaction",
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=now_ms + 60 * 86400 * 1000,
    )
    old_expiration = _event(
        "EXPIRATION",
        str(user.id),
        event_timestamp_ms=now_ms + 30_000,
        original_transaction_id="old-transaction",
    )
    first = await client.post(
        f"{BILLING}/revenuecat/webhook", content=current_purchase, headers=_rc_headers()
    )
    second = await client.post(
        f"{BILLING}/revenuecat/webhook", content=old_expiration, headers=_rc_headers()
    )
    assert first.status_code == 200 and second.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_status == "active"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == json.loads(old_expiration)["event"]["id"],
        )
    )
    assert row is not None and row.status == "ignored_old_entity"


async def test_revenuecat_alias_identity_resolves_original_whetzy_user(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    payload = json.loads(
        _event(
            "INITIAL_PURCHASE",
            "anonymous-revenuecat-id",
            original_app_user_id=str(user.id),
            aliases=["anonymous-revenuecat-id", str(user.id)],
            entitlement_ids=[ENTITLEMENT_PLUS],
            expiration_at_ms=int(time.time() * 1000) + 30 * 86400 * 1000,
        )
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=json.dumps(payload).encode(),
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is True


async def test_get_subscription_reports_revenuecat_provider(client, user, db_session):
    user.is_premium = True
    user.subscription_tier = "plus"
    user.subscription_status = "active"
    user.subscription_provider = "revenuecat"
    await db_session.commit()

    r = await client.get(f"{BILLING}/subscription", headers=_h(_auth(user)))
    assert r.status_code == 200, r.text
    assert r.json()["subscription_provider"] == "revenuecat"


# ── Un raíl no pisa a otro (P0-D, 2026-11-01) ─────────────────────────────────
# Antes ningún manejador miraba `subscription_provider`: una caducidad de RevenueCat
# le quitaba el acceso a quien paga por Paddle, y una compra móvil le cambiaba el
# proveedor a quien ya tenía Paddle activo.


async def _paddle_user(db_session, user, *, expires_in_days: int):
    from datetime import UTC, datetime, timedelta

    user.is_premium = True
    user.subscription_tier = "pro"
    user.subscription_status = "active"
    user.subscription_provider = "paddle"
    user.subscription_expires_at = datetime.now(UTC) + timedelta(days=expires_in_days)
    await db_session.commit()


async def test_revenuecat_expiration_does_not_touch_a_live_paddle_plan(client, user, db_session, monkeypatch):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    await _paddle_user(db_session, user, expires_in_days=20)
    payload = _event("EXPIRATION", str(user.id))

    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert (user.is_premium, user.subscription_status, user.subscription_provider) == (True, "active", "paddle")
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == json.loads(payload)["event"]["id"],
        )
    )
    assert row is not None and row.status == "manual_review"


async def test_revenuecat_cancellation_does_not_touch_a_live_paddle_plan(client, user, db_session, monkeypatch):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    await _paddle_user(db_session, user, expires_in_days=20)
    payload = _event("CANCELLATION", str(user.id))

    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers()
    )
    assert response.status_code == 200
    await db_session.refresh(user)
    assert (user.subscription_status, user.subscription_provider) == ("active", "paddle")
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == json.loads(payload)["event"]["id"],
        )
    )
    assert row is not None and row.status == "manual_review"


async def test_revenuecat_purchase_does_not_take_over_a_live_paddle_plan(client, user, db_session, monkeypatch):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    await _paddle_user(db_session, user, expires_in_days=20)
    payload = _event(
        "INITIAL_PURCHASE", str(user.id), entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 30 * 86400 * 1000,
    )

    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200
    await db_session.refresh(user)
    assert (user.subscription_provider, user.subscription_tier) == ("paddle", "pro")
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == json.loads(payload)["event"]["id"],
        )
    )
    assert row is not None and row.status == "manual_review"


async def test_revenuecat_purchase_applies_when_the_other_rail_has_lapsed(client, user, db_session, monkeypatch):
    """Un plan de Paddle ya vencido no bloquea una compra móvil legítima."""
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    await _paddle_user(db_session, user, expires_in_days=-3)
    user.is_premium = False
    await db_session.commit()

    await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=_event(
            "INITIAL_PURCHASE", str(user.id), entitlement_ids=[ENTITLEMENT_PLUS],
            expiration_at_ms=int(time.time() * 1000) + 30 * 86400 * 1000,
        ),
        headers=_rc_headers(),
    )

    await db_session.refresh(user)
    assert (user.subscription_provider, user.is_premium) == ("revenuecat", True)


async def test_initial_purchase_without_expiry_is_recorded_for_manual_review(
    client, user, db_session, monkeypatch
):
    """Recurring entitlements must not inherit the resolver's unbounded None expiry."""
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH
    )
    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS
    )
    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        # Intentionally missing expiration_at_ms.
    )
    event_id = json.loads(payload)["event"]["id"]

    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_provider is None
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"


async def test_unknown_revenuecat_event_is_durably_recorded_without_entitlement_change(
    client, user, db_session, monkeypatch
):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH
    )
    payload = _event("TRANSFER", str(user.id), transferred_from=["old-id"])
    event_id = json.loads(payload)["event"]["id"]

    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ignored_unsupported"

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_provider is None

    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "ignored_unsupported"
    assert row.event_type == "TRANSFER"


async def test_unknown_revenuecat_event_does_not_poison_lifecycle_ordering(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH
    )
    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS
    )
    now_ms = int(time.time() * 1000)
    unsupported = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=_event(
            "TRANSFER",
            str(user.id),
            event_timestamp_ms=now_ms,
        ),
        headers=_rc_headers(),
    )
    assert unsupported.status_code == 200

    # A supported purchase timestamped just before the unrecognized event
    # must still be processed: ignored_unsupported is not an entitlement
    # ordering watermark.
    supported = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=_event(
            "INITIAL_PURCHASE",
            str(user.id),
            entitlement_ids=[ENTITLEMENT_PLUS],
            expiration_at_ms=now_ms + 30 * 86400 * 1000,
            event_timestamp_ms=now_ms - 1000,
        ),
        headers=_rc_headers(),
    )
    assert supported.status_code == 200, supported.text
    assert supported.json()["status"] == "processed"
    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_provider == "revenuecat"

@pytest.mark.parametrize(
    "expiration_at_ms",
    [None, "not-a-timestamp", True, 1],
)
async def test_invalid_revenuecat_expiry_is_recorded_for_manual_review(
    client, user, db_session, monkeypatch, expiration_at_ms
):
    """Null, malformed, boolean and past expiry values never grant a recurring tier."""
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH
    )
    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS
    )
    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=expiration_at_ms,
    )
    event_id = json.loads(payload)["event"]["id"]

    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "manual_review"

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_provider is None
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None and row.status == "manual_review"

async def test_duplicate_unsupported_revenuecat_event_is_not_reinserted(
    client, user, db_session, monkeypatch
):
    from app.models.payment_provider_event import BillingProviderEvent

    monkeypatch.setattr(
        "app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH
    )
    payload = _event("TRANSFER", str(user.id))
    event_id = json.loads(payload)["event"]["id"]

    first = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    second = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert first.status_code == 200 and first.json()["status"] == "ignored_unsupported"
    assert second.status_code == 200 and second.json()["duplicate"] is True

    count = await db_session.scalar(
        select(func.count()).select_from(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert count == 1
