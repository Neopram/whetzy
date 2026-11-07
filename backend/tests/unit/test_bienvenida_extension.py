"""Pg-3: al alargar el lote de bienvenida, sus gastos caducan con él.

Un gasto hereda la caducidad de su lote para que los dos salgan del saldo a la vez.
`_extend_welcome` alargaba solo la fila positiva del lote: a los 30 días el gasto
(negativo, con la caducidad vieja) salía de la suma y el lote (alargado a 90) seguía,
así que el saldo salía más alto de lo que era.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.economy import CreditLedger, Referral, ReferralCode
from app.models.user import User
from app.services.economy import CreditsService, ReferralService


@pytest.mark.asyncio
async def test_alargar_el_lote_de_bienvenida_alarga_tambien_sus_gastos(db_session, user) -> None:
    uid = user.id
    referrer = User(id=uuid.uuid4(), email=f"r{uuid.uuid4().hex[:6]}@w.test", username=f"r{uuid.uuid4().hex[:6]}",
                    hashed_password="x", display_name="R", language="es")
    db_session.add(referrer)
    await db_session.commit()
    db_session.add(ReferralCode(user_id=referrer.id, code="CODEPG3"))
    await db_session.commit()
    assert await ReferralService.register_referral(db_session, "CODEPG3", uid) == referrer.id
    await db_session.commit()
    assert await CreditsService.spend_fifo(db_session, uid, 10, "streak_freeze", ref_id="gasto-pg3")
    await db_session.commit()

    referral = (await db_session.execute(select(Referral).where(Referral.referred_id == uid))).scalar_one()
    antes = (await db_session.execute(select(CreditLedger).where(CreditLedger.user_id == uid))).scalars().all()
    assert len(antes) == 2 and len({r.expires_at for r in antes}) == 1  # lote y gasto, misma caducidad

    await ReferralService._extend_welcome(db_session, referral, datetime.now(UTC))
    await db_session.commit()

    db_session.expire_all()
    filas = (await db_session.execute(select(CreditLedger).where(CreditLedger.user_id == uid))).scalars().all()
    lote = next(r for r in filas if r.amount > 0)
    gasto = next(r for r in filas if r.amount < 0)
    creado = lote.created_at if lote.created_at.tzinfo else lote.created_at.replace(tzinfo=UTC)
    esperado = creado + timedelta(days=90)
    caduca = lambda r: r.expires_at if r.expires_at.tzinfo else r.expires_at.replace(tzinfo=UTC)
    assert abs((caduca(lote) - esperado).total_seconds()) < 5
    assert caduca(gasto) == caduca(lote), "el gasto debe caducar con su lote"
