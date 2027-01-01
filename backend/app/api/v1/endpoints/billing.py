"""Billing endpoints: Stripe checkout + webhook + subscription status (7.2, 21.4)."""

from __future__ import annotations

import hashlib
import hmac
import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.security import get_current_user
from app.models.payment_provider_event import BillingProviderEvent
from app.models.user import User
from app.services import analytics, paddle_billing, revenuecat_service, stripe_service

logger = logging.getLogger(__name__)
router = APIRouter()


class CheckoutRequest(BaseModel):
    price_id: str  # Stripe price ID, e.g. settings.STRIPE_PRICE_PLUS
    eu_withdrawal_waiver: bool = False


class CheckoutResponse(BaseModel):
    checkout_url: str


class SubscriptionResponse(BaseModel):
    is_premium: bool
    subscription_status: str | None
    subscription_tier: str | None
    subscription_provider: str | None  # "stripe" | "revenuecat" | "paddle" | None (17.14, H.29)
    stripe_customer_id: str | None
    stripe_subscription_id: str | None


@router.get("/paddle/config", status_code=status.HTTP_200_OK)
async def paddle_config() -> dict[str, Any]:
    """Lo que necesita la web para abrir el checkout de Paddle.js (H.29).

    Público a propósito: el token de cliente y los ids de precio están hechos
    para ir en el navegador. `enabled` es False hasta que el dueño los configure.
    """
    return paddle_billing.public_config()


@router.post("/paddle/cancel", status_code=status.HTTP_200_OK)
async def paddle_cancel(user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Cancela la suscripción de Paddle al final del periodo pagado (H.29).

    Lo que prometen los Términos: cancelar en cualquier momento y conservar el
    acceso hasta el final del periodo facturado. Aquí solo se pide a Paddle; el
    estado lo escribe el webhook (`subscription.updated` con
    `scheduled_change.action = "cancel"`), igual que si se cancelara desde Paddle.
    """
    if user.subscription_provider != "paddle" or not user.paddle_subscription_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="no_paddle_subscription")
    if not await paddle_billing.cancel_subscription(user.paddle_subscription_id):
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="paddle_cancel_failed")
    return {"cancel_requested": True, "access_until": user.subscription_expires_at}


@router.post("/checkout", response_model=CheckoutResponse, status_code=status.HTTP_200_OK)
async def create_checkout(
    body: CheckoutRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> CheckoutResponse:
    """Create a Stripe checkout session and return the hosted checkout URL."""
    if body.eu_withdrawal_waiver:
        user.eu_withdrawal_waiver_at = datetime.now(UTC)

    try:
        url = stripe_service.create_checkout_session(user, body.price_id)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:  # stripe.error.*
        logger.error("Stripe checkout failed: error_type=%s", type(exc).__name__)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Stripe error") from exc

    await db.commit()
    await db.refresh(user)
    return CheckoutResponse(checkout_url=url)


@router.post("/webhook", status_code=status.HTTP_200_OK)
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    stripe_signature: str | None = Header(None, alias="stripe-signature"),
) -> dict[str, Any]:
    """Process signed Stripe subscription events with deduplication and ordering."""
    payload = await request.body()
    if not stripe_signature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Stripe-Signature header")
    try:
        event = stripe_service.verify_webhook(payload, stripe_signature)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        logger.warning("Stripe webhook signature invalid")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature") from exc

    event_type = event.get("type")
    raw_event_id = event.get("id")
    raw_created = event.get("created")
    data = event.get("data")
    data_obj = data.get("object") if isinstance(data, dict) else None
    if (
        not isinstance(event_type, str)
        or not event_type.strip()
        or not isinstance(raw_event_id, str)
        or not raw_event_id.strip()
        or len(raw_event_id) > 100
        or isinstance(raw_created, bool)
        or not isinstance(raw_created, int)
        or raw_created <= 0
        or not isinstance(data_obj, dict)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Stripe subscription event envelope",
        )

    if event_type not in {
        "checkout.session.completed",
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    }:
        # Stripe may send other enabled account events. A valid signed event
        # outside this billing contract must be acknowledged, not retried.
        return {"received": True}

    event_type = event_type.strip()
    event_id = raw_event_id.strip()
    occurred_at = datetime.fromtimestamp(raw_created, tz=UTC)
    raw_customer_id = data_obj.get("customer")
    customer_id = raw_customer_id.strip() if isinstance(raw_customer_id, str) else None
    raw_subscription_id = (
        data_obj.get("subscription")
        if event_type == "checkout.session.completed"
        else data_obj.get("id")
    )
    entity_ref = None
    if (
        isinstance(raw_subscription_id, str)
        and raw_subscription_id.strip()
        and len(raw_subscription_id) <= 512
    ):
        entity_ref = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            raw_subscription_id.strip().encode("utf-8", errors="replace"),
            hashlib.sha256,
        ).hexdigest()[:32]

    user = None
    if customer_id:
        user = await db.scalar(
            select(User)
            .where(User.stripe_customer_id == customer_id)
            .with_for_update()
        )

    duplicate = await db.scalar(
        select(BillingProviderEvent.id).where(
            BillingProviderEvent.provider == "stripe",
            BillingProviderEvent.event_id == event_id,
        )
    )
    if duplicate is not None:
        return {"received": True}

    final_status = "received"
    review_reason: str | None = None
    subscription: dict[str, Any] | None = None
    should_apply = False

    if user is None:
        final_status = "ignored_unresolved"
        review_reason = "user_not_resolved"
    elif entity_ref is None:
        final_status = "manual_review"
        review_reason = "subscription_identity_missing"
    else:
        latest = await db.scalar(
            select(func.max(BillingProviderEvent.occurred_at)).where(
                BillingProviderEvent.provider == "stripe",
                BillingProviderEvent.user_id == user.id,
                BillingProviderEvent.entity_id == entity_ref,
                BillingProviderEvent.status == "processed",
            )
        )
        if latest is not None:
            if latest.tzinfo is None:
                latest = latest.replace(tzinfo=UTC)
            if occurred_at < latest:
                final_status = "ignored_stale"
                review_reason = "older_event_timestamp"

        if final_status == "received":
            try:
                subscription = stripe_service.subscription_payload(event)
            except Exception as exc:  # noqa: BLE001 - Stripe SDK/transport failure must roll back so Stripe retries
                # Do not persist a dedupe row when Stripe's subscription API
                # is unavailable; returning 5xx lets Stripe retry delivery.
                await db.rollback()
                logger.error(
                    "Could not resolve Stripe subscription: error_type=%s",
                    type(exc).__name__,
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Stripe subscription could not be resolved",
                )

            review_reason = stripe_service.subscription_event_review_reason(
                user, event_type, subscription
            )
            if review_reason:
                final_status = "manual_review"
            else:
                should_apply = True

    row = BillingProviderEvent(
        provider="stripe",
        event_id=event_id,
        event_type=event_type,
        user_id=user.id if user is not None else None,
        entity_id=entity_ref,
        occurred_at=occurred_at,
        status=final_status,
        review_reason=review_reason,
    )
    db.add(row)
    try:
        await db.flush()
    except IntegrityError:
        # A concurrent delivery with the same provider event id won the race.
        await db.rollback()
        return {"received": True}

    if should_apply and user is not None and subscription is not None:
        was_premium = user.is_premium
        applied = stripe_service.apply_subscription_event(user, event, subscription)
        if applied:
            row.status = "processed"
            row.review_reason = None
            if user.is_premium and not was_premium:
                await analytics.track(db, "subscription_started", user_id=user.id)
        else:
            row.status = "ignored_policy"
            row.review_reason = "event_not_applicable"

    await db.commit()
    return {"received": True}


@router.post("/revenuecat/webhook", status_code=status.HTTP_200_OK)
async def revenuecat_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    authorization: str | None = Header(None),
) -> dict[str, Any]:
    """Receive RevenueCat events with deduplication and a privacy-minimal ledger.

    TRANSFER is deliberately recorded for manual review; it never grants or
    revokes access automatically until subscription ownership is decided.
    """
    payload = await request.body()
    try:
        event = revenuecat_service.verify_webhook(
            payload,
            authorization,
            request.headers.get("X-RevenueCat-Webhook-Signature"),
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        logger.warning("RevenueCat webhook rejected: invalid authorization or HMAC signature")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    event_type = event.get("type")
    raw_event_id = event.get("id")
    raw_timestamp = event.get("event_timestamp_ms")
    if (
        not isinstance(event_type, str)
        or not event_type.strip()
        or len(event_type) > 64
        or not isinstance(raw_event_id, str)
        or not raw_event_id.strip()
        or len(raw_event_id) > 100
        or isinstance(raw_timestamp, bool)
        or not isinstance(raw_timestamp, int)
        or raw_timestamp <= 0
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RevenueCat event envelope",
        )
    try:
        occurred_at = datetime.fromtimestamp(raw_timestamp / 1000, tz=UTC)
    except (OverflowError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RevenueCat event timestamp",
        ) from exc

    event_type = event_type.strip()
    event_id = raw_event_id.strip()
    user_id = revenuecat_service.resolve_user_id(event)
    user = None
    if user_id is not None:
        user = await db.scalar(
            select(User).where(User.id == user_id).with_for_update()
        )

    external_id = event.get("original_transaction_id") or event.get("transaction_id")
    entity_ref = None
    if isinstance(external_id, str) and external_id:
        entity_ref = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            external_id.encode("utf-8", errors="replace"),
            hashlib.sha256,
        ).hexdigest()[:32]

    duplicate = await db.scalar(
        select(BillingProviderEvent.id).where(
            BillingProviderEvent.provider == "revenuecat",
            BillingProviderEvent.event_id == event_id,
        )
    )
    if duplicate is not None:
        return {"received": True}

    final_status = "received"
    review_reason: str | None = None
    should_apply = False
    if event_type == "TRANSFER":
        # Neither source nor destination aliases are persisted or inferred here.
        final_status = "manual_review"
        review_reason = "transfer_owner_decision_required"
    elif (
        event_type == "CANCELLATION" and event.get("cancel_reason") == "BILLING_ERROR"
    ):
        # A failed renewal attempt is not an entitlement expiration. Preserve
        # current access until RevenueCat sends EXPIRATION after any grace period.
        final_status = "ignored_unsupported"
        review_reason = "billing_error_wait_for_expiration"
    elif event_type == "REFUND" or (
        event_type == "CANCELLATION" and event.get("cancel_reason") == "CUSTOMER_SUPPORT"
    ) or (
        event_type == "EXPIRATION" and event.get("expiration_reason") == "CUSTOMER_SUPPORT"
    ):
        # RevenueCat reports subscription refunds as CANCELLATION with
        # cancel_reason=CUSTOMER_SUPPORT; EXPIRATION may also report that reason.
        # Refund ownership and paid-through access remain an Owner decision;
        # retain evidence without silently granting or revoking access.
        final_status = "manual_review"
        review_reason = "refund_owner_decision_required"
    elif user is None:
        final_status = "ignored_unresolved"
        review_reason = "user_not_resolved"
    else:
        # A user has one active entitlement slot in Whetzy. While a RevenueCat
        # entitlement is live, only events tied to the same pseudonymous
        # transaction identity may change it. Without this guard, a delayed
        # EXPIRATION from an older/different purchase could revoke the current
        # subscription even though per-entity ordering looked valid.
        if user.is_premium and user.subscription_provider == "revenuecat":
            current_entity_ref = await db.scalar(
                select(BillingProviderEvent.entity_id)
                .where(
                    BillingProviderEvent.provider == "revenuecat",
                    BillingProviderEvent.user_id == user.id,
                    BillingProviderEvent.status == "processed",
                    BillingProviderEvent.entity_id.is_not(None),
                )
                .order_by(
                    BillingProviderEvent.occurred_at.desc(),
                    BillingProviderEvent.processed_at.desc(),
                )
                .limit(1)
            )
            if entity_ref is None or current_entity_ref != entity_ref:
                final_status = "manual_review"
                review_reason = "different_revenuecat_subscription_active"

        latest = None
        if final_status == "received" and entity_ref is not None:
            latest = await db.scalar(
                select(func.max(BillingProviderEvent.occurred_at)).where(
                    BillingProviderEvent.provider == "revenuecat",
                    BillingProviderEvent.user_id == user.id,
                    BillingProviderEvent.entity_id == entity_ref,
                    BillingProviderEvent.status == "processed",
                )
            )
        if latest is not None:
            if latest.tzinfo is None:
                latest = latest.replace(tzinfo=UTC)
            if occurred_at < latest:
                final_status = "ignored_stale"
                review_reason = "older_event_timestamp"

        if final_status == "received":
            review_reason = revenuecat_service.subscription_event_review_reason(user, event)
            if review_reason:
                final_status = "manual_review"
            elif event_type not in {
                "INITIAL_PURCHASE",
                "RENEWAL",
                "PRODUCT_CHANGE",
                "UNCANCELLATION",
                "SUBSCRIPTION_EXTENDED",
                "CANCELLATION",
                "EXPIRATION",
            }:
                final_status = "ignored_unsupported"
                review_reason = "unsupported_event_type"
            else:
                should_apply = True

    row = BillingProviderEvent(
        provider="revenuecat",
        event_id=event_id,
        event_type=event_type,
        user_id=user.id if user is not None else None,
        entity_id=entity_ref,
        occurred_at=occurred_at,
        status=final_status,
        review_reason=review_reason,
    )
    db.add(row)
    try:
        await db.flush()
    except IntegrityError:
        # A concurrent delivery with the same provider event id won the race.
        await db.rollback()
        return {"received": True}

    if should_apply and user is not None:
        was_premium = user.is_premium
        applied = revenuecat_service.apply_subscription_event(user, event)
        if applied:
            row.status = "processed"
            row.review_reason = None
            if user.is_premium and not was_premium:
                await analytics.track(db, "subscription_started", user_id=user.id)
        else:
            row.status = "ignored_policy"
            row.review_reason = "event_not_applicable"
    await db.commit()
    return {"received": True}


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    user: User = Depends(get_current_user),
) -> SubscriptionResponse:
    """Return the current user's subscription state."""
    return SubscriptionResponse(
        is_premium=user.is_premium,
        subscription_status=user.subscription_status,
        subscription_tier=user.subscription_tier,
        subscription_provider=user.subscription_provider,
        stripe_customer_id=user.stripe_customer_id,
        stripe_subscription_id=user.stripe_subscription_id,
    )
