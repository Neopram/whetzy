"""Paddle webhook endpoints: Paddle Billing (pago web, H.29) y pagos a instructores (28.7)."""

from __future__ import annotations

import hashlib
import hmac
import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.models.instructor import InstructorPayout
from app.models.paddle_event import PaddleEvent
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
        select(InstructorPayout).where(
            InstructorPayout.id == payout_uuid,
            InstructorPayout.instructor_id == instructor_uuid,
            InstructorPayout.status == "processing",
        )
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

    if amount_cents is not None and amount_cents != payout.earnings_cents:
        # Solo aviso: con los payouts apagados (H.25) no hay datos reales con los que decidir
        # si un importe distinto debe frenar el cierre.
        logger.warning(
            "payout %s: el evento trae %s céntimos y el pago tiene %s", payout.id, amount_cents, payout.earnings_cents
        )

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

    event_type = event.get("event_type")
    data: dict[str, Any] = event["data"]
    raw_event_id = event.get("event_id")
    if (
        not isinstance(event_type, str)
        or not event_type.strip()
        or not isinstance(raw_event_id, str)
        or not raw_event_id.strip()
        or len(raw_event_id) > 64
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Paddle event envelope",
        )
    event_id = raw_event_id.strip()
    occurred_at = paddle_billing.parse_ts(event.get("occurred_at"))
    raw_entity_id = data.get("id")
    entity_id = str(raw_entity_id) if raw_entity_id is not None else None
    raw_user_id = paddle_billing.resolve_user_id(data)
    event_user_id = None
    if raw_user_id is not None:
        event_user_id = await db.scalar(select(User.id).where(User.id == raw_user_id))
    if event_user_id is None and entity_id:
        event_user_id = await db.scalar(
            select(User.id).where(User.paddle_subscription_id == entity_id)
        )
    if event_type.startswith("subscription.") and (
        occurred_at is None or entity_id is None or not entity_id.strip()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subscription event is missing its id or occurred_at",
        )
    logger.info("Paddle webhook: type=%s id=%s", event_type, event_id)

    if await db.get(PaddleEvent, event_id) is not None:
        logger.info("Paddle webhook %s already recorded: duplicate ignored", event_id)
        return {"received": True}
    subscription_owner_mismatch = False
    if event_type.startswith("subscription."):
        # Lock an existing subscription owner first; provider-supplied custom
        # metadata must never reassign an already-linked subscription.
        locked_user_id, subscription_is_linked = await _lock_subscriber(db, data)
        if subscription_is_linked and locked_user_id is not None:
            subscription_owner_mismatch = (
                event_user_id is not None and event_user_id != locked_user_id
            )
            event_user_id = locked_user_id
    stale = (
        event_type.startswith("subscription.")
        and not subscription_owner_mismatch
        and await _is_stale(db, entity_id, occurred_at, event_user_id)
    )
    event_record = PaddleEvent(
        event_id=event_id,
        event_type=event_type,
        entity_id=_paddle_entity_ref(entity_id) if entity_id is not None else None,
        user_id=event_user_id,
        occurred_at=occurred_at,
    )
    db.add(event_record)
    try:
        await db.flush()
    except IntegrityError:
        # Another delivery of the same event won the race.
        await db.rollback()
        logger.info("Paddle webhook %s inserted concurrently: duplicate", event_id)
        return {"received": True}
    if subscription_owner_mismatch:
        event_record.processing_status = "manual_review"
        event_record.review_reason = "subscription_owner_mismatch"
        await db.commit()
        return {"received": True}
    if stale:
        event_record.processing_status = "ignored_stale"
        logger.info(
            "Paddle %s %s older than the last event for %s: ignored",
            event_type, event_id, entity_id,
        )
        await db.commit()
        return {"received": True}

    try:
        if event_type.startswith("subscription."):
            await _apply_subscription(db, event_type, data, event_record)
        elif event_type == "transaction.completed":
            await _apply_transaction(db, data)
        elif event_type in ("adjustment.created", "adjustment.updated"):
            await _apply_refund(db, data, event_record)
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


async def _lock_subscriber(
    db: AsyncSession, data: dict[str, Any]
) -> tuple[uuid.UUID | None, bool]:
    """Lock the canonical owner of a Paddle subscription, when one exists.

    The stored subscription ID takes precedence over mutable provider metadata.
    The boolean indicates whether the returned user was resolved through that
    existing subscription link (rather than a new event's custom_data).
    """
    entity_id = data.get("id")
    if entity_id:
        linked_user_id = await db.scalar(
            select(User.id)
            .where(User.paddle_subscription_id == str(entity_id))
            .with_for_update()
        )
        if linked_user_id is not None:
            return linked_user_id, True

    user_id = paddle_billing.resolve_user_id(data)
    if user_id is not None:
        locked_user_id = await db.scalar(
            select(User.id).where(User.id == user_id).with_for_update()
        )
        return locked_user_id, False
    return None, False


def _paddle_entity_ref(entity_id: str) -> str:
    """Pseudonymize Paddle subscription/transaction identifiers at rest."""
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        entity_id.encode("utf-8", errors="replace"),
        hashlib.sha256,
    ).hexdigest()[:32]


async def _is_stale(
    db: AsyncSession,
    entity_id: str | None,
    occurred_at: datetime | None,
    user_id: uuid.UUID | None = None,
) -> bool:
    """Compare with processed events for this subscription and this account.

    The account-wide watermark prevents a late `subscription.created` for an
    old subscription from replacing a newer subscription. Manual-review and
    ignored rows never advance the watermark.
    """
    if occurred_at is None or (entity_id is None and user_id is None):
        return False
    latest_values: list[datetime] = []
    base = (
        PaddleEvent.event_type.like("subscription.%"),
        PaddleEvent.processing_status == "processed",
    )
    if entity_id is not None:
        # New rows store only the HMAC reference; include the raw identifier
        # only to recognize historical rows written before pseudonymization.
        entity_values = (_paddle_entity_ref(entity_id), entity_id)
        latest_entity = await db.scalar(
            select(func.max(PaddleEvent.occurred_at)).where(
                *base, PaddleEvent.entity_id.in_(entity_values)
            )
        )
        if latest_entity is not None:
            latest_values.append(latest_entity)
    if user_id is not None:
        latest_user = await db.scalar(
            select(func.max(PaddleEvent.occurred_at)).where(
                *base, PaddleEvent.user_id == user_id
            )
        )
        if latest_user is not None:
            latest_values.append(latest_user)
    if not latest_values:
        return False
    normalized = [
        value if value.tzinfo is not None else value.replace(tzinfo=UTC)
        for value in latest_values
    ]
    incoming = occurred_at if occurred_at.tzinfo is not None else occurred_at.replace(tzinfo=UTC)
    return incoming < max(normalized)


async def _apply_subscription(
    db: AsyncSession,
    event_type: str,
    data: dict[str, Any],
    event_record: PaddleEvent,
) -> None:
    # The receiver has already resolved and attached the account using
    # custom_data.user_id, or the stored subscription_id when Paddle's
    # documented nullable custom_data field is absent. Reuse that resolution;
    # never grant to an account not linked to this signed subscription event.
    user_id = paddle_billing.resolve_user_id(data) or event_record.user_id
    user = await db.get(User, user_id) if user_id else None
    if user is None:
        # The provider event is retained without raw identifiers; it cannot grant
        # a plan to an unresolved Whetzy account.
        event_record.processing_status = "ignored_unresolved"
        event_record.review_reason = "user_not_resolved"
        logger.warning("Paddle %s without a resolvable user (sub=%s)", event_type, data.get("id"))
        return

    review_reason = paddle_billing.subscription_event_review_reason(
        user, event_type, data
    )
    if review_reason:
        event_record.processing_status = "manual_review"
        event_record.review_reason = review_reason
        logger.error(
            "Paddle subscription event requires manual review: user=%s event=%s reason=%s",
            user.id,
            event_record.event_id,
            review_reason,
        )
        return

    was_premium = user.is_premium
    applied = paddle_billing.apply_subscription_event(user, event_type, data)
    if not applied:
        event_record.processing_status = "ignored_policy"
        event_record.review_reason = "event_not_applicable"
        return

    event_record.processing_status = "processed"
    event_record.review_reason = None
    paddle_billing.record_withdrawal_waiver(user, data)
    if user.is_premium and not was_premium:
        await analytics.track(db, "subscription_started", user_id=user.id)
    await db.commit()


async def _apply_transaction(db: AsyncSession, data: dict[str, Any]) -> None:
    purchase = paddle_billing.certification_purchase(data)
    if purchase is None:
        return
    user_id, track_id, txn_id = purchase
    user = await db.get(User, user_id)
    if user is None:
        logger.warning("Paddle certificación de usuario inexistente %s (txn=%s)", user_id, txn_id)
        return
    await certification_service.grant_paddle(db, user_id, track_id, txn_id)
    paddle_billing.record_withdrawal_waiver(user, data)
    await db.commit()


async def _apply_refund(
    db: AsyncSession, data: dict[str, Any], event_record: PaddleEvent
) -> None:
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
        user = await db.scalar(
            select(User).where(User.paddle_subscription_id == str(subscription_id))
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
        cancel_ok = False
        try:
            cancel_ok = await paddle_billing.cancel_subscription(
                str(subscription_id), immediately=True
            )
        except Exception:
            # Local entitlement has already been revoked and committed. Do not
            # let a provider timeout turn the event into a permanent duplicate
            # with no operator-visible follow-up.
            logger.exception(
                "paddle_cancel_after_refund_exception sub=%s txn=%s",
                subscription_id,
                txn_id,
            )
        if not cancel_ok:
            event_record.processing_status = "manual_review"
            event_record.review_reason = "provider_cancel_after_refund_failed"
            await db.commit()
            logger.error(
                "paddle_cancel_after_refund_failed sub=%s txn=%s: cancélala a mano en Paddle",
                subscription_id,
                txn_id,
            )
