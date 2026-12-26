"""Stripe checkout + webhook processing (7.2).

Thin wrapper around the stripe-python library so tests can patch it at
``app.services.stripe_service.stripe``.

Design decisions:
- We store stripe_customer_id on the User so we can re-use the customer
  across multiple checkout sessions rather than creating duplicates.
- Subscription tier is derived from the Stripe price ID at webhook time;
  mapping lives in PRICE_TO_TIER so it can be extended without code change.
- is_premium stays True for any active/trialing subscription; it is the
  field the rest of the app uses for feature gating (kept separate so 7.3
  can add finer-grained entitlements on top).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import stripe as _stripe

from app.core.config import settings
from app.models.user import User

stripe = _stripe  # aliased so tests can patch: patch("app.services.stripe_service.stripe")

PRICE_TO_TIER: dict[str, str] = {}  # populated at call time from settings


def _price_map() -> dict[str, str]:
    m: dict[str, str] = {}
    if settings.STRIPE_PRICE_PLUS:
        m[settings.STRIPE_PRICE_PLUS] = "plus"
    if settings.STRIPE_PRICE_PRO:
        m[settings.STRIPE_PRICE_PRO] = "pro"
    if settings.STRIPE_PRICE_CREATOR:
        m[settings.STRIPE_PRICE_CREATOR] = "creator"
    return m


def _configured() -> bool:
    return bool(settings.STRIPE_SECRET_KEY)


def create_checkout_session(user: User, price_id: str) -> str:
    """Return the Stripe-hosted checkout URL for *price_id*.

    Raises ``RuntimeError`` if Stripe is not configured (STRIPE_SECRET_KEY empty).
    """
    if not _configured():
        raise RuntimeError("Stripe not configured: set STRIPE_SECRET_KEY")

    stripe.api_key = settings.STRIPE_SECRET_KEY

    # Re-use existing customer or create one
    if user.stripe_customer_id:
        customer_id = user.stripe_customer_id
    else:
        customer = stripe.Customer.create(email=user.email, metadata={"user_id": str(user.id)})
        customer_id = customer["id"]

    session = stripe.checkout.Session.create(
        customer=customer_id,
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url=settings.STRIPE_SUCCESS_URL + "?session_id={CHECKOUT_SESSION_ID}",
        cancel_url=settings.STRIPE_CANCEL_URL,
        metadata={"user_id": str(user.id)},
    )
    # Persist customer_id even before checkout completes; idempotent on retry
    user.stripe_customer_id = customer_id
    return str(session["url"])


def verify_webhook(payload: bytes, sig_header: str) -> dict[str, Any]:
    """Parse and verify a Stripe webhook event.

    Raises ``stripe.error.SignatureVerificationError`` on bad signature.
    Raises ``RuntimeError`` if webhook secret is not configured.
    """
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise RuntimeError("Stripe webhook secret not configured: set STRIPE_WEBHOOK_SECRET")
    stripe.api_key = settings.STRIPE_SECRET_KEY
    event = stripe.Webhook.construct_event(
        payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
    )
    # Desde stripe 15 sus objetos no son dict: `dict(event)` lanza TypeError.
    data: dict[str, Any] = event.to_dict()
    return data


def subscription_payload(event: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve the subscription object once for a signed Stripe event."""
    event_type = event.get("type")
    data = event.get("data")
    data_object = data.get("object") if isinstance(data, dict) else None
    if not isinstance(data_object, dict):
        return None

    if event_type == "checkout.session.completed":
        raw_id = data_object.get("subscription")
        if not isinstance(raw_id, str) or not raw_id.strip():
            return None
        stripe.api_key = settings.STRIPE_SECRET_KEY
        subscription = stripe.Subscription.retrieve(raw_id.strip())
        return subscription.to_dict()

    if event_type in (
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    ):
        return data_object
    return None


def _subscription_id(subscription: dict[str, Any]) -> str | None:
    value = subscription.get("id")
    return value.strip() if isinstance(value, str) and value.strip() else None


def _subscription_tier(subscription: dict[str, Any]) -> str | None:
    items = subscription.get("items")
    rows = items.get("data") if isinstance(items, dict) else None
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        return None
    price = rows[0].get("price")
    price_id = price.get("id") if isinstance(price, dict) else None
    if not isinstance(price_id, str):
        return None
    return _price_map().get(price_id)


def subscription_expiration(
    subscription: dict[str, Any], *, now: datetime | None = None
) -> datetime | None:
    """Return a strictly future Stripe billing-period end."""
    raw = subscription.get("current_period_end")
    if isinstance(raw, bool) or not isinstance(raw, int) or raw <= 0:
        return None
    try:
        expiry = datetime.fromtimestamp(raw, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
    reference = now or datetime.now(UTC)
    return expiry if expiry > reference else None


def _other_rail_is_live(user: User, *, now: datetime | None = None) -> bool:
    """Do not let Stripe take over an active or grandfathered entitlement."""
    if not user.is_premium or user.subscription_provider == "stripe":
        return False
    expiry = user.subscription_expires_at
    if expiry is None:
        return True
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=UTC)
    return expiry > (now or datetime.now(UTC))


def subscription_event_review_reason(
    user: User,
    event_type: str,
    subscription: dict[str, Any] | None,
    *,
    now: datetime | None = None,
) -> str | None:
    """Fail closed when Stripe cannot prove subscription identity, plan and expiry."""
    reference = now or datetime.now(UTC)
    if subscription is None:
        return "subscription_not_resolved"
    incoming_id = _subscription_id(subscription)
    if incoming_id is None:
        return "subscription_identity_missing"

    if event_type == "customer.subscription.deleted":
        if user.subscription_provider != "stripe" or user.stripe_subscription_id != incoming_id:
            return "subscription_identity_not_current"
        return None

    if _other_rail_is_live(user, now=reference):
        return "other_provider_entitlement_active"

    current_expiry = user.subscription_expires_at
    if current_expiry is not None and current_expiry.tzinfo is None:
        current_expiry = current_expiry.replace(tzinfo=UTC)
    current_live = (
        user.is_premium
        and (current_expiry is None or current_expiry > reference)
    )
    if current_live and user.subscription_provider == "stripe":
        if user.stripe_subscription_id is None:
            return "current_subscription_identity_missing"
        if user.stripe_subscription_id != incoming_id:
            return "different_stripe_subscription_active"

    if str(subscription.get("status") or "") in ("active", "trialing"):
        if _subscription_tier(subscription) is None:
            return "unrecognized_or_missing_stripe_price"
        raw_expiry = subscription.get("current_period_end")
        if subscription_expiration(subscription, now=reference) is None:
            return (
                "missing_or_invalid_subscription_period_end"
                if raw_expiry is None
                else "non_future_or_invalid_subscription_period_end"
            )
    return None


def apply_subscription_event(
    user: User,
    event: dict[str, Any],
    subscription: dict[str, Any] | None = None,
) -> bool:
    """Apply one Stripe event after identity/expiry validation by the endpoint."""
    event_type = event.get("type", "")
    if subscription is None:
        subscription = subscription_payload(event)
    if subscription is None:
        return False

    subscription_id = _subscription_id(subscription)
    if subscription_id is None:
        return False

    if event_type == "customer.subscription.deleted":
        user.subscription_status = "canceled"
        user.is_premium = False
        user.subscription_expires_at = datetime.now(UTC)
        user.subscription_provider = "stripe"
        user.stripe_subscription_id = subscription_id
        return True

    if event_type in (
        "checkout.session.completed",
        "customer.subscription.created",
        "customer.subscription.updated",
    ):
        status = str(subscription.get("status") or "")
        tier = _subscription_tier(subscription)
        expiry = subscription_expiration(subscription)
        user.stripe_subscription_id = subscription_id
        user.subscription_status = status
        user.subscription_provider = "stripe"
        if status in ("active", "trialing"):
            if tier is None or expiry is None:
                return False
            user.subscription_tier = tier
            user.is_premium = True
            user.subscription_expires_at = expiry
        else:
            user.subscription_tier = tier
            user.is_premium = False
            if expiry is not None:
                user.subscription_expires_at = expiry
        return True

    return False
