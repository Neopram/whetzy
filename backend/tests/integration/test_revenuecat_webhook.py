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
- CANCELLATION with CUSTOMER_SUPPORT (refund) → manual_review pending Owner policy
- EXPIRATION → is_premium False, status=expired
- unknown entitlement_id → no-op (200, user untouched)
- unknown app_user_id → no-op 200
- GET /billing/subscription reports subscription_provider
"""

from __future__ import annotations

import hashlib
import hmac
import itertools
import json
import time
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.analytics import AnalyticsEvent
from app.models.payment_provider_event import BillingProviderEvent
from app.models.user import User

BILLING = "/api/v1/billing"
_ip_counter = itertools.count(500)

FAKE_AUTH = "rc_whsec_test_fake"
ENTITLEMENT_PLUS = "plus_entitlement"
ENTITLEMENT_PRO = "pro_entitlement"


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


def _rc_headers(configured: bool = True, hmac_signature: str | None = None) -> dict:
    headers = {
        **_h(),
        "Authorization": FAKE_AUTH if configured else "wrong-secret",
        "Content-Type": "application/json",
    }
    if hmac_signature is not None:
        headers["X-RevenueCat-Webhook-Signature"] = hmac_signature
    return headers


def _hmac_signature(payload: bytes, *, secret: str, timestamp: int | None = None) -> str:
    timestamp = int(time.time()) if timestamp is None else timestamp
    signed = str(timestamp).encode("ascii") + b"." + payload
    digest = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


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


async def test_hmac_signature_is_required_when_signing_secret_is_configured(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_SECRET", "rc-signing-secret")
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(),
    )
    assert response.status_code == 400
    assert "signature" in response.text.lower()


async def test_hmac_signature_without_configured_secret_fails_closed(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_SECRET", "")
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(hmac_signature="t=1,v1=" + "0" * 64),
    )
    assert response.status_code == 503


async def test_valid_hmac_signature_accepts_the_exact_raw_request_body(client, user, db_session, monkeypatch):
    secret = "rc-signing-secret"
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_SECRET", secret)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    payload = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 30 * 86_400_000,
    )
    signature = _hmac_signature(payload, secret=secret)
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=payload,
        headers=_rc_headers(hmac_signature=signature),
    )
    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_provider == "revenuecat"


@pytest.mark.parametrize("signature_mode", ["tampered", "stale", "raw_body_changed"])
async def test_invalid_or_stale_hmac_signature_is_rejected(client, monkeypatch, signature_mode):
    secret = "rc-signing-secret"
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_SECRET", secret)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_TOLERANCE_SECONDS", 300)
    payload = _event("INITIAL_PURCHASE", str(uuid.uuid4()))
    sent_payload = payload
    if signature_mode == "stale":
        signature = _hmac_signature(payload, secret=secret, timestamp=int(time.time()) - 301)
    elif signature_mode == "raw_body_changed":
        signature = _hmac_signature(payload, secret=secret)
        # A semantically identical JSON body with one extra trailing space has
        # different bytes and must not validate against the original signature.
        sent_payload = payload + b" "
    else:
        valid = _hmac_signature(payload, secret=secret)
        signature = valid[:-1] + ("0" if valid[-1] != "0" else "1")
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=sent_payload,
        headers=_rc_headers(hmac_signature=signature),
    )
    assert response.status_code == 400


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


@pytest.mark.parametrize(
    "expiration_case",
    ["missing", "null", "malformed", "boolean", "past"],
)
async def test_recurring_revenuecat_grant_without_future_expiry_goes_to_manual_review(
    client, user, db_session, monkeypatch, expiration_case
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)

    extra = {"entitlement_ids": [ENTITLEMENT_PLUS]}
    if expiration_case == "null":
        extra["expiration_at_ms"] = None
    elif expiration_case == "malformed":
        extra["expiration_at_ms"] = "not-a-timestamp"
    elif expiration_case == "boolean":
        extra["expiration_at_ms"] = True
    elif expiration_case == "past":
        extra["expiration_at_ms"] = int(time.time() * 1000) - 60_000

    payload = _event("INITIAL_PURCHASE", str(user.id), **extra)
    event_id = json.loads(payload)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers()
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is False
    assert user.subscription_tier is None
    assert user.subscription_provider is None
    assert user.subscription_expires_at is None
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason in {
        "missing_or_invalid_expiration",
        "non_future_or_invalid_expiration",
    }


async def test_manual_review_revenuecat_event_does_not_block_older_valid_purchase(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"original-{user.id}"
    now_ms = int(time.time() * 1000)
    invalid = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=None,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
        event_timestamp_ms=now_ms + 60_000,
    )
    invalid_id = json.loads(invalid)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=invalid, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text
    invalid_row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == invalid_id,
        )
    )
    assert invalid_row is not None and invalid_row.status == "manual_review"

    valid = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=now_ms + 30 * 86_400_000,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
        event_timestamp_ms=now_ms,
    )
    valid_id = json.loads(valid)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=valid, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is True
    valid_row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == valid_id,
        )
    )
    assert valid_row is not None and valid_row.status == "processed"


async def test_revenuecat_refund_is_manual_review_until_owner_policy_exists(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    user.subscription_provider = "revenuecat"
    user.subscription_status = "active"
    user.subscription_tier = "plus"
    user.subscription_expires_at = datetime.fromtimestamp(
        int(time.time()) + 3600, tz=UTC
    )
    user.is_premium = True
    await db_session.commit()

    payload = _event(
        "REFUND",
        str(user.id),
        original_transaction_id=f"original-{user.id}",
        transaction_id=f"txn-{user.id}",
    )
    event_id = json.loads(payload)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers()
    )

    assert response.status_code == 200, response.text
    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_provider == "revenuecat"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "refund_owner_decision_required"


async def test_revenuecat_transfer_is_recorded_for_review_without_changing_access(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    payload = _event("TRANSFER", str(user.id))
    event_id = json.loads(payload)["event"]["id"]

    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers()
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
    assert row.review_reason == "transfer_owner_decision_required"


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


async def test_cancellation_does_not_revoke_access_immediately(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"original-{user.id}"
    expires_at = int(time.time() * 1000) + 60 * 60 * 1000
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=expires_at,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    payload = _event(
        "CANCELLATION",
        str(user.id),
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200, r.text

    await db_session.refresh(user)
    assert user.subscription_status == "canceled"
    # Still premium — access continues until subscription_expires_at (39.31).
    assert user.is_premium is True
    assert user.subscription_tier == "plus"


async def test_customer_support_refund_is_manual_review_and_does_not_change_entitlement(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_HMAC_SECRET", "")
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"refund-{user.id}"
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 30 * 86_400_000,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    refund_event = _event(
        "CANCELLATION",
        str(user.id),
        cancel_reason="CUSTOMER_SUPPORT",
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    event_id = json.loads(refund_event)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=refund_event, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_status == "active"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "refund_owner_decision_required"


async def test_billing_error_cancellation_does_not_change_live_access(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"billing-error-{user.id}"
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 60 * 60 * 1000,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    billing_error = _event(
        "CANCELLATION",
        str(user.id),
        cancel_reason="BILLING_ERROR",
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    event_id = json.loads(billing_error)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=billing_error, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_status == "active"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "ignored_unsupported"
    assert row.review_reason == "billing_error_wait_for_expiration"


async def test_customer_support_expiration_stays_in_manual_review(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"refund-expiration-{user.id}"
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 60 * 60 * 1000,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    refund_expiration = _event(
        "EXPIRATION",
        str(user.id),
        expiration_reason="CUSTOMER_SUPPORT",
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    event_id = json.loads(refund_expiration)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=refund_expiration, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_status == "active"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "refund_owner_decision_required"


async def test_expiration_revokes_access(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    transaction_id = f"original-{user.id}"
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 60 * 60 * 1000,
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    payload = _event(
        "EXPIRATION",
        str(user.id),
        original_transaction_id=transaction_id,
        transaction_id=f"txn-{user.id}",
    )
    r = await client.post(f"{BILLING}/revenuecat/webhook", content=payload, headers=_rc_headers())
    assert r.status_code == 200, r.text

    await db_session.refresh(user)
    assert user.subscription_status == "expired"
    assert user.is_premium is False


async def test_expiration_for_another_transaction_cannot_revoke_active_entitlement(
    client, user, db_session, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    current_transaction = f"current-{user.id}"
    purchase = _event(
        "INITIAL_PURCHASE",
        str(user.id),
        entitlement_ids=[ENTITLEMENT_PLUS],
        expiration_at_ms=int(time.time() * 1000) + 30 * 86_400_000,
        original_transaction_id=current_transaction,
        transaction_id=f"current-txn-{user.id}",
    )
    response = await client.post(
        f"{BILLING}/revenuecat/webhook", content=purchase, headers=_rc_headers()
    )
    assert response.status_code == 200, response.text

    older_transaction_expiration = _event(
        "EXPIRATION",
        str(user.id),
        original_transaction_id=f"older-{user.id}",
        transaction_id=f"older-txn-{user.id}",
    )
    event_id = json.loads(older_transaction_expiration)["event"]["id"]
    response = await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=older_transaction_expiration,
        headers=_rc_headers(),
    )
    assert response.status_code == 200, response.text

    await db_session.refresh(user)
    assert user.is_premium is True
    assert user.subscription_provider == "revenuecat"
    row = await db_session.scalar(
        select(BillingProviderEvent).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    assert row is not None
    assert row.status == "manual_review"
    assert row.review_reason == "different_revenuecat_subscription_active"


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
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    await _paddle_user(db_session, user, expires_in_days=20)

    r = await client.post(
        f"{BILLING}/revenuecat/webhook", content=_event("EXPIRATION", str(user.id)), headers=_rc_headers()
    )

    assert r.status_code == 200, r.text
    await db_session.refresh(user)
    assert (user.is_premium, user.subscription_status, user.subscription_provider) == (True, "active", "paddle")


async def test_revenuecat_cancellation_does_not_touch_a_live_paddle_plan(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    await _paddle_user(db_session, user, expires_in_days=20)

    await client.post(
        f"{BILLING}/revenuecat/webhook", content=_event("CANCELLATION", str(user.id)), headers=_rc_headers()
    )

    await db_session.refresh(user)
    assert (user.subscription_status, user.subscription_provider) == ("active", "paddle")


async def test_revenuecat_purchase_does_not_take_over_a_live_paddle_plan(client, user, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_WEBHOOK_AUTHORIZATION", FAKE_AUTH)
    monkeypatch.setattr("app.core.config.settings.REVENUECAT_ENTITLEMENT_PLUS", ENTITLEMENT_PLUS)
    await _paddle_user(db_session, user, expires_in_days=20)

    await client.post(
        f"{BILLING}/revenuecat/webhook",
        content=_event(
            "INITIAL_PURCHASE", str(user.id), entitlement_ids=[ENTITLEMENT_PLUS],
            expiration_at_ms=int(time.time() * 1000) + 30 * 86400 * 1000,
        ),
        headers=_rc_headers(),
    )

    await db_session.refresh(user)
    assert (user.subscription_provider, user.subscription_tier) == ("paddle", "pro")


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
