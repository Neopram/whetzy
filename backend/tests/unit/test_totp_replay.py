"""Un código TOTP vale una sola vez (RFC 6238 §5.2).

Hasta el 2026-11-06 `verify_2fa` guardaba `last_used` pero nunca lo comparaba: un código visto por encima del
hombro, en un phishing en tiempo real o en un log valía otra vez durante toda su ventana (±30 s con `valid_window=1`).
"""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime

import pyotp
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import enable_2fa, get_password_hash, setup_2fa, verify_2fa
from app.models.user import User


async def _user_with_secret(db: AsyncSession) -> tuple[User, pyotp.TOTP]:
    uid = uuid.uuid4()
    u = User(id=uid, email=f"tr{uid.hex[:8]}@example.com", username=f"tr{uid.hex[:8]}",
             hashed_password=get_password_hash("Passw0rd!long"), display_name="TR", language="es")
    db.add(u)
    await db.commit()
    setup = await setup_2fa(u.id, db=db)
    return u, pyotp.TOTP(setup["secret"])


def _code_for_step(totp: pyotp.TOTP, offset: int) -> str:
    return totp.at(int(time.time() // totp.interval + offset) * totp.interval)


@pytest.mark.asyncio
async def test_el_mismo_codigo_no_vale_dos_veces(db_session: AsyncSession):
    user, totp = await _user_with_secret(db_session)
    code = _code_for_step(totp, 0)
    assert await enable_2fa(user.id, code, db=db_session) is True
    assert await verify_2fa(user.id, code, db_session) is False  # el de activar ya está gastado


@pytest.mark.asyncio
async def test_un_codigo_nuevo_si_vale_y_luego_no_se_repite(db_session: AsyncSession):
    user, totp = await _user_with_secret(db_session)
    assert await enable_2fa(user.id, _code_for_step(totp, -1), db=db_session) is True
    nuevo = _code_for_step(totp, 0)
    assert await verify_2fa(user.id, nuevo, db_session) is True
    assert await verify_2fa(user.id, nuevo, db_session) is False


@pytest.mark.asyncio
async def test_un_codigo_de_un_paso_anterior_al_ultimo_aceptado_no_vale(db_session: AsyncSession):
    """La regla es monótona: tras aceptar el paso n, ni el n ni uno anterior."""
    user, totp = await _user_with_secret(db_session)
    assert await enable_2fa(user.id, _code_for_step(totp, 0), db=db_session) is True
    assert await verify_2fa(user.id, _code_for_step(totp, 1), db_session) is True
    assert await verify_2fa(user.id, _code_for_step(totp, 0), db_session) is False
    assert await verify_2fa(user.id, _code_for_step(totp, -1), db_session) is False


@pytest.mark.asyncio
async def test_un_codigo_con_bytes_no_ascii_es_false_no_excepcion(db_session: AsyncSession):
    user, totp = await _user_with_secret(db_session)
    assert await enable_2fa(user.id, _code_for_step(totp, 0), db=db_session) is True
    assert await verify_2fa(user.id, "é" * 6, db_session) is False


@pytest.mark.asyncio
async def test_un_codigo_de_respaldo_sigue_valiendo_aunque_se_gastara_el_totp(db_session: AsyncSession):
    user, totp = await _user_with_secret(db_session)
    from sqlalchemy import select

    from app.models.auth import User2FA

    row = (await db_session.execute(select(User2FA).where(User2FA.user_id == user.id))).scalar_one()
    assert row.backup_codes, "setup_2fa debe haber guardado los códigos de respaldo"
    # Los de respaldo se guardan hasheados: el test crea uno conocido y lo registra como lo haría setup.
    import hashlib

    row.backup_codes = [hashlib.sha256(b"deadbeef").hexdigest()]
    await db_session.commit()
    assert await enable_2fa(user.id, _code_for_step(totp, 0), db=db_session) is True
    assert await verify_2fa(user.id, "deadbeef", db_session) is True
    assert await verify_2fa(user.id, "deadbeef", db_session) is False  # de un solo uso


@pytest.mark.asyncio
async def test_rehacer_el_alta_con_otro_secreto_reinicia_el_ultimo_paso_aceptado(db_session: AsyncSession):
    """`last_used` era del secreto anterior: con un secreto nuevo no puede rechazar su primer código."""
    from sqlalchemy import select, update

    from app.models.auth import User2FA

    user, totp = await _user_with_secret(db_session)
    futuro = datetime.fromtimestamp(time.time() + 3600, UTC)
    await db_session.execute(update(User2FA).where(User2FA.user_id == user.id).values(last_used=futuro))
    await db_session.commit()

    nuevo = await setup_2fa(user.id, db=db_session)  # el alta se rehace (la 2FA seguía sin activar)
    row = (await db_session.execute(select(User2FA).where(User2FA.user_id == user.id))).scalar_one()
    assert row.last_used is None
    assert await enable_2fa(user.id, _code_for_step(pyotp.TOTP(nuevo["secret"]), 0), db=db_session) is True
    del totp
