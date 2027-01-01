"""RevenueCat webhook processing — mobile in-app purchases (17.14).

Sandbox-only until the owner activates live App Store/Play Store keys
(H.2, H.3): REVENUECAT_WEBHOOK_AUTHORIZATION empty means this rail is off.

Design mirrors stripe_service.py's shape (verify_webhook + apply_subscription_
event) so both rails read as the same pattern, but they are not behind a
shared Python interface — the actual shared contract is the User columns
both write (subscription_tier/status/expires_at/is_premium/provider) and
core/entitlements.user_meets_tier, which neither rail bypasses. Wrapping that
in an ABC would duplicate the contract, not add one, and risks the live,
tested Stripe path for no behavioral gain (see the migration's docstring).

Field names and the Authorization-header mechanism were verified
against RevenueCat's webhook docs. The dashboard Authorization header remains
mandatory. RevenueCat also supports optional HMAC-SHA256 signing:
X-RevenueCat-Webhook-Signature uses `t=<unix>,v1=<hex>` over the exact raw
body bytes prefixed by `<timestamp>.`. When
REVENUECAT_WEBHOOK_HMAC_SECRET is configured, this service requires the HMAC
header and enforces the configured timestamp tolerance (300 seconds by
default).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings
from app.models.user import User

logger = logging.getLogger("whetzy.revenuecat")

# Lifecycle events that mean "the entitlement is active, (re)apply it".
_ACTIVATING_EVENTS = frozenset(
    {"INITIAL_PURCHASE", "RENEWAL", "PRODUCT_CHANGE", "UNCANCELLATION", "SUBSCRIPTION_EXTENDED"}
)
# CANCELLATION turns off auto-renew but access continues until expiration_at_ms
# — handled by the same lapsed-subscription check user_meets_tier already does
# (39.31), so it only needs the status label, not an immediate downgrade.
_CANCELLING_EVENTS = frozenset({"CANCELLATION"})
# The entitlement is actually gone.
_EXPIRING_EVENTS = frozenset({"EXPIRATION"})


def _configured() -> bool:
    return bool(settings.REVENUECAT_WEBHOOK_AUTHORIZATION)


def _entitlement_to_tier() -> dict[str, str]:
    m: dict[str, str] = {}
    if settings.REVENUECAT_ENTITLEMENT_PLUS:
        m[settings.REVENUECAT_ENTITLEMENT_PLUS] = "plus"
    if settings.REVENUECAT_ENTITLEMENT_PRO:
        m[settings.REVENUECAT_ENTITLEMENT_PRO] = "pro"
    return m


def _verify_hmac_signature(
    payload: bytes,
    signature_header: str | None,
    *,
    now: float | None = None,
) -> None:
    """Verify RevenueCat's optional HMAC header over the exact request bytes.

    RevenueCat signs "<timestamp>.<raw_json_body>". If an HMAC secret is
    configured, every delivery must carry a valid, fresh signature. A
    signature header without a configured secret is also rejected so enabling
    signing in the provider dashboard cannot silently fall back to
    Authorization-only validation.
    """
    secret = settings.REVENUECAT_WEBHOOK_HMAC_SECRET
    if not secret:
        if signature_header:
            raise RuntimeError(
                "RevenueCat HMAC signature received but REVENUECAT_WEBHOOK_HMAC_SECRET is not configured"
            )
        return
    if not signature_header:
        raise ValueError("Missing X-RevenueCat-Webhook-Signature header")

    parts: dict[str, str] = {}
    for part in signature_header.split(","):
        key, separator, value = part.strip().partition("=")
        if not separator or key not in {"t", "v1"} or key in parts:
            if key in {"t", "v1"}:
                raise ValueError("Malformed X-RevenueCat-Webhook-Signature header")
            continue
        parts[key] = value.strip()

    raw_timestamp = parts.get("t", "")
    supplied_signature = parts.get("v1", "")
    if (
        not raw_timestamp.isascii()
        or not raw_timestamp.isdecimal()
        or len(raw_timestamp) > 12
    ):
        raise ValueError("Invalid RevenueCat HMAC timestamp")
    if len(supplied_signature) != 64 or any(
        character not in "0123456789abcdefABCDEF"
        for character in supplied_signature
    ):
        raise ValueError("Invalid RevenueCat HMAC signature")
    try:
        signature_bytes = bytes.fromhex(supplied_signature)
    except ValueError as exc:
        raise ValueError("Invalid RevenueCat HMAC signature") from exc
    if len(signature_bytes) != hashlib.sha256().digest_size:
        raise ValueError("Invalid RevenueCat HMAC signature")

    signed_payload = raw_timestamp.encode("ascii") + b"." + payload
    expected_signature = hmac.new(
        secret.encode("utf-8"),
        signed_payload,
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(expected_signature, signature_bytes):
        raise ValueError("Invalid RevenueCat HMAC signature")

    tolerance = settings.REVENUECAT_WEBHOOK_HMAC_TOLERANCE_SECONDS
    if tolerance < 0:
        raise RuntimeError("REVENUECAT_WEBHOOK_HMAC_TOLERANCE_SECONDS must be non-negative")
    current_time = time.time() if now is None else now
    if abs(current_time - int(raw_timestamp)) > tolerance:
        raise ValueError("RevenueCat HMAC timestamp outside tolerance")


def verify_webhook(
    payload: bytes,
    authorization_header: str | None,
    signature_header: str | None = None,
    *,
    now: float | None = None,
) -> dict[str, Any]:
    """Parse and authenticate a RevenueCat webhook request.

    The Authorization header is always required. HMAC is optional at first,
    but becomes mandatory for every delivery when its signing secret is set.
    The signature is verified against raw body bytes before JSON parsing.
    """
    if not _configured():
        raise RuntimeError("RevenueCat not configured: set REVENUECAT_WEBHOOK_AUTHORIZATION")
    if not authorization_header or not hmac.compare_digest(
        authorization_header, settings.REVENUECAT_WEBHOOK_AUTHORIZATION
    ):
        raise ValueError("Invalid Authorization header")
    _verify_hmac_signature(payload, signature_header, now=now)
    try:
        body = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON body") from exc
    if not isinstance(body, dict):
        raise ValueError("Invalid JSON envelope")  # noqa: TRY004
    event = body.get("event")
    if not isinstance(event, dict):
        # ValueError, not TypeError: this is untrusted request data, not a
        # Python type bug — the caller catches ValueError alongside the
        # JSON-decode failure above and maps both to one 400 response.
        raise ValueError("Missing 'event' object")  # noqa: TRY004
    return event


def resolve_user_id(event: dict[str, Any]) -> uuid.UUID | None:
    """RevenueCat's app_user_id is the Whetzy user id (set at SDK init on the
    client, `Purchases.configure(apiKey, appUserID: user.id)`) — no separate
    id mapping to store or look up, unlike Stripe's own customer_id."""
    raw = event.get("app_user_id")
    if not raw:
        return None
    try:
        return uuid.UUID(str(raw))
    except ValueError:
        return None


def subscription_expiration(
    event: dict[str, Any], *, now: datetime | None = None
) -> datetime | None:
    """Return a strictly future expiration for a recurring RevenueCat product."""
    raw = event.get("expiration_at_ms")
    # bool is an int subclass: do not interpret true/false as Unix milliseconds.
    if isinstance(raw, bool) or not isinstance(raw, int) or raw <= 0:
        return None
    try:
        expires = datetime.fromtimestamp(raw / 1000, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
    reference = now or datetime.now(UTC)
    return expires if expires > reference else None


def _other_rail_is_live(user: User) -> bool:
    """Protect an active or grandfathered entitlement owned outside RevenueCat."""
    if not user.is_premium or user.subscription_provider == "revenuecat":
        return False
    expires = user.subscription_expires_at
    if expires is None:
        # A None expiry may be an intentional manual/grandfathered grant.
        return True
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    return expires > datetime.now(UTC)


def subscription_event_review_reason(
    user: User, event: dict[str, Any]
) -> str | None:
    """Return a review reason when a RevenueCat event cannot safely change access."""
    event_type = event.get("type", "")
    if _other_rail_is_live(user):
        return "other_provider_entitlement_active"
    if event_type in _ACTIVATING_EVENTS:
        entitlement_ids = event.get("entitlement_ids")
        if not isinstance(entitlement_ids, list):
            return None
        tier_map = _entitlement_to_tier()
        recognized = any(
            isinstance(item, str) and item in tier_map for item in entitlement_ids
        )
        if not recognized:
            return None
        if subscription_expiration(event) is None:
            raw = event.get("expiration_at_ms")
            return "missing_or_invalid_expiration" if raw is None else "non_future_or_invalid_expiration"
    return None


def apply_subscription_event(user: User, event: dict[str, Any]) -> bool:
    """Apply a RevenueCat lifecycle event only when its ownership and expiry are valid."""
    event_type = event.get("type", "")
    if _other_rail_is_live(user):
        logger.warning(
            "revenuecat_%s ignored: another provider entitlement is active",
            str(event_type).lower() or "event",
        )
        return False

    if event_type in _ACTIVATING_EVENTS:
        entitlement_ids = event.get("entitlement_ids")
        if not isinstance(entitlement_ids, list):
            return False
        tier_map = _entitlement_to_tier()
        tier = next(
            (
                tier_map[item]
                for item in entitlement_ids
                if isinstance(item, str) and item in tier_map
            ),
            None,
        )
        if tier is None:
            return False
        expires = subscription_expiration(event)
        if expires is None:
            logger.error(
                "revenuecat_subscription_missing_valid_expiry",
            )
            return False
        user.subscription_tier = tier
        user.subscription_status = "active"
        user.subscription_provider = "revenuecat"
        user.is_premium = True
        user.subscription_expires_at = expires
        return True

    if event_type in _CANCELLING_EVENTS:
        if user.subscription_provider != "revenuecat":
            return False
        user.subscription_status = "canceled"
        # Cancellation stops renewal; the existing paid expiry still controls access.
        return True

    if event_type in _EXPIRING_EVENTS:
        if user.subscription_provider != "revenuecat":
            return False
        now = datetime.now(UTC)
        user.subscription_status = "expired"
        user.is_premium = False
        current_expiry = user.subscription_expires_at
        if current_expiry is None:
            user.subscription_expires_at = now
        else:
            if current_expiry.tzinfo is None:
                current_expiry = current_expiry.replace(tzinfo=UTC)
            user.subscription_expires_at = min(current_expiry, now)
        return True

    # TRANSFER and unknown events do not change entitlement until the owner
    # decides the account-ownership contract.
    return False
