"""Carrera real contra Postgres: el bloqueo de `spend_fifo` (Pg-7).

Solo corre si `WHETZY_PG_TEST_URL` apunta a un Postgres de pruebas ya migrado
(mismo patrón que `test_streak_shop_race_pg.py`). Medido el 2026-11-06 en
PostgreSQL 16 con dos gastos de 10 sobre un saldo de 10 y una ventana de 0,5 s
entre leer el saldo y escribir el gasto: **sin** el bloqueo, los dos se aceptan
y el saldo queda en −10; **con** él, uno se acepta y el saldo queda en 0.
"""

from __future__ import annotations

import asyncio
import os
import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.economy import CreditLedger
from app.models.user import User
from app.services.economy import CreditsService

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")

pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


@pytest.mark.asyncio
async def test_dos_gastos_a_la_vez_no_dejan_el_saldo_negativo(monkeypatch: pytest.MonkeyPatch) -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=6)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    uid = uuid.uuid4()
    try:
        async with factory() as s:
            s.add(User(id=uid, email=f"pg7-{uid.hex[:8]}@example.com", username=f"pg7{uid.hex[:8]}",
                       hashed_password="x", display_name="R", language="es"))
            await s.commit()
            await CreditsService.grant_credits(s, uid, 10, "admin_adjust", ref_id="pg7")
            await s.commit()

        original = CreditsService.get_balance

        async def slow_balance(db, user_id):  # type: ignore[no-untyped-def]
            b = await original(db, user_id)
            await asyncio.sleep(0.5)  # la ventana entre leer el saldo y escribir el gasto
            return b

        monkeypatch.setattr(CreditsService, "get_balance", staticmethod(slow_balance))

        async def gastar(n: int) -> bool:
            async with factory() as s:
                ok = await CreditsService.spend_fifo(s, uid, 10, "streak_freeze", ref_id=f"pg7-{n}")
                await s.commit()
                return ok

        resultados = await asyncio.gather(gastar(1), gastar(2))
        monkeypatch.setattr(CreditsService, "get_balance", staticmethod(original))
        async with factory() as s:
            saldo = (
                await s.execute(
                    select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(CreditLedger.user_id == uid)
                )
            ).scalar()
        assert sorted(resultados) == [False, True], resultados
        assert saldo == 0
    finally:
        await engine.dispose()
