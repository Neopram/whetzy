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
    if price_id not in _price_map():
        # Never let an authenticated client choose an arbitrary Stripe Price.
        # Only the catalog prices explicitly configured by the Owner are valid.
        raise ValueError("Unrecognized Stripe price ID")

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
        subscription_data={"metadata": {"user_id": str(user.id)}},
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


def other_rail_is_live(user: User) -> bool:
    """Return True when a different provider currently owns active entitlement.

    Stripe is a legacy fallback for this deployment. It must not replace a
    still-live Paddle or RevenueCat subscription; expired/ended plans do not
    block an otherwise legitimate transition.
    """
    if user.subscription_provider in (None, "stripe") or not user.is_premium:
        return False
    expires = user.subscription_expires_at
    if expires is None:
        return True
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    return expires > datetime.now(UTC)


def apply_subscription_event(user: User, event: dict[str, Any]) -> bool:
    """Apply a Stripe webhook only when it belongs to a configured Whetzy plan."""
    event_type: str = event["type"]
    data_object: dict[str, Any] = event["data"]["object"]

    if event_type == "checkout.session.completed":
        sub_id: str = data_object.get("subscription", "")
        if not sub_id:
            return False
        stripe.api_key = settings.STRIPE_SECRET_KEY
        sub = stripe.Subscription.retrieve(sub_id)
        return _set_subscription(user, sub.to_dict())

    if event_type in ("customer.subscription.updated", "customer.subscription.created"):
        return _set_subscription(user, data_object)

    if event_type == "customer.subscription.deleted":
        deleted_subscription_id = data_object.get("id")
        if not isinstance(deleted_subscription_id, str) or not deleted_subscription_id:
            return False
        if user.stripe_subscription_id not in (None, deleted_subscription_id):
            # A deleted old subscription must never cancel the current one.
            return False
        user.subscription_status = "canceled"
        user.is_premium = False
        user.stripe_subscription_id = deleted_subscription_id
        user.subscription_provider = "stripe"
        return True

    return False


def _set_subscription(user: User, sub: dict[str, Any]) -> bool:
    tier_map = _price_map()
    items = sub.get("items", {}).get("data", [])
    first_item = items[0] if items and isinstance(items[0], dict) else {}
    price_data = first_item.get("price") if isinstance(first_item, dict) else None
    price_id = price_data.get("id") if isinstance(price_data, dict) else None
    tier = tier_map.get(str(price_id or ""))
    if tier is None:
        # Never grant a premium flag for an unknown/unconfigured Stripe price.
        return False

    sub_id = sub.get("id")
    sub_status = sub.get("status")
    if not isinstance(sub_id, str) or not sub_id or not isinstance(sub_status, str):
        return False

    user.stripe_subscription_id = sub_id
    user.subscription_status = sub_status
    user.subscription_provider = "stripe"
    user.subscription_tier = tier
    user.is_premium = sub_status in ("active", "trialing")

    # current_period_end is a Unix timestamp
    period_end = sub.get("current_period_end")
    if period_end:
        user.subscription_expires_at = datetime.fromtimestamp(int(period_end), tz=UTC)
    return True
