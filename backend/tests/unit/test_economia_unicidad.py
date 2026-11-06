"""Pg-5: una carrera sobre una restricción única no envenena la transacción.

`grant_credits` y `register_referral` comprueban si la fila existe y luego la
insertan. Dos peticiones a la vez pasan la comprobación las dos; la segunda
revienta en el `flush` con IntegrityError y la transacción de quien llamó
(el alta de un usuario, un canje) queda inservible. Con un savepoint, la
perdedora recoge la fila de la ganadora y sigue.

La carrera se simula haciendo que la comprobación previa no vea la fila que ya
existe, que es lo que ve la segunda petición en PostgreSQL.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.economy import CreditLedger, Referral, ReferralCode
from app.models.user import User
from app.services.economy import CreditsService, ReferralService


class _SinFilas:
    def scalar_one_or_none(self):
        return None

    def scalar(self):
        return None


def _ciega_a(db: AsyncSession, fragmento: str):
    """Hace que la primera sentencia cuyo SQL contiene *fragmento* no devuelva filas."""
    real = db.execute
    visto = {"n": 0}

    async def execute(stmt, *a, **k):
        if fragmento in str(stmt) and visto["n"] == 0:
            visto["n"] += 1
            return _SinFilas()
        return await real(stmt, *a, **k)

    db.execute = execute  # type: ignore[method-assign]
    return real


@pytest.mark.asyncio
async def test_dos_concesiones_a_la_vez_dejan_una_fila_y_la_transaccion_sana(db_session, user) -> None:
    primera = await CreditsService.grant_credits(db_session, user.id, 10, "promo_code", ref_id="carrera")
    await db_session.commit()

    real = _ciega_a(db_session, "credit_ledger.idempotency_key")
    try:
        segunda = await CreditsService.grant_credits(db_session, user.id, 10, "promo_code", ref_id="carrera")
    finally:
        db_session.execute = real  # type: ignore[method-assign]

    assert segunda.id == primera.id
    # La transacción sigue usable: se puede seguir escribiendo y consultando.
    await CreditsService.grant_credits(db_session, user.id, 5, "promo_code", ref_id="otra")
    await db_session.commit()
    n = (await db_session.execute(select(func.count(CreditLedger.id)).where(CreditLedger.user_id == user.id))).scalar_one()
    assert n == 2


@pytest.mark.asyncio
async def test_dos_altas_de_referido_a_la_vez_dejan_un_referido(db_session, user) -> None:
    referrer = User(id=uuid.uuid4(), email=f"r{uuid.uuid4().hex[:6]}@w.test", username=f"r{uuid.uuid4().hex[:6]}",
                    hashed_password="x", display_name="R", language="es")
    db_session.add(referrer)
    await db_session.commit()
    db_session.add(ReferralCode(user_id=referrer.id, code="CODEPG5"))
    await db_session.commit()

    assert await ReferralService.register_referral(db_session, "CODEPG5", user.id) == referrer.id
    await db_session.commit()

    real = _ciega_a(db_session, "referrals.referred_id")
    try:
        segunda = await ReferralService.register_referral(db_session, "CODEPG5", user.id)
    finally:
        db_session.execute = real  # type: ignore[method-assign]

    assert segunda is None  # ya tenía referidor: no se vuelve a dar
    await db_session.commit()
    n = (await db_session.execute(select(func.count(Referral.id)).where(Referral.referred_id == user.id))).scalar_one()
    assert n == 1
