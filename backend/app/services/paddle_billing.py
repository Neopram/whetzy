"""Paddle Billing — pago web (H.29; el dueño descartó Stripe el 2026-10-01).

Misma forma que `revenuecat_service.py` y `stripe_service.py`: verificar el
webhook y aplicar el evento sobre las columnas de derecho de acceso que comparten
los tres raíles (`subscription_tier/status/expires_at/provider`, `is_premium`) y
que lee `core/entitlements.user_meets_tier`.

Formato verificado contra la documentación oficial (2026-10-01):
- Firma: cabecera `Paddle-Signature: ts=<unix>;h1=<hex>`, HMAC-SHA256 de
  `"<ts>:<cuerpo crudo>"` con la clave secreta del destino de notificaciones
  (`pdl_ntfset_...`, Developer tools > Notifications), tolerancia de 5 s
  (developer.paddle.com/webhooks/signature-verification).
- Eventos: `{event_id, event_type, occurred_at, notification_id, data}`; la
  suscripción trae `id` (`sub_`), `status`, `items[].price.id`,
  `current_billing_period.{starts_at,ends_at}`, `scheduled_change`,
  `custom_data`, `canceled_at`; la transacción, `id` (`txn_`), `status`,
  `subscription_id`, `custom_data`, `items[].price.id`.
- Cancelar: `POST /subscriptions/{id}/cancel` con `effective_from`
  (`next_billing_period` | `immediately`); base `sandbox-api.paddle.com` o
  `api.paddle.com`.

El alumno se identifica por `custom_data.user_id`, que el checkout de la web
manda al abrir Paddle.js; la certificación, además, por `custom_data.track_id`.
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

import httpx

from app.core.config import settings
from app.models.user import User

logger = logging.getLogger("whetzy")

# Estados de Paddle con acceso vigente.
_LIVE_STATUSES = frozenset({"active", "trialing"})


def configured() -> bool:
    return bool(settings.PADDLE_WEBHOOK_SECRET)


def api_base() -> str:
    if settings.PADDLE_ENVIRONMENT == "production":
        return "https://api.paddle.com"
    return "https://sandbox-api.paddle.com"


def _parse_signature(header: str) -> tuple[str, list[str]]:
    ts = ""
    h1: list[str] = []
    for part in header.split(";"):
        key, _, value = part.strip().partition("=")
        if key == "ts":
            ts = value
        elif key == "h1" and value:
            h1.append(value)
    if not ts or not h1:
        raise ValueError("Malformed Paddle-Signature header")
    return ts, h1


def verify_webhook(
    payload: bytes, signature_header: str | None, now: float | None = None
) -> dict[str, Any]:
    """Autentica y parsea un webhook de Paddle.

    `RuntimeError` si el raíl no está configurado; `ValueError` si falta la
    firma, no cuadra, es más vieja que la tolerancia o el cuerpo no es JSON.
    """
    if not configured():
        raise RuntimeError("Paddle not configured: set PADDLE_WEBHOOK_SECRET")
    if not signature_header:
        raise ValueError("Missing Paddle-Signature header")
    ts, candidates = _parse_signature(signature_header)
    try:
        ts_int = int(ts)
    except ValueError as exc:
        raise ValueError("Non-numeric Paddle-Signature timestamp") from exc
    now = time.time() if now is None else now
    if abs(now - ts_int) > settings.PADDLE_WEBHOOK_TOLERANCE_SECONDS:
        raise ValueError("Paddle-Signature timestamp outside tolerance")
    expected = hmac.new(
        settings.PADDLE_WEBHOOK_SECRET.encode(),
        f"{ts}:".encode() + payload,
        hashlib.sha256,
    ).hexdigest()
    # Durante una rotación de clave Paddle puede mandar varias `h1`.
    if not any(hmac.compare_digest(expected, c) for c in candidates):
        raise ValueError("Invalid Paddle-Signature")
    try:
        event = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON body") from exc
    if not isinstance(event, dict) or not isinstance(event.get("data"), dict):
        raise ValueError("Missing 'data' object")  # noqa: TRY004 — dato no confiable, no error de tipos
    return event


def resolve_user_id(data: dict[str, Any]) -> uuid.UUID | None:
    custom = data.get("custom_data") or {}
    raw = custom.get("user_id") if isinstance(custom, dict) else None
    if not raw:
        return None
    try:
        return uuid.UUID(str(raw))
    except ValueError:
        return None


def price_ids(data: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for item in data.get("items") or []:
        price = item.get("price") if isinstance(item, dict) else None
        if isinstance(price, dict) and price.get("id"):
            ids.append(str(price["id"]))
    return ids


def _price_to_tier() -> dict[str, str]:
    m: dict[str, str] = {}
    if settings.PADDLE_PRICE_PLUS:
        m[settings.PADDLE_PRICE_PLUS] = "plus"
    if settings.PADDLE_PRICE_PRO:
        m[settings.PADDLE_PRICE_PRO] = "pro"
    # 40.9: el id anual da el mismo derecho de acceso que el mensual — el
    # periodo lo lleva Paddle (`current_billing_period`), no esta tabla.
    if settings.PADDLE_PRICE_PLUS_ANNUAL:
        m[settings.PADDLE_PRICE_PLUS_ANNUAL] = "plus"
    if settings.PADDLE_PRICE_PRO_ANNUAL:
        m[settings.PADDLE_PRICE_PRO_ANNUAL] = "pro"
    return m


def parse_ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def revoke_refunded_subscription(user: User) -> bool:
    """Retira el plan de un usuario cuyo cobro de suscripción se reembolsó entero (D-10).

    Devuelve False si ya no tenía plan (un reembolso repetido no cambia nada).
    """
    if not user.is_premium and user.subscription_status == "canceled":
        return False
    user.is_premium = False
    user.subscription_status = "canceled"
    user.subscription_expires_at = datetime.now(UTC)
    return True


def subscription_expiration(data: dict[str, Any], *, now: datetime | None = None) -> datetime | None:
    """Return a strictly future end for one of our recurring Paddle plans."""
    period = data.get("current_billing_period")
    raw_period_end = period.get("ends_at") if isinstance(period, dict) else None
    period_end = parse_ts(raw_period_end)
    reference = now or datetime.now(UTC)
    return period_end if period_end is not None and period_end > reference else None


def subscription_expiry_review_reason(
    data: dict[str, Any], *, now: datetime | None = None
) -> str | None:
    """Explain why a recurring live event cannot safely grant entitlement."""
    status = str(data.get("status") or "")
    if status not in _LIVE_STATUSES:
        return None
    known_prices = _price_to_tier()
    if not any(price_id in known_prices for price_id in price_ids(data)):
        return None
    period = data.get("current_billing_period")
    raw_period_end = period.get("ends_at") if isinstance(period, dict) else None
    expiry = subscription_expiration(data, now=now)
    if expiry is not None:
        return None
    if raw_period_end is None or raw_period_end == "":
        return "missing_subscription_period_end"
    return "invalid_or_non_future_subscription_period_end"


def subscription_event_review_reason(
    user: User, event_type: str, data: dict[str, Any], *, now: datetime | None = None
) -> str | None:
    """Return a durable manual-review reason instead of silently granting access."""
    status = str(data.get("status") or "")
    reference = now or datetime.now(UTC)
    if status in _LIVE_STATUSES:
        expiry_reason = subscription_expiry_review_reason(data, now=reference)
        if expiry_reason:
            return expiry_reason
        incoming_id = data.get("id")
        current_expiry = user.subscription_expires_at
        if current_expiry is not None and current_expiry.tzinfo is None:
            current_expiry = current_expiry.replace(tzinfo=UTC)
        current_live = (
            user.is_premium
            and (
                current_expiry is None
                or current_expiry > reference
            )
        )
        if current_live and user.subscription_provider != "paddle":
            return "other_provider_entitlement_active"
        if (
            current_live
            and user.subscription_provider == "paddle"
            and user.paddle_subscription_id not in (None, incoming_id)
            and event_type != "subscription.created"
        ):
            # A signed creation event may represent a new purchase replacing an
            # older Paddle subscription. The webhook receiver serializes by user
            # and checks the account-wide processed-event watermark before
            # allowing this takeover; updates for a different id remain review-only.
            return "different_paddle_subscription_active"
    elif status == "past_due":
        current_expiry = user.subscription_expires_at
        if current_expiry is not None and current_expiry.tzinfo is None:
            current_expiry = current_expiry.replace(tzinfo=UTC)
        if (
            user.subscription_provider != "paddle"
            or user.paddle_subscription_id != data.get("id")
            or not user.is_premium
            or current_expiry is None
            or current_expiry <= reference
        ):
            return "past_due_without_current_paid_entitlement"
    return None


def apply_subscription_event(user: User, event_type: str, data: dict[str, Any]) -> bool:
    """Apply a Paddle lifecycle event without creating unbounded entitlements."""
    status = str(data.get("status") or "")
    raw_subscription_id = data.get("id")
    if not isinstance(raw_subscription_id, str) or not raw_subscription_id.strip():
        return False
    subscription_id = raw_subscription_id.strip()
    now = datetime.now(UTC)
    is_ending = event_type == "subscription.canceled" or status in ("canceled", "paused")

    if is_ending:
        # A terminal event only controls the subscription currently recorded for
        # Paddle. It must not claim ownership of a free/other-provider account.
        if (
            user.subscription_provider != "paddle"
            or user.paddle_subscription_id != subscription_id
        ):
            logger.info(
                "paddle_%s ignored: sub=%s is not current (current=%s, provider=%s, user=%s)",
                event_type or status,
                subscription_id,
                user.paddle_subscription_id,
                user.subscription_provider,
                user.id,
            )
            return False
        if event_type == "subscription.canceled" or status == "canceled":
            canceled_at = parse_ts(data.get("canceled_at")) or now
            user.subscription_status = "canceled"
            user.is_premium = False
            user.subscription_expires_at = min(canceled_at, now)
            return True
        user.subscription_status = "paused"
        user.is_premium = False
        user.subscription_expires_at = now
        return True

    tier_map = _price_to_tier()
    tier = next((tier_map[p] for p in price_ids(data) if p in tier_map), None)
    if tier is None:
        return False

    review_reason = subscription_event_review_reason(user, event_type, data, now=now)
    if review_reason is not None:
        logger.warning(
            "paddle_subscription_event_requires_review user=%s sub=%s reason=%s",
            user.id,
            subscription_id,
            review_reason,
        )
        return False

    if status == "past_due":
        # A dunning/retry event may preserve an existing paid period, but can
        # never create a new entitlement or turn a missing expiry into forever.
        current_expiry = user.subscription_expires_at
        if current_expiry is not None and current_expiry.tzinfo is None:
            current_expiry = current_expiry.replace(tzinfo=UTC)
        if (
            user.subscription_provider != "paddle"
            or user.paddle_subscription_id != subscription_id
            or not user.is_premium
            or current_expiry is None
            or current_expiry <= now
        ):
            return False
        user.subscription_status = "past_due"
        return True

    if status not in _LIVE_STATUSES:
        return False
    if subscription_expiry_review_reason(data, now=now) is not None:
        logger.error(
            "paddle_subscription_missing_valid_period_end user=%s sub=%s",
            user.id,
            subscription_id,
        )
        return False

    period_end = subscription_expiration(data, now=now)
    if period_end is None:
        return False

    user.subscription_provider = "paddle"
    user.paddle_subscription_id = subscription_id
    user.subscription_tier = tier
    user.is_premium = True
    user.subscription_expires_at = period_end
    scheduled = data.get("scheduled_change") or {}
    if isinstance(scheduled, dict) and scheduled.get("action") == "cancel":
        user.subscription_status = "canceled"
    else:
        user.subscription_status = status
    return True


def record_withdrawal_waiver(user: User, data: dict[str, Any]) -> None:
    """Guarda cuándo aceptó el alumno la renuncia al desistimiento (art. 16.m).

    La página `/checkout` no abre el pago sin esa casilla y la manda como
    `custom_data.eu_withdrawal_waiver = "accepted"`. Se guarda la primera vez,
    igual que hacía el checkout de Stripe.
    """
    custom = data.get("custom_data") or {}
    if not isinstance(custom, dict) or custom.get("eu_withdrawal_waiver") != "accepted":
        return
    if user.eu_withdrawal_waiver_at is None:
        user.eu_withdrawal_waiver_at = datetime.now(UTC)


def certification_purchase(data: dict[str, Any]) -> tuple[uuid.UUID, str, str] | None:
    """Si la transacción completada es la certificación, (user_id, track_id, txn_id)."""
    if not settings.PADDLE_PRICE_CERTIFICATION:
        return None
    if settings.PADDLE_PRICE_CERTIFICATION not in price_ids(data):
        return None
    user_id = resolve_user_id(data)
    custom = data.get("custom_data") or {}
    track_id = custom.get("track_id") if isinstance(custom, dict) else None
    txn_id = data.get("id")
    if user_id is None or not track_id or not txn_id:
        return None
    return user_id, str(track_id), str(txn_id)


async def cancel_subscription(subscription_id: str, *, immediately: bool = False) -> bool:
    """Cancela una suscripción en Paddle. Devuelve True si Paddle la aceptó.

    Sin `PADDLE_API_KEY` no hace nada (y lo dice en el log): borrar una cuenta
    no puede fallar porque el raíl de pago no esté dado de alta.
    """
    if not settings.PADDLE_API_KEY:
        logger.warning("paddle_cancel_skipped no PADDLE_API_KEY sub=%s", subscription_id)
        return False
    effective = "immediately" if immediately else "next_billing_period"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                f"{api_base()}/subscriptions/{subscription_id}/cancel",
                headers={"Authorization": f"Bearer {settings.PADDLE_API_KEY}"},
                json={"effective_from": effective},
            )
    except httpx.HTTPError:
        logger.exception("paddle_cancel_failed sub=%s", subscription_id)
        return False
    if resp.status_code >= 400:
        logger.error(
            "paddle_cancel_rejected sub=%s status=%s body=%s",
            subscription_id, resp.status_code, resp.text[:300],
        )
        return False
    return True


def public_config() -> dict[str, Any]:
    """Lo que la web necesita para abrir Paddle.js. Nada de esto es secreto.

    Los precios `_annual` (40.9) solo salen con `ANNUAL_PLAN_ENABLED=true` —
    el precio y el reembolso son decisión del dueño (ADR-41); con el flag
    apagado el frontend no ofrece la opción aunque el id ya esté puesto.

    La certificación, igual con `CERTIFICATION_PAYWALL`: apagado, el examen
    es gratis (certification.py) y cobrarlo no tendría sentido; sin precio,
    la pantalla de pago dice «no disponible» (auditoría de pantallas, 2026-10-15).
    """
    enabled = bool(settings.PADDLE_CLIENT_TOKEN and (settings.PADDLE_PRICE_PLUS or settings.PADDLE_PRICE_PRO))
    annual = settings.ANNUAL_PLAN_ENABLED
    certification = settings.CERTIFICATION_PAYWALL
    return {
        "enabled": enabled,
        "environment": "production" if settings.PADDLE_ENVIRONMENT == "production" else "sandbox",
        "client_token": settings.PADDLE_CLIENT_TOKEN or None,
        "prices": {
            "plus": settings.PADDLE_PRICE_PLUS or None,
            "pro": settings.PADDLE_PRICE_PRO or None,
            "certification": (settings.PADDLE_PRICE_CERTIFICATION or None) if certification else None,
            "plus_annual": (settings.PADDLE_PRICE_PLUS_ANNUAL or None) if annual else None,
            "pro_annual": (settings.PADDLE_PRICE_PRO_ANNUAL or None) if annual else None,
        },
    }
