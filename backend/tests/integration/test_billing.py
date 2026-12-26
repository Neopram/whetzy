"""Integration tests for Stripe billing (7.2).

Tests use unittest.mock to patch stripe calls — no real Stripe credentials
needed. Covers:
- POST /billing/checkout → returns checkout_url; persists stripe_customer_id
- POST /billing/checkout when Stripe not configured → 503
- POST /billing/webhook checkout.session.completed → activates subscription
- POST /billing/webhook subscription.updated → updates status/tier
- POST /billing/webhook subscription.deleted → cancels subscription
- POST /billing/webhook missing signature → 400
- POST /billing/webhook unknown customer → no-op 200
- GET /billing/subscription → returns current state
"""

from __future__ import annotations

import hashlib
import hmac
import itertools
import json
import time
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest
import stripe
from sqlalchemy import func, select

from app.core.security import create_access_token
from app.models.analytics import AnalyticsEvent
from app.models.payment_provider_event import BillingProviderEvent
from app.models.user import User

BILLING = "/api/v1/billing"
_ip_counter = itertools.count(400)
_event_counter = itertools.count(1)

FAKE_CUSTOMER_ID = "cus_test_abc123"
FAKE_SUB_ID = "sub_test_xyz789"
FAKE_PRICE_PLUS = "price_plus_test"
FAKE_CHECKOUT_URL = "https://checkout.stripe.com/test/session"


def _ip() -> str:
    n = next(_ip_counter)
    return f"198.51.100.{n % 255 or 255}"


def _h(extra: dict | None = None) -> dict:
    headers = {"X-Real-IP": _ip()}
    if extra:
        headers.update(extra)
    return headers


def _auth(user: User) -> dict:
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


def _fake_sub(status: str = "active", price_id: str = FAKE_PRICE_PLUS) -> dict:
    return {
        "id": FAKE_SUB_ID,
        "status": status,
        "current_period_end": int(time.time()) + 30 * 86400,
        "items": {
            "data": [
                {
                    "price": {
                        "id": price_id,
                    }
                }
            ]
        },
    }


def _fake_stripe_event(
    event_type: str,
    data_object: dict,
    *,
    event_id: str | None = None,
    created: int | None = None,
) -> dict:
    return {
        "id": event_id or f"evt_test_stripe_{next(_event_counter)}",
        "object": "event",
        "created": int(time.time()) if created is None else created,
        "type": event_type,
        "data": {"object": data_object},
    }


def _stripe_sig(payload: bytes, secret: str = "whsec_test") -> str:
    ts = str(int(time.time()))
    signed = f"{ts}.{payload.decode()}"
    sig = hmac.new(secret.encode(), signed.encode(), hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


# ── Checkout ──────────────────────────────────────────────────────────────────


async def test_checkout_creates_session(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.services.stripe_service.stripe", _make_stripe_mock())
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    r = await client.post(
        f"{BILLING}/checkout",
        json={"price_id": FAKE_PRICE_PLUS},
        headers=_h(_auth(user)),
    )
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["checkout_url"] == FAKE_CHECKOUT_URL

    await db_session.refresh(user)
    assert user.stripe_customer_id == FAKE_CUSTOMER_ID


async def test_checkout_returns_503_when_not_configured(client, user):
    r = await client.post(
        f"{BILLING}/checkout",
        json={"price_id": FAKE_PRICE_PLUS},
        headers=_h(_auth(user)),
    )
    assert r.status_code == 503


async def test_checkout_requires_auth(client):
    r = await client.post(
        f"{BILLING}/checkout",
        json={"price_id": FAKE_PRICE_PLUS},
        headers=_h(),
    )
    assert r.status_code == 401


# ── Webhook ───────────────────────────────────────────────────────────────────


async def test_webhook_checkout_completed_activates_subscription(
    client, user, db_session, monkeypatch
):
    # Pre-set stripe_customer_id so webhook can find the user
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()

    mock_stripe = _make_stripe_mock()
    monkeypatch.setattr("app.services.stripe_service.stripe", mock_stripe)
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    event_obj = {
        "subscription": FAKE_SUB_ID,
        "customer": FAKE_CUSTOMER_ID,
    }
    event = _fake_stripe_event("checkout.session.completed", event_obj)
    payload = json.dumps(event).encode()
    sig = _stripe_sig(payload)

    # Override construct_event to return our fake event (bypass real HMAC)
    mock_stripe.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from(event, "sk_test_fake"))

    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": sig, "Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text
    assert r.json()["received"] is True

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.stripe_subscription_id == FAKE_SUB_ID
    assert user.subscription_status == "active"
    assert user.subscription_tier == "plus"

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


async def test_webhook_renewal_of_already_premium_user_does_not_refire_conversion_event(
    client, user, db_session, monkeypatch
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.stripe_subscription_id = FAKE_SUB_ID
    user.subscription_provider = "stripe"
    user.is_premium = True
    user.subscription_status = "active"
    user.subscription_tier = "plus"
    await db_session.commit()

    mock_stripe = _make_stripe_mock()
    monkeypatch.setattr("app.services.stripe_service.stripe", mock_stripe)
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    # A renewal: still active, same tier — is_premium stays True throughout.
    sub = _fake_sub(status="active", price_id=FAKE_PRICE_PLUS)
    sub["customer"] = FAKE_CUSTOMER_ID
    event = _fake_stripe_event("customer.subscription.updated", sub)
    payload = json.dumps(event).encode()
    mock_stripe.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from(event, "sk_test_fake"))

    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": "t=1,v1=fake", "Content-Type": "application/json"},
    )
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.is_premium is True

    events = (
        await db_session.execute(
            select(AnalyticsEvent).where(
                AnalyticsEvent.user_id == user.id,
                AnalyticsEvent.event_type == "subscription_started",
            )
        )
    ).scalars().all()
    assert len(events) == 0


async def test_webhook_subscription_deleted_cancels(client, user, db_session, monkeypatch):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.stripe_subscription_id = FAKE_SUB_ID
    user.subscription_provider = "stripe"
    user.is_premium = True
    user.subscription_status = "active"
    await db_session.commit()

    mock_stripe = _make_stripe_mock()
    monkeypatch.setattr("app.services.stripe_service.stripe", mock_stripe)
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")

    event_obj = {"id": FAKE_SUB_ID, "customer": FAKE_CUSTOMER_ID, "status": "canceled"}
    event = _fake_stripe_event("customer.subscription.deleted", event_obj)
    payload = json.dumps(event).encode()
    mock_stripe.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from(event, "sk_test_fake"))

    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": "t=1,v1=fake", "Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text

    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_status == "canceled"


async def test_webhook_missing_signature_returns_400(client):
    r = await client.post(
        f"{BILLING}/webhook",
        content=b"{}",
        headers=_h({"Content-Type": "application/json"}),
    )
    assert r.status_code == 400


async def test_webhook_unknown_customer_returns_200(client, monkeypatch):
    mock_stripe = _make_stripe_mock()
    monkeypatch.setattr("app.services.stripe_service.stripe", mock_stripe)
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")

    event_obj = {"id": FAKE_SUB_ID, "customer": "cus_unknown_999", "status": "active"}
    event = _fake_stripe_event("customer.subscription.updated", event_obj)
    payload = json.dumps(event).encode()
    mock_stripe.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from(event, "sk_test_fake"))

    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": "t=1,v1=fake", "Content-Type": "application/json"},
    )
    assert r.status_code == 200
    assert r.json()["received"] is True


async def test_webhook_subscription_updated(client, user, db_session, monkeypatch):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.stripe_subscription_id = FAKE_SUB_ID
    user.subscription_provider = "stripe"
    user.is_premium = True
    user.subscription_status = "active"
    user.subscription_expires_at = datetime.fromtimestamp(int(time.time()) + 3600, tz=UTC)
    await db_session.commit()

    mock_stripe = _make_stripe_mock()
    monkeypatch.setattr("app.services.stripe_service.stripe", mock_stripe)
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub(status="past_due", price_id=FAKE_PRICE_PLUS)
    sub["customer"] = FAKE_CUSTOMER_ID
    event = _fake_stripe_event("customer.subscription.updated", sub)
    payload = json.dumps(event).encode()
    mock_stripe.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from(event, "sk_test_fake"))

    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": "t=1,v1=fake", "Content-Type": "application/json"},
    )
    assert r.status_code == 200

    await db_session.refresh(user)
    assert user.subscription_status == "past_due"
    assert user.is_premium is False  # past_due is not active/trialing


@pytest.mark.parametrize(
    "invalid_period_end",
    [None, "not-a-timestamp", True, int(time.time()) - 60],
)
async def test_active_stripe_subscription_without_future_expiry_goes_to_manual_review(
    client, user, db_session, monkeypatch, invalid_period_end
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.services.stripe_service.stripe", _make_stripe_mock())
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub()
    sub["customer"] = FAKE_CUSTOMER_ID
    sub["current_period_end"] = invalid_period_end
    event_id = f"evt_stripe_bad_expiry_{next(_event_counter)}"
    event = _fake_stripe_event(
        "customer.subscription.updated", sub, event_id=event_id
    )
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        return_value=stripe.Event.construct_from(event, "sk_test_fake")
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    payload = json.dumps(event).encode()
    response = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_provider is None
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason in {
        "missing_or_invalid_subscription_period_end",
        "non_future_or_invalid_subscription_period_end",
    }


async def test_unknown_stripe_price_cannot_fall_back_to_plus(client, user, db_session, monkeypatch):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.services.stripe_service.stripe", _make_stripe_mock())
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub(price_id="price_not_sold_by_whetzy")
    sub["customer"] = FAKE_CUSTOMER_ID
    event = _fake_stripe_event("customer.subscription.created", sub)
    event_id = event["id"]
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        return_value=stripe.Event.construct_from(event, "sk_test_fake")
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    payload = json.dumps(event).encode()
    response = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_provider is None
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "unrecognized_or_missing_stripe_price"


async def test_manual_review_stripe_event_does_not_block_older_valid_update(
    client, user, db_session, monkeypatch
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    now = int(time.time())
    invalid = _fake_sub()
    invalid["customer"] = FAKE_CUSTOMER_ID
    invalid["current_period_end"] = None
    invalid_event = _fake_stripe_event(
        "customer.subscription.updated",
        invalid,
        event_id="evt_stripe_review_watermark",
        created=now + 60,
    )
    valid = _fake_sub()
    valid["customer"] = FAKE_CUSTOMER_ID
    valid_event = _fake_stripe_event(
        "customer.subscription.updated",
        valid,
        event_id="evt_stripe_valid_after_review",
        created=now,
    )
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        side_effect=[
            stripe.Event.construct_from(invalid_event, "sk_test_fake"),
            stripe.Event.construct_from(valid_event, "sk_test_fake"),
        ]
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    for event in (invalid_event, valid_event):
        payload = json.dumps(event).encode()
        response = await client.post(
            f"{BILLING}/webhook",
            content=payload,
            headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
        )
        assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is True
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == "evt_stripe_valid_after_review",
        )
    )
    assert row is not None and row.status == "processed"


async def test_old_stripe_cancellation_cannot_revoke_a_new_subscription(
    client, user, db_session, monkeypatch
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.stripe_subscription_id = "sub_current"
    user.subscription_provider = "stripe"
    user.subscription_status = "active"
    user.subscription_tier = "plus"
    user.subscription_expires_at = datetime.fromtimestamp(int(time.time()) + 3600, tz=UTC)
    user.is_premium = True
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")

    event = _fake_stripe_event(
        "customer.subscription.deleted",
        {"id": "sub_old", "customer": FAKE_CUSTOMER_ID, "status": "canceled"},
    )
    event_id = event["id"]
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        return_value=stripe.Event.construct_from(event, "sk_test_fake")
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    payload = json.dumps(event).encode()
    response = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.subscription_provider == "stripe"
    assert user.stripe_subscription_id == "sub_current"
    assert user.subscription_status == "active"
    assert user.is_premium is True
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "subscription_identity_not_current"


async def test_duplicate_stripe_event_is_processed_once(client, user, db_session, monkeypatch):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub()
    sub["customer"] = FAKE_CUSTOMER_ID
    event = _fake_stripe_event(
        "customer.subscription.created", sub, event_id="evt_stripe_dedupe"
    )
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        return_value=stripe.Event.construct_from(event, "sk_test_fake")
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)
    payload = json.dumps(event).encode()
    headers = {
        **_h(),
        "stripe-signature": _stripe_sig(payload),
        "Content-Type": "application/json",
    }

    first = await client.post(f"{BILLING}/webhook", content=payload, headers=headers)
    second = await client.post(f"{BILLING}/webhook", content=payload, headers=headers)

    assert first.status_code == second.status_code == 200
    await db_session.refresh(user)
    assert user.is_premium is True
    count = await db_session.scalar(
        select(func.count()).select_from(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == "evt_stripe_dedupe",
        )
    )
    assert count == 1


async def test_older_stripe_event_is_ignored_after_newer_event(
    client, user, db_session, monkeypatch
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub()
    sub["customer"] = FAKE_CUSTOMER_ID
    current = int(time.time())
    newer = _fake_stripe_event(
        "customer.subscription.updated", sub,
        event_id="evt_stripe_newer", created=current + 30,
    )
    older = _fake_stripe_event(
        "customer.subscription.updated", {**sub, "status": "past_due"},
        event_id="evt_stripe_older", created=current,
    )
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        side_effect=[
            stripe.Event.construct_from(newer, "sk_test_fake"),
            stripe.Event.construct_from(older, "sk_test_fake"),
        ]
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    for event in (newer, older):
        payload = json.dumps(event).encode()
        response = await client.post(
            f"{BILLING}/webhook",
            content=payload,
            headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
        )
        assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.subscription_status == "active"
    assert user.is_premium is True
    older_row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == "evt_stripe_older",
        )
    )
    assert older_row is not None
    assert older_row.status == "ignored_stale"


async def test_stripe_purchase_cannot_take_over_live_paddle_entitlement(
    client, user, db_session, monkeypatch
):
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.subscription_provider = "paddle"
    user.paddle_subscription_id = "sub_paddle_current"
    user.subscription_status = "active"
    user.subscription_tier = "pro"
    user.subscription_expires_at = datetime.fromtimestamp(int(time.time()) + 3600, tz=UTC)
    user.is_premium = True
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)

    sub = _fake_sub()
    sub["customer"] = FAKE_CUSTOMER_ID
    event = _fake_stripe_event("customer.subscription.created", sub)
    event_id = event["id"]
    mock = _make_stripe_mock()
    mock.Webhook.construct_event = MagicMock(
        return_value=stripe.Event.construct_from(event, "sk_test_fake")
    )
    monkeypatch.setattr("app.services.stripe_service.stripe", mock)

    payload = json.dumps(event).encode()
    response = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.subscription_provider == "paddle"
    assert user.paddle_subscription_id == "sub_paddle_current"
    assert user.subscription_tier == "pro"
    assert user.is_premium is True
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "other_provider_entitlement_active"


# ── Subscription state ────────────────────────────────────────────────────────


async def test_get_subscription_free_user(client, user):
    r = await client.get(f"{BILLING}/subscription", headers=_h(_auth(user)))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["is_premium"] is False
    assert data["subscription_status"] is None
    assert data["subscription_tier"] is None


async def test_get_subscription_premium_user(client, user, db_session, monkeypatch):
    user.is_premium = True
    user.subscription_status = "active"
    user.subscription_tier = "plus"
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    user.stripe_subscription_id = FAKE_SUB_ID
    await db_session.commit()

    r = await client.get(f"{BILLING}/subscription", headers=_h(_auth(user)))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["is_premium"] is True
    assert data["subscription_status"] == "active"
    assert data["subscription_tier"] == "plus"


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_stripe_mock() -> MagicMock:
    mock = MagicMock()

    # Customer.create
    mock.Customer.create.return_value = stripe.Customer.construct_from({"id": FAKE_CUSTOMER_ID}, "sk_test_fake")

    # checkout.Session.create
    mock.checkout = MagicMock()
    mock.checkout.Session.create.return_value = stripe.checkout.Session.construct_from(
        {"url": FAKE_CHECKOUT_URL}, "sk_test_fake"
    )

    # Subscription.retrieve (used by checkout.session.completed)
    mock.Subscription.retrieve.return_value = stripe.Subscription.construct_from(_fake_sub(), "sk_test_fake")

    # Webhook.construct_event — tests override per-case. Todo lo que devuelve el
    # mock es un objeto real de stripe, no un dict: desde stripe 15 no lo son.
    mock.Webhook.construct_event = MagicMock(return_value=stripe.Event.construct_from({}, "sk_test_fake"))

    return mock


# ── SDK real (stripe 15) ──────────────────────────────────────────────────────


async def test_webhook_with_the_real_stripe_sdk_activates_subscription(
    client, user, db_session, monkeypatch
):
    """Sin sustituir el SDK: firma HMAC verificada por `stripe.Webhook` de verdad
    y la suscripción como `stripe.Subscription`. Desde stripe 15 sus objetos no
    son `dict` (`dict(event)` y `sub.get` lanzan), y los tests de arriba, que
    cambian el módulo por diccionarios, no podían verlo (2026-10-02, #75)."""
    user.stripe_customer_id = FAKE_CUSTOMER_ID
    await db_session.commit()
    monkeypatch.setattr("app.core.config.settings.STRIPE_SECRET_KEY", "sk_test_fake")
    monkeypatch.setattr("app.core.config.settings.STRIPE_WEBHOOK_SECRET", "whsec_test")
    monkeypatch.setattr("app.core.config.settings.STRIPE_PRICE_PLUS", FAKE_PRICE_PLUS)
    retrieved = stripe.Subscription.construct_from(_fake_sub(), "sk_test_fake")
    monkeypatch.setattr(stripe.Subscription, "retrieve", MagicMock(return_value=retrieved))

    event = {
        "id": "evt_test_real_sdk",
        "object": "event",
        **_fake_stripe_event(
            "checkout.session.completed",
            {"object": "checkout.session", "subscription": FAKE_SUB_ID, "customer": FAKE_CUSTOMER_ID},
        ),
    }
    payload = json.dumps(event).encode()
    r = await client.post(
        f"{BILLING}/webhook",
        content=payload,
        headers={**_h(), "stripe-signature": _stripe_sig(payload), "Content-Type": "application/json"},
    )
    assert r.status_code == 200, r.text

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.stripe_subscription_id == FAKE_SUB_ID
    assert user.subscription_tier == "plus"
    assert user.subscription_expires_at is not None
