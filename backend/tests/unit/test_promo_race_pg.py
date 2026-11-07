"""Carrera real contra Postgres: el último uso de una promoción se canjea una vez (Pg-4).

Solo corre si `WHETZY_PG_TEST_URL` apunta a un Postgres de pruebas ya migrado
(patrón de `test_streak_shop_race_pg.py`). Una promoción con `max_uses=1` y dos
cuentas que la canjean a la vez, con una ventana de 0,5 s abierta justo después
de comprobar si la cuenta ya la había canjeado: antes del arreglo pasaban las
dos y se daban dos lotes de créditos.
"""

from __future__ import annotations

import asyncio
import os
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.economy import PromoCode, PromoCodeRedemption
from app.models.user import User
from app.services.economy import PromoCodeService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")

pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _con_ventana(s: AsyncSession) -> AsyncSession:
    real = s.execute

    async def execute(stmt, *a, **k):  # type: ignore[no-untyped-def]
        r = await real(stmt, *a, **k)
        if "promo_code_redemptions" in str(stmt) and "SELECT" in str(stmt).upper():
            await asyncio.sleep(0.5)  # la ventana entre comprobar y reservar el uso
        return r

    s.execute = execute  # type: ignore[method-assign]
    return s


@pytest.mark.asyncio
async def test_el_ultimo_uso_se_canjea_una_sola_vez() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=6)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    code = f"PG4{uuid.uuid4().hex[:6].upper()}"
    uids = [uuid.uuid4(), uuid.uuid4()]
    try:
        async with factory() as s:
            for uid in uids:
                s.add(User(id=uid, email=f"pg4-{uid.hex[:8]}@example.com", username=f"pg4{uid.hex[:8]}",
                           hashed_password="x", display_name="R", language="es"))
            s.add(PromoCode(code=code, code_type="campaign", credits=50, max_uses=1, current_uses=0,
                            created_by="test"))
            await s.commit()

        async def canjear(uid: uuid.UUID) -> int | None:
            async with factory() as s:
                _con_ventana(s)
                got = await PromoCodeService.redeem_code(s, uid, code)
                await s.commit()
                return got

        resultados = await asyncio.gather(*[canjear(u) for u in uids])
        async with factory() as s:
            promo = (await s.execute(select(PromoCode).where(PromoCode.code == code))).scalar_one()
            canjes = (
                await s.execute(select(func.count(PromoCodeRedemption.id)).where(PromoCodeRedemption.promo_code_id == promo.id))
            ).scalar()
        assert sorted(r is not None for r in resultados) == [False, True], resultados
        assert canjes == 1
        assert promo.current_uses == 1
    finally:
        await engine.dispose()
