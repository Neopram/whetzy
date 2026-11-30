"""Examen certificador de pago único (38.7, ADR-49).

Un track de certificación tenía simulacro y readiness, pero ningún examen que
emitiera certificado: el simulacro se niega a declarar aprobado contra una escala
oficial que no tenemos. El examen certificador es el mismo sorteo por dominios
con el reloj y el número de preguntas del blueprint oficial, más un umbral que
es **de Whetzy**, dicho en voz alta: `passing_score_pct` del track o el 70 % de
aciertos brutos que usan los finales de track. Aprobarlo emite un «Certificado
Whetzy de preparación», que no sustituye al examen oficial del proveedor.

El acceso puede concederse por compra única por track o por el plan Pro Max
(ADR-98); Pro y Free no incluyen el examen cuando el paywall está activo. Los
reintentos van incluidos. Con `CERTIFICATION_PAYWALL` apagado está abierto a
todos. Cuando el paywall está activo también se puede desbloquear con
`CERTIFICATION_PRICE_CREDITS` créditos (ADR-83).
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.entitlements import user_meets_tier
from app.models.content import Track
from app.models.economy import CreditReasonEnum
from app.models.exam import CertificationPurchase, MockExamAttempt
from app.models.user import User
from app.services import mock_exam
from app.services.economy import CreditsService
from app.services.track_exam import DEFAULT_PASS_PCT, KIND_CERTIFYING

logger = logging.getLogger(__name__)

__all__ = ["KIND_CERTIFYING"]
PURCHASE_REQUIRED = "certification_purchase_required"

PASS_NOTE_ES = (
    "El aprobado se fija con el umbral de Whetzy ({pass_pct:g} % de aciertos brutos), "
    "no con la escala oficial del proveedor: el certificado acredita tu preparación "
    "con Whetzy y no sustituye al examen oficial del proveedor."
)
PASS_NOTE_EN = (
    "The pass mark is Whetzy's own ({pass_pct:g} % raw correct), not the vendor's "
    "official scale: the certificate attests your preparation with Whetzy and does "
    "not replace the vendor's official exam."
)


class PaymentRequired(Exception):
    """El paywall está encendido y el usuario no ha comprado este track."""


NOT_AVAILABLE = "certification_not_available"


class NotAvailable(Exception):
    """Todavía no hay banco reservado: el examen saldría del banco de práctica."""


INSUFFICIENT_CREDITS = "insufficient_credits"
UNLOCK_NOT_REQUIRED = "certification_unlock_not_required"


class InsufficientCredits(Exception):
    """El saldo no llega a `CERTIFICATION_PRICE_CREDITS`; no se cobra nada."""


class UnlockNotRequired(Exception):
    """Con el cobro apagado el examen ya es gratis: no se cobra por nada."""


def _certification_available() -> bool:
    """Con el banco reservado apagado el examen sortea del mismo banco que la
    práctica, así que el certificado mediría en parte preguntas memorizadas
    (auditoría 2026-10-11, N6). Se abre cuando se abre el banco reservado."""
    return settings.MOCK_EXAM_RESERVED_POOL_ENABLED


async def _certification_track(db: AsyncSession, track_id: str) -> Track:
    track = await db.get(Track, track_id)
    if track is None or not track.is_certification:
        raise mock_exam.MockExamError(f"{track_id} is not a certification track")
    return track


async def purchase_for(
    db: AsyncSession, user_id: uuid.UUID, track_id: str
) -> CertificationPurchase | None:
    return (
        await db.scalars(
            select(CertificationPurchase).where(
                CertificationPurchase.user_id == user_id,
                CertificationPurchase.track_id == track_id,
                CertificationPurchase.revoked_at.is_(None),
            )
        )
    ).first()


def _money(value: Decimal | float | str) -> Decimal:
    """Normalize a non-negative USD amount to cents using explicit half-up rounding.

    Numeric(10, 2) permits at most 99,999,999.99. Reject NaN, infinities,
    negatives and out-of-range values before they reach the persistence layer.
    """
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0:
            raise ValueError("certification price must be a finite non-negative amount")
        rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("invalid certification price") from exc
    if rounded > Decimal("99999999.99"):
        raise ValueError("certification price exceeds Numeric(10, 2)")
    return rounded


def _staff(user: User) -> bool:
    return bool(user.is_admin or user.role == "owner")


async def access(db: AsyncSession, user: User, track_id: str) -> dict[str, Any]:
    await _certification_track(db, track_id)
    purchased = await purchase_for(db, user.id, track_id) is not None
    available = _certification_available()
    # ADR-98: Pro Max (internal tier `pro`) includes Whetzy certification exams.
    # Use the shared server-side entitlement resolver so cancellation/expiry
    # immediately removes the included access; do not mint a fake purchase row.
    plan_includes = user_meets_tier(user, "pro")
    paid_or_free = purchased or plan_includes or not settings.CERTIFICATION_PAYWALL
    return {
        "track_id": track_id,
        "price_usd": settings.CERTIFICATION_PRICE_USD,
        "price_credits": settings.CERTIFICATION_PRICE_CREDITS,
        "credits_balance": await CreditsService.get_balance(db, user.id),
        "paywall_enabled": settings.CERTIFICATION_PAYWALL,
        "purchased": purchased,
        "available": available,
        "can_start": _staff(user) or (available and paid_or_free),
    }


async def grant(
    db: AsyncSession,
    user_id: uuid.UUID,
    track_id: str,
    *,
    source: str,
    price_usd: Decimal | float | str | None = None,
    external_ref: str | None = None,
) -> CertificationPurchase:
    """Registra la compra. Idempotente: comprar dos veces no crea dos derechos.

    Un reintento de Paddle del mismo webhook de compra puede llegar mientras
    el primero todavía no ha hecho commit — el `SELECT` de arriba no lo ve
    todavía, así que el `INSERT` necesita su propia red de seguridad contra
    el índice único parcial de compras activas, no solo el check previo.
    """
    await _certification_track(db, track_id)
    existing = await purchase_for(db, user_id, track_id)
    if existing is not None:
        return existing

    # A webhook may be redelivered with a different event_id after a refund.
    # Never turn the same provider transaction back into an active purchase.
    if external_ref is not None:
        previous_transaction = (
            await db.scalars(
                select(CertificationPurchase).where(
                    CertificationPurchase.external_ref == external_ref
                )
            )
        ).first()
        if previous_transaction is not None:
            return previous_transaction

    purchase = CertificationPurchase(
        id=uuid.uuid4(),
        user_id=user_id,
        track_id=track_id,
        price_usd=_money(settings.CERTIFICATION_PRICE_USD if price_usd is None else price_usd),
        source=source,
        external_ref=external_ref,
    )
    try:
        async with db.begin_nested():
            db.add(purchase)
            await db.flush()
    except IntegrityError:
        existing = await purchase_for(db, user_id, track_id)
        if existing is not None:
            return existing
        raise
    return purchase


async def _lock_user(db: AsyncSession, user_id: uuid.UUID) -> None:
    """Ordena los cambios de un mismo alumno: el desbloqueo con créditos y la
    compra de Paddle toman este bloqueo antes de mirar si ya hay derecho. Sin
    él, dos peticiones a la vez verían «sin compra» y cobrarían dos veces, y dos
    cobros de Paddle a la vez devolvían los créditos dos veces (§7 de 50.7).
    Mismo orden en los dos caminos: primero el usuario, luego la compra. En
    SQLite (los tests) no hay `FOR UPDATE`."""
    if db.get_bind().dialect.name == "postgresql":
        await db.execute(select(User.id).where(User.id == user_id).with_for_update())


async def unlock_with_credits(
    db: AsyncSession, user: User, track_id: str, request_id: str
) -> dict[str, Any]:
    """Concede el examen certificador a cambio de `CERTIFICATION_PRICE_CREDITS`.

    Idempotente sin columna nueva: el derecho es único por (user_id, track_id),
    así que si ya existe (pagado con Paddle, con créditos o con esta misma
    petición repetida) se devuelve el acceso sin cobrar. El asiento del gasto
    lleva `track_id:request_id` y la compra `external_ref="credits:<request_id>"`,
    que nunca coincide con un id de transacción de Paddle: un reembolso de
    Paddle no puede retirar un derecho pagado con créditos.
    """
    await _certification_track(db, track_id)
    if not settings.CERTIFICATION_PAYWALL:
        raise UnlockNotRequired(track_id)
    if not _certification_available():
        raise NotAvailable(track_id)
    await _lock_user(db, user.id)
    if await purchase_for(db, user.id, track_id) is None:
        ours = f"credits:{request_id}"
        # Gasto y derecho en un savepoint: el webhook de Paddle no toma el
        # bloqueo de arriba, y si su compra se confirma entre el chequeo y
        # `grant()`, este devuelve la de Paddle. Entonces se deshace el gasto:
        # cobrar sin conceder perdía los créditos (§7 de 50.7, 2026-10-28).
        async with db.begin_nested() as sp:
            paid = await CreditsService.spend_fifo(
                db,
                user.id,
                settings.CERTIFICATION_PRICE_CREDITS,
                CreditReasonEnum.SPEND_CERTIFICATION.value,
                ref_type="certification",
                ref_id=f"{track_id}:{request_id}",
            )
            if not paid:
                raise InsufficientCredits(track_id)
            # price_usd = 0: guarda lo que se pagó en dinero ese día (models/exam.py), y aquí no hubo dinero.
            purchase = await grant(db, user.id, track_id, source="credits", price_usd=0.0, external_ref=ours)
            if purchase.external_ref != ours:
                await sp.rollback()
    return await access(db, user, track_id)


async def grant_paddle(
    db: AsyncSession, user_id: uuid.UUID, track_id: str, txn_id: str
) -> CertificationPurchase:
    """La compra de un `transaction.completed` de Paddle, sin cobrar dos veces.

    Si el derecho ya estaba pagado con créditos (una pestaña de pago vieja, o
    la carrera del §7 de 50.7), manda el dinero: se devuelven los créditos que
    costó y el derecho pasa a ser de esa transacción, así un reembolso de
    Paddle lo retira como a cualquier otro (dueño, 2026-10-29). Si ya estaba
    pagado con otra transacción de Paddle no hay créditos que devolver: queda
    `certification_double_payment` en el log para reembolsarla en Paddle.
    """
    await _lock_user(db, user_id)

    # Transaction IDs are the financial idempotency key, not Paddle event IDs.
    # A second event for an already refunded transaction must return the
    # historical revoked row even if another active entitlement now exists.
    previous_transaction = (
        await db.scalars(
            select(CertificationPurchase).where(
                CertificationPurchase.external_ref == txn_id
            )
        )
    ).first()
    if previous_transaction is not None:
        return previous_transaction

    existing = await purchase_for(db, user_id, track_id)
    if existing is None:
        # Si un desbloqueo con créditos confirma antes de este INSERT, `grant()`
        # devuelve su compra: se sigue igual que si ya estuviera (§7 de 50.7).
        existing = await grant(db, user_id, track_id, source="paddle", external_ref=txn_id)
    if existing.external_ref == txn_id:
        return existing  # el mismo cargo, reenviado por Paddle
    if existing.source == "credits":
        await CreditsService.grant_credits(
            db,
            user_id,
            await _credits_spent_on(db, user_id, track_id, existing.external_ref or ""),
            CreditReasonEnum.REFUND_CERTIFICATION.value,
            ref_type="certification",
            ref_id=f"{track_id}:{txn_id}",
        )
        existing.source = "paddle"
        existing.external_ref = txn_id
        existing.price_usd = _money(settings.CERTIFICATION_PRICE_USD)
        await db.flush()
        logger.info("certification_credits_refunded user=%s track=%s txn=%s", user_id, track_id, txn_id)
        return existing
    logger.warning(
        "certification_double_payment user=%s track=%s txn=%s ya_pagado_con=%s",
        user_id, track_id, txn_id, existing.external_ref,
    )
    return existing


async def _credits_spent_on(
    db: AsyncSession, user_id: uuid.UUID, track_id: str, credits_ref: str
) -> int:
    """Lo que costó de verdad (el precio pudo cambiar después); si no aparece, el de hoy.

    Suma todos los asientos de esa compra: `spend_fifo` escribe uno por lote
    gastado con el mismo `ref_id`, y leer solo uno devolvía de menos (§7 de
    50.7, tercera vuelta). `credits_ref` es el `external_ref` de la compra,
    `credits:<request_id>`, que fija el `ref_id` `<track_id>:<request_id>`."""
    from sqlalchemy import func

    from app.models.economy import CreditLedger

    request_id = credits_ref.removeprefix("credits:")
    spent = await db.scalar(
        select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(
            CreditLedger.user_id == user_id,
            CreditLedger.reason == CreditReasonEnum.SPEND_CERTIFICATION.value,
            CreditLedger.ref_id == f"{track_id}:{request_id}",
        )
    )
    return abs(int(spent)) if spent else settings.CERTIFICATION_PRICE_CREDITS


async def revoke_purchase_by_external_ref(db: AsyncSession, external_ref: str) -> bool:
    """Retira el derecho de examen que ese cargo de Paddle concedió (reembolso).

    Por `external_ref` (el id de la transacción), no por (user_id, track_id),
    así un reembolso solo revoca el cargo correspondiente y nunca una compra
    posterior. La fila se conserva con `revoked_at` para auditoría financiera;
    `purchase_for` ignora las filas revocadas. Idempotente: devuelve False
    cuando no existe la compra o ya estaba revocada.
    """
    existing = (
        await db.scalars(
            select(CertificationPurchase)
            .where(CertificationPurchase.external_ref == external_ref)
            .with_for_update()
        )
    ).first()
    if existing is None or existing.revoked_at is not None:
        return False
    existing.revoked_at = datetime.now(UTC)
    await db.flush()
    return True


async def start(
    db: AsyncSession,
    user: User,
    track_id: str,
    *,
    rng: random.Random | None = None,
) -> MockExamAttempt:
    track = await _certification_track(db, track_id)
    state = await access(db, user, track_id)
    if not state["can_start"]:
        if not state["available"]:
            raise NotAvailable(track_id)
        raise PaymentRequired(track_id)
    return await mock_exam.start_attempt(
        db,
        user,
        track_id,
        rng=rng,
        kind=KIND_CERTIFYING,
        pass_pct=track.passing_score_pct or DEFAULT_PASS_PCT,
    )


def add_verdict(report: dict[str, Any], attempt: MockExamAttempt) -> dict[str, Any]:
    """Añade el aprobado al informe por dominios del simulacro."""
    pass_pct = attempt.pass_pct if attempt.pass_pct is not None else DEFAULT_PASS_PCT
    return {
        **report,
        "pass_pct": pass_pct,
        "passed": report["raw_pct"] >= pass_pct,
        "pass_note_es": PASS_NOTE_ES.format(pass_pct=pass_pct),
        "pass_note_en": PASS_NOTE_EN.format(pass_pct=pass_pct),
    }
