"""Paddle webhook endpoints: Paddle Billing (pago web, H.29) y pagos a instructores (28.7)."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.models.instructor import InstructorPayout
from app.models.paddle_event import PaddleEvent
from app.models.payment_provider_event import BillingProviderEvent
from app.models.exam import CertificationPurchase
from app.models.user import User
from app.services import analytics, paddle_billing
from app.services import certification as certification_service

logger = logging.getLogger(__name__)
router = APIRouter()

async def handle_payout_completed(
    event_data: dict[str, Any],
    db: AsyncSession,
) -> None:
    """Handle payout.completed webhook.
    
    Mark instructor payout as completed.
    """
    payout_id = event_data.get("payout_id")
    instructor_id = event_data.get("instructor_id")
    amount_cents = event_data.get("amount_cents")
    payout_date = event_data.get("payout_date")

    if not payout_id or not instructor_id:
        logger.warning("Missing payout_id or instructor_id in payout.completed")
        return
    try:
        payout_uuid = uuid.UUID(str(payout_id))
        instructor_uuid = uuid.UUID(str(instructor_id))
    except ValueError:
        logger.warning("payout.completed con ids inválidos: %r / %r", payout_id, instructor_id)
        return

    # Por el id del pago, no «el que esté processing de ese instructor» (54.4): con dos
    # pagos a la vez se cerraba el que saliera primero. El instructor del evento debe
    # coincidir con el dueño del pago.
    payout = await db.scalar(
        select(InstructorPayout)
        .where(
            InstructorPayout.id == payout_uuid,
            InstructorPayout.instructor_id == instructor_uuid,
            InstructorPayout.status == "processing",
        )
        .with_for_update()
    )

    if not payout:
        logger.warning("No processing payout %s found for instructor %s", payout_id, instructor_id)
        return

    # Un payload firmado pero mal formado no debe devolver 500 (Paddle reintentaría sin fin):
    # una fecha ilegible cae a «ahora» con aviso; una sin zona se toma como UTC.
    now = datetime.now(UTC)
    parsed: datetime | None = None
    if payout_date:
        try:
            candidate = datetime.fromisoformat(str(payout_date))
            if candidate.tzinfo is None:
                candidate = candidate.replace(tzinfo=UTC)
            parsed = candidate.astimezone(UTC)  # también falla con años y zonas extremos (OverflowError)
        except (ValueError, OverflowError):
            logger.warning("payout.completed con payout_date ilegible %r: se usa la hora actual", payout_date)
        else:
            # Un pago no se hace antes de que existiera Whetzy ni más de un día en el futuro.
            if not (datetime(2020, 1, 1, tzinfo=UTC) <= parsed <= now + timedelta(days=1)):
                logger.warning("payout.completed con payout_date fuera de rango %r: se usa la hora actual", payout_date)
                parsed = None
    if parsed is None:
        parsed = now

    # A payment completion is financial evidence. A missing, non-integer,
    # boolean, or mismatched amount must never turn a prepared payout into a
    # completed one. Leave it in processing for explicit Owner reconciliation.
    if (
        isinstance(amount_cents, bool)
        or not isinstance(amount_cents, int)
        or amount_cents != payout.earnings_cents
    ):
        logger.error(
            "payout_completion_amount_mismatch payout=%s event_amount=%r expected_amount=%s",
            payout.id,
            amount_cents,
            payout.earnings_cents,
        )
        return

    payout.status = "completed"
    payout.payout_date = parsed
    await db.commit()

    logger.info(
        "Payout %s for instructor %s marked completed (€%.2f)",
        payout.id,
        instructor_id,
        (amount_cents or 0) / 100,
    )


@router.post("/paddle", status_code=status.HTTP_200_OK)
async def webhook_paddle(request: Request, db: AsyncSession = Depends(get_db)) -> dict[str, bool]:
    """Receptor de Paddle Billing (pago web, H.29).

    Firma `Paddle-Signature` verificada en `paddle_billing.verify_webhook`.
    Si procesar falla se responde 500 para que Paddle reintente: tragarse el
    error dejaba a un alumno que pagó sin plan.

    D-10 (2026-10-12): cada evento aplicado deja una fila en `paddle_events`,
    en la misma transacción que su efecto. Un `event_id` repetido no se vuelve
    a aplicar, y un `subscription.*` más viejo que el último aplicado a esa
    suscripción se descarta (Paddle no garantiza el orden de entrega).
    """
    body = await request.body()
    try:
        event = paddle_billing.verify_webhook(body, request.headers.get("Paddle-Signature"))
    except RuntimeError as exc:
        logger.error("Paddle webhook recibido sin PADDLE_WEBHOOK_SECRET configurado")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        logger.warning("Paddle webhook rechazado: %s", exc)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid signature") from exc

    # event_id is mandatory for the idempotency ledger. Never apply a
    # signed-but-incomplete envelope through the path that skips deduplication.
    raw_event_id = event.get("event_id")
    raw_event_type = event.get("event_type")
    if (
        not isinstance(raw_event_id, str)
        or not raw_event_id.strip()
        or len(raw_event_id) > 64
        or not isinstance(raw_event_type, str)
        or not raw_event_type.strip()
        or len(raw_event_type) > 64
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Paddle event envelope",
        )
    event_id = raw_event_id.strip()
    event_type = raw_event_type.strip()
    data: dict[str, Any] = event["data"]
    occurred_at = paddle_billing.parse_ts(event.get("occurred_at"))
    if occurred_at is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Paddle event timestamp",
        )
    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Paddle event data",
        )
    raw_entity_id = data.get("id")
    if event_type.startswith("subscription.") and (
        not isinstance(raw_entity_id, str) or not raw_entity_id.strip() or len(raw_entity_id) > 64
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subscription event requires a valid entity ID",
        )
    if raw_entity_id is not None and (
        not isinstance(raw_entity_id, str) or not raw_entity_id or len(raw_entity_id) > 64
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Paddle entity ID",
        )
    entity_id = raw_entity_id
    logger.info("Paddle webhook: type=%s id=%s", event_type, event_id)

    if event_id:
        if await db.get(PaddleEvent, event_id) is not None:
            logger.info("Paddle webhook %s ya aplicado: se ignora el duplicado", event_id)
            return {"received": True}
        locked_user: User | None = None
        if event_type.startswith("subscription."):
            # Serialize all subscription events against each other and GDPR lifecycle actions.
            locked_user = await _lock_subscriber(db, data)
        elif event_type in ("adjustment.created", "adjustment.updated"):
            # Full refunds must serialize with subscription updates and deletion/purge too.
            locked_user = await _lock_adjustment_owner(db, data)
        stale = event_type.startswith("subscription.") and await _is_stale(
            db, entity_id, occurred_at
        )
        db.add(
            PaddleEvent(
                event_id=event_id,
                event_type=event_type,
                entity_id=entity_id,
                occurred_at=occurred_at,
            )
        )
        try:
            await db.flush()
        except IntegrityError:
            # Otra entrega del mismo evento ganó la carrera y ya lo aplicó.
            await db.rollback()
            logger.info("Paddle webhook %s aplicado en paralelo: duplicado", event_id)
            return {"received": True}
        if stale:
            logger.info(
                "Paddle %s %s más viejo que el último aplicado a %s: se descarta",
                event_type, event_id, entity_id,
            )
            await db.commit()
            return {"received": True}

    try:
        if event_type.startswith("subscription."):
            await _apply_subscription(db, event_type, data, locked_user, event_id, occurred_at)
        elif event_type == "transaction.completed":
            await _apply_transaction(db, data, event_id, occurred_at)
        elif event_type in ("adjustment.created", "adjustment.updated"):
            await _apply_refund(db, data, locked_user)
        elif event_type == "payout.completed":
            await handle_payout_completed(data, db)
    except Exception as exc:
        logger.exception("Error procesando el webhook de Paddle %s", event_id)
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="processing error") from exc
    # Los manejadores hacen commit cuando cambian algo; si no cambiaron nada,
    # este commit deja igualmente registrado que el evento ya se aplicó.
    await db.commit()
    return {"received": True}


async def _lock_subscriber(db: AsyncSession, data: dict[str, Any]) -> User | None:
    """Lock the owning user by Paddle custom_data or the existing subscription ID."""
    user_id = paddle_billing.resolve_user_id(data)
    statement = select(User).with_for_update().execution_options(populate_existing=True)
    if user_id is not None:
        return await db.scalar(statement.where(User.id == user_id))
    entity_id = data.get("id")
    if isinstance(entity_id, str) and entity_id:
        return await db.scalar(statement.where(User.paddle_subscription_id == entity_id))
    return None


async def _lock_adjustment_owner(db: AsyncSession, data: dict[str, Any]) -> User | None:
    """Lock the account affected by a Paddle refund before mutating any entitlement."""
    user_id = paddle_billing.resolve_user_id(data)
    subscription_id = data.get("subscription_id")
    if user_id is None and isinstance(subscription_id, str) and subscription_id:
        user_id = await db.scalar(
            select(User.id).where(User.paddle_subscription_id == subscription_id)
        )
    transaction_id = data.get("transaction_id")
    if user_id is None and isinstance(transaction_id, str) and transaction_id:
        user_id = await db.scalar(
            select(CertificationPurchase.user_id)
            .where(CertificationPurchase.external_ref == transaction_id)
            .limit(1)
        )
    if user_id is None:
        return None
    return await db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def _is_stale(db: AsyncSession, entity_id: str | None, occurred_at: datetime | None) -> bool:
    """¿Hay ya aplicado un `subscription.*` de esta suscripción posterior a este?"""
    if entity_id is None or occurred_at is None:
        return False
    latest = await db.scalar(
        select(func.max(PaddleEvent.occurred_at)).where(
            PaddleEvent.entity_id == entity_id,
            PaddleEvent.event_type.like("subscription.%"),
        )
    )
    if latest is None:
        return False
    if latest.tzinfo is None:  # SQLite (tests) devuelve fechas sin zona
        latest = latest.replace(tzinfo=UTC)
    return occurred_at < latest


async def _apply_subscription(
    db: AsyncSession,
    event_type: str,
    data: dict[str, Any],
    user: User | None,
    event_id: str,
    occurred_at: datetime,
) -> None:
    if user is None:
        logger.warning("Paddle %s sin usuario resoluble (sub=%s)", event_type, data.get("id"))
        return

    reason = paddle_billing.subscription_conflict_reason(user, event_type, data)
    if reason is not None:
        db.add(
            BillingProviderEvent(
                provider="paddle",
                event_id=event_id,
                event_type=event_type,
                user_id=user.id,
                entity_id=str(data.get("id"))[:128],
                occurred_at=occurred_at,
                status="manual_review",
            )
        )
        logger.error(
            "paddle_subscription_manual_review reason=%s user=%s event=%s sub=%s",
            reason,
            user.id,
            event_id,
            data.get("id"),
        )
        return

    was_premium = user.is_premium
    if paddle_billing.apply_subscription_event(user, event_type, data):
        paddle_billing.record_withdrawal_waiver(user, data)
        if user.is_premium and not was_premium:
            await analytics.track(db, "subscription_started", user_id=user.id)
        await db.commit()


async def _apply_transaction(
    db: AsyncSession, data: dict[str, Any], event_id: str, occurred_at: datetime
) -> None:
    purchase = paddle_billing.certification_purchase(data)
    if purchase is None:
        return
    user_id, track_id, txn_id = purchase
    user = await db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if user is None:
        logger.warning("Paddle certificación de usuario inexistente %s (txn=%s)", user_id, txn_id)
        return
    if not user.is_active:
        db.add(
            BillingProviderEvent(
                provider="paddle",
                event_id=event_id,
                event_type="transaction.completed",
                user_id=user.id,
                entity_id=txn_id[:128],
                occurred_at=occurred_at,
                status="manual_review",
            )
        )
        logger.error(
            "paddle_certification_purchase_manual_review inactive_user=%s event=%s txn=%s",
            user.id,
            event_id,
            txn_id,
        )
        return
    await certification_service.grant_paddle(db, user_id, track_id, txn_id)
    paddle_billing.record_withdrawal_waiver(user, data)
    await db.commit()


async def _apply_refund(db: AsyncSession, data: dict[str, Any], locked_user: User | None) -> None:
    """`adjustment.created`/`adjustment.updated`: retira lo que ese cargo dio.

    Paddle Billing manda los reembolsos como `adjustment`, no como un
    `transaction.refunded` (developer.paddle.com/webhooks/adjustments,
    verificado 2026-10-04): `action` distingue reembolso de crédito o
    contracargo, y `status` si Paddle ya lo aprobó. Antes de esto nada
    escuchaba estos eventos: un alumno reembolsado conservaba el derecho al
    examen certificador para siempre.

    Solo `action == "refund"` con `status == "approved"`; un crédito, un
    contracargo o un reembolso todavía pendiente/rechazado no tocan nada
    (cada uno necesitaría su propia regla, que no es la que pide esta tarea).

    D-10 (2026-10-12): el reembolso **completo** (`type == "full"`) de un cobro
    de suscripción retira el plan en el acto. Antes solo se miraban las
    compras de certificación y el plan seguía activo con el dinero devuelto.
    Uno parcial no lo retira: devuelve parte de un periodo que sigue pagado.
    """
    if data.get("action") != "refund" or data.get("status") != "approved":
        return
    txn_id = data.get("transaction_id")
    if not txn_id:
        logger.warning("Paddle adjustment.refund sin transaction_id")
        return
    revoked = await certification_service.revoke_purchase_by_external_ref(db, str(txn_id))

    # Pg-1: la certificación y el plan se retiran en la misma transacción que la fila del
    # evento. Antes había un `commit` entre las dos: si la segunda parte fallaba, la fila del
    # evento ya estaba confirmada, el reintento de Paddle se descartaba como duplicado y el
    # plan no se retiraba nunca. Ahora o se aplica todo o se vuelve a intentar entero.
    plan_revoked = False
    subscription_id = data.get("subscription_id")
    if subscription_id and data.get("type") == "full":
        user = (
            locked_user
            if locked_user is not None
            and locked_user.paddle_subscription_id == str(subscription_id)
            and locked_user.subscription_provider == "paddle"
            else None
        )
        plan_revoked = bool(user is not None and paddle_billing.revoke_refunded_subscription(user))

    if revoked or plan_revoked:
        await db.commit()
    if revoked:
        logger.info("Certificación revocada por reembolso Paddle txn=%s", txn_id)
    if plan_revoked:
        logger.info("Plan retirado por reembolso Paddle sub=%s txn=%s", subscription_id, txn_id)
        # P0-D (2026-11-01): retirar el plan aquí no paraba la suscripción en
        # Paddle: en la renovación volvía a cobrar y su `subscription.updated`
        # devolvía el plan. Se cancela en el acto, después del commit (el plan
        # ya está retirado pase lo que pase con la llamada). Si Paddle no la
        # acepta no se responde 500: el evento ya consta como aplicado y el
        # reintento no la volvería a pedir; queda en el log para el titular.
        if not await paddle_billing.cancel_subscription(str(subscription_id), immediately=True):
            logger.error(
                "paddle_cancel_after_refund_failed sub=%s txn=%s: cancélala a mano en Paddle",
                subscription_id, txn_id,
            )
