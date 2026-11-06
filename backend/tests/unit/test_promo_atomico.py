"""Canje de códigos promocionales: el contador es atómico y el canje, todo o nada (hallazgos Pg-4 y Pg-5).

Antes: `promo.current_uses += 1` sobre un objeto ORM leído antes (otra petición pudo canjear entre medias), sin
`FOR UPDATE`. Dos canjes simultáneos de un código con `max_uses=1` concedían los dos, y el contador perdía
actualizaciones. La única unicidad, `uq_user_promo`, es por usuario y no frena a usuarios distintos. Además, si dos
peticiones del MISMO usuario pasaban la comprobación a la vez, la segunda reventaba con `IntegrityError` (500)
después de haber concedido créditos.

El «otro canje concurrente» se simula con un `UPDATE` hecho por fuera del ORM: el objeto cargado queda desfasado, igual
que en una carrera real, y el resultado no depende del reloj ni del reparto de hilos.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.economy import PromoCode, PromoCodeRedemption
from app.services.economy import CreditsService, PromoCodeService


async def _promo(db: AsyncSession, code: str, *, credits: int = 100, max_uses: int | None = None) -> PromoCode:
    promo = PromoCode(code=code, code_type="campaign", credits=credits, max_uses=max_uses, created_by="test")
    db.add(promo)
    await db.commit()
    await db.refresh(promo)
    return promo


async def _uses_in_db(db: AsyncSession, code: str) -> int:
    row = await db.execute(select(PromoCode.current_uses).where(PromoCode.code == code).execution_options(populate_existing=True))
    return int(row.scalar_one())


async def _bump_outside_orm(db: AsyncSession, promo_id, by: int) -> None:
    """Otro canje que ya terminó: sube el contador en la base sin pasar por el objeto ORM de esta sesión."""
    await db.execute(
        update(PromoCode).where(PromoCode.id == promo_id)
        .values(current_uses=PromoCode.current_uses + by).execution_options(synchronize_session=False)
    )


@pytest.mark.asyncio
async def test_no_se_rebasa_max_uses_cuando_otro_canje_gano_la_carrera(db_session: AsyncSession):
    promo = await _promo(db_session, "RACE0001", max_uses=1)
    assert promo.current_uses == 0  # lo que ve esta petición
    await _bump_outside_orm(db_session, promo.id, 1)  # otro usuario canjeó el último uso entre medias

    user = uuid4()
    assert await PromoCodeService.redeem_code(db_session, user, "RACE0001") is None
    assert await CreditsService.get_balance(db_session, user) == 0
    assert await _uses_in_db(db_session, "RACE0001") == 1


@pytest.mark.asyncio
async def test_el_contador_no_pierde_actualizaciones(db_session: AsyncSession):
    promo = await _promo(db_session, "LOST0001")  # ilimitado
    await _bump_outside_orm(db_session, promo.id, 5)  # cinco canjes concurrentes que esta petición no ha visto

    assert await PromoCodeService.redeem_code(db_session, uuid4(), "LOST0001") == 100
    await db_session.commit()
    assert await _uses_in_db(db_session, "LOST0001") == 6


@pytest.mark.asyncio
async def test_el_mismo_usuario_en_paralelo_no_da_500_ni_credito_doble(db_session: AsyncSession, monkeypatch):
    promo = await _promo(db_session, "DUP00001")
    user = uuid4()
    assert await PromoCodeService.redeem_code(db_session, user, "DUP00001") == 100
    await db_session.commit()

    # La segunda petición pasó la comprobación «¿ya lo canjeó?» antes de que la primera insertara: la ciega.
    real_execute = db_session.execute

    class _Nada:
        def scalar(self):
            return None

    async def ciega(stmt, *args, **kwargs):
        text = str(stmt)
        if text.lstrip().upper().startswith("SELECT") and "FROM promo_code_redemptions" in text:
            return _Nada()
        return await real_execute(stmt, *args, **kwargs)

    monkeypatch.setattr(db_session, "execute", ciega)
    assert await PromoCodeService.redeem_code(db_session, user, "DUP00001") is None
    monkeypatch.undo()

    assert await CreditsService.get_balance(db_session, user) == 100  # una sola concesión
    assert await _uses_in_db(db_session, "DUP00001") == 1
    rows = (await db_session.execute(select(PromoCodeRedemption).where(PromoCodeRedemption.promo_code_id == promo.id))).scalars().all()
    assert len(rows) == 1


@pytest.mark.asyncio
async def test_un_canje_normal_sigue_funcionando_y_cuenta_un_uso(db_session: AsyncSession):
    await _promo(db_session, "OK000001", credits=150, max_uses=3)
    assert await PromoCodeService.redeem_code(db_session, uuid4(), "OK000001") == 150
    assert await PromoCodeService.redeem_code(db_session, uuid4(), "OK000001") == 150
    await db_session.commit()
    assert await _uses_in_db(db_session, "OK000001") == 2


@pytest.mark.asyncio
async def test_un_error_de_integridad_ajeno_no_se_traga_en_silencio(db_session: AsyncSession, monkeypatch):
    """Solo la unicidad del propio canje (misma persona en paralelo) vale como «no pasa nada»; otra violación
    (clave foránea, un índice distinto) es un error real y debe verse, no convertirse en un 400."""
    from sqlalchemy.exc import IntegrityError

    await _promo(db_session, "FOREIGN1")

    async def rota(*args, **kwargs):
        raise IntegrityError("INSERT ...", {}, Exception("FOREIGN KEY constraint failed"))

    monkeypatch.setattr(CreditsService, "grant_credits", rota)
    with pytest.raises(IntegrityError):
        await PromoCodeService.redeem_code(db_session, uuid4(), "FOREIGN1")
