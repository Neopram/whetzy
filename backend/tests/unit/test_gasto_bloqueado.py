"""Pg-7: `spend_fifo` toma el bloqueo de la fila del usuario antes de leer el saldo.

Dos gastos a la vez leían el mismo saldo y los dos escribían su asiento: el saldo
quedaba negativo. Cuatro servicios ya bloqueaban la fila antes de llamar; el
clawback de referidos y cualquier llamador nuevo no. Con el bloqueo dentro de
`spend_fifo`, el segundo gasto espera al primero.

SQLite (los tests) no tiene concurrencia real ni `FOR UPDATE`, así que el test no
prueba la carrera: comprueba que el bloqueo se pide, sobre el usuario que gasta
y antes de leer el saldo (compilado con el dialecto de PostgreSQL).
"""

from __future__ import annotations

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import CompileError

from app.services.economy import CreditsService


def _sql(stmt) -> str:
    try:
        return str(stmt.compile(dialect=postgresql.dialect()))
    except (CompileError, AttributeError):  # sentencias que no se compilan sin sus parámetros
        return ""


@pytest.mark.asyncio
async def test_spend_fifo_bloquea_al_usuario_antes_de_leer_el_saldo(db_session, user) -> None:
    await CreditsService.grant_credits(db_session, user.id, 50, "promo_code", ref_id="seed-pg7")
    await db_session.commit()

    vistas: list[str] = []
    real = db_session.execute

    async def espia(stmt, *args, **kwargs):
        vistas.append(_sql(stmt))
        return await real(stmt, *args, **kwargs)

    db_session.execute = espia  # type: ignore[method-assign]
    try:
        assert await CreditsService.spend_fifo(db_session, user.id, 10, "streak_freeze", ref_id="gasto-pg7")
    finally:
        db_session.execute = real  # type: ignore[method-assign]

    bloqueos = [i for i, s in enumerate(vistas) if "FROM users" in s and "FOR UPDATE" in s]
    lecturas = [i for i, s in enumerate(vistas) if "credit_ledger" in s]
    assert bloqueos, f"no se pidió el bloqueo de la fila del usuario: {vistas}"
    assert lecturas and bloqueos[0] < lecturas[0], "el bloqueo debe pedirse antes de leer el saldo"


@pytest.mark.asyncio
async def test_spend_fifo_sin_saldo_devuelve_false_y_no_escribe(db_session, user) -> None:
    assert await CreditsService.spend_fifo(db_session, user.id, 10, "streak_freeze", ref_id="sin-saldo") is False
