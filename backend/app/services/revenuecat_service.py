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

Field names and the Authorization-header auth mechanism verified live against
https://www.revenuecat.com/docs/integrations/webhooks and
https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields
(2026-09-27) — RevenueCat also offers an *optional* HMAC-SHA256 signature
(X-RevenueCat-Webhook-Signature); this only implements the Authorization
header, the one always-available mechanism ("the only option for security
for the Webhooks tool" per RevenueCat's own docs at the time of writing).
"""

from __future__ import annotations

import hmac
import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings
from app.models.user import User

logger = logging.getLogger("whetzy.revenuecat")

# Lifecycle events that mean "the entitlement is active, (re)apply it".
_ACTIVATING_EVENTS = frozenset(
    {
        "INITIAL_PURCHASE",
        "RENEWAL",
        "PRODUCT_CHANGE",
        "UNCANCELLATION",
        "SUBSCRIPTION_EXTENDED",
        "REFUND_REVERSED",
    }
)
# A normal cancellation only turns off renewal; access remains through the
# already-paid period. CUSTOMER_SUPPORT is different: RevenueCat defines it
# as a refund of the latest period, so the refunded entitlement is removed.
# BILLING_ERROR is recorded as past_due; expiry still governs access.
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


def verify_webhook(payload: bytes, authorization_header: str | None) -> dict[str, Any]:
    """Parse and authenticate a RevenueCat webhook request.

    Raises ``RuntimeError`` if the rail isn't configured (mirrors
    stripe_service.verify_webhook's own RuntimeError for the same case).
    Raises ``ValueError`` on a missing/wrong Authorization header or
    unparseable body — callers map both to 4xx, same as the Stripe endpoint.
    """
    if not _configured():
        raise RuntimeError("RevenueCat not configured: set REVENUECAT_WEBHOOK_AUTHORIZATION")
    if not authorization_header or not hmac.compare_digest(
        authorization_header, settings.REVENUECAT_WEBHOOK_AUTHORIZATION
    ):
        raise ValueError("Invalid Authorization header")
    try:
        body = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON body") from exc
    event = body.get("event")
    if not isinstance(event, dict):
        # ValueError, not TypeError: this is untrusted request data, not a
        # Python type bug — the caller catches ValueError alongside the
        # JSON-decode failure above and maps both to one 400 response.
        raise ValueError("Missing 'event' object")  # noqa: TRY004
    return event


def resolve_user_ids(event: dict[str, Any]) -> list[uuid.UUID]:
    """Resolve RevenueCat identity across the current ID, original ID and aliases.

    RevenueCat documents all three identity fields; after an alias/transfer the
    last-seen app_user_id need not be the original Whetzy UUID.
    """
    raw_aliases = event.get("aliases")
    candidates = [event.get("app_user_id"), event.get("original_app_user_id")]
    if isinstance(raw_aliases, list):
        candidates.extend(raw_aliases)
    resolved: list[uuid.UUID] = []
    for raw in candidates:
        if not isinstance(raw, str) or not raw.strip():
            continue
        try:
            candidate = uuid.UUID(raw.strip())
        except ValueError:
            continue
        if candidate not in resolved:
            resolved.append(candidate)
    return resolved


def resolve_user_id(event: dict[str, Any]) -> uuid.UUID | None:
    """Compatibility helper: return the first UUID-shaped RevenueCat identity."""
    candidates = resolve_user_ids(event)
    return candidates[0] if candidates else None


def other_rail_is_live(user: User) -> bool:
    """¿Paga hoy este usuario por otro raíl (Paddle, Stripe)?

    Cada raíl solo gobierna lo suyo. Antes ningún manejador miraba
    `subscription_provider`: una caducidad de RevenueCat le quitaba el acceso a
    quien paga por Paddle, y una compra móvil le cambiaba el proveedor a quien
    ya tenía Paddle activo (P0-D, 2026-11-01). Un plan del otro raíl ya vencido
    no bloquea: la compra móvil es legítima."""
    if user.subscription_provider in (None, "revenuecat") or not user.is_premium:
        return False
    expires = user.subscription_expires_at
    if expires is not None:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        if expires < datetime.now(UTC):
            return False
    return True


def subscription_expiration(event: dict[str, Any]) -> datetime | None:
    """Return a valid future expiry for a recurring Whetzy subscription event.

    The entitlement resolver intentionally treats ``None`` as unbounded for
    grandfathered/manual accounts. A provider event for one of our recurring
    Pro/Pro Max plans must therefore supply a valid future expiration.
    """
    raw = event.get("expiration_at_ms")
    if isinstance(raw, bool) or not isinstance(raw, int) or raw <= 0:
        return None
    try:
        expires = datetime.fromtimestamp(raw / 1000, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None
    return expires if expires > datetime.now(UTC) else None

def apply_subscription_event(user: User, event: dict[str, Any]) -> bool:
    """Update *user* subscription state from a RevenueCat webhook event (in-place).

    Devuelve False si el evento se ignoró porque el usuario paga por otro raíl."""
    event_type: str = event.get("type", "")
    if other_rail_is_live(user):
        logger.warning(
            "revenuecat_%s ignorado: user=%s paga por %s (no se pisa)",
            event_type.lower() or "evento", user.id, user.subscription_provider,
        )
        return False

    if event_type in _ACTIVATING_EVENTS:
        entitlement_ids: list[str] = event.get("entitlement_ids") or []
        tier_map = _entitlement_to_tier()
        tier = next((tier_map[e] for e in entitlement_ids if e in tier_map), None)
        if tier is None:
            return False  # entitlement we don't sell/recognize — leave the user alone
        expires = subscription_expiration(event)
        if expires is None:
            logger.error(
                "revenuecat_subscription_missing_valid_expiry user=%s event=%s",
                user.id,
                event.get("id"),
            )
            return False
        user.subscription_tier = tier
        user.subscription_status = "active"
        user.subscription_provider = "revenuecat"
        user.is_premium = True
        user.subscription_expires_at = expires

    elif event_type in _CANCELLING_EVENTS:
        cancel_reason = event.get("cancel_reason")
        if cancel_reason == "CUSTOMER_SUPPORT":
            # RevenueCat uses this reason for a refund of the latest period.
            # A refund does not necessarily disable auto-renewal, but the
            # refunded period must not keep granting access. A later
            # REFUND_REVERSED or RENEWAL event may reinstate a valid entitlement.
            user.subscription_status = "refunded"
            user.is_premium = False
            user.subscription_expires_at = datetime.now(UTC)
            logger.warning(
                "revenuecat_subscription_period_refunded user=%s event=%s",
                user.id,
                event.get("id"),
            )
        elif cancel_reason == "BILLING_ERROR":
            # A failed renewal is not an expiration; access remains bounded by
            # the last known subscription/grace-period expiration.
            user.subscription_status = "past_due"
        else:
            # UNSUBSCRIBE and other cancellation reasons turn off renewal;
            # already-paid access continues until subscription_expires_at.
            user.subscription_status = "canceled"

    elif event_type in _EXPIRING_EVENTS:
        user.subscription_status = "expired"
        user.is_premium = False
    return True
