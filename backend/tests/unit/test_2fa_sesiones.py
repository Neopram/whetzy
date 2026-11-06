"""S-4: activar la 2FA corta las demás sesiones y reemite la de quien la activa.

Hasta el 2026-11-06 activar la 2FA no tocaba `jwt_version`: una sesión robada
antes de activarla seguía abierta y sin segundo factor. Ahora el alta sube la
versión, revoca las sesiones registradas y devuelve tokens nuevos (cookies y
cuerpo, este último para el puente de iOS) para que quien activa no salga.
"""

from __future__ import annotations

import uuid

import pyotp
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_session,
    get_password_hash,
)
from app.models.auth import UserSession
from app.models.user import User

PASSWORD = "Passw0rd!long"


async def _user(db: AsyncSession) -> User:
    uid = uuid.uuid4()
    u = User(id=uid, email=f"s4{uid.hex[:8]}@example.com", username=f"s4{uid.hex[:8]}",
             hashed_password=get_password_hash(PASSWORD), display_name="S4", language="es")
    db.add(u)
    await db.commit()
    return u


async def _enable(client: AsyncClient, user: User):
    old = {"Authorization": f"Bearer {create_access_token(user.id, jwt_version=user.jwt_version)}"}
    setup = await client.post("/api/v1/auth/2fa/setup", headers=old)
    assert setup.status_code == 200, setup.text
    totp = pyotp.TOTP(setup.json()["secret"])
    r = await client.post("/api/v1/auth/2fa/enable", json={"totp_code": totp.now()}, headers=old)
    return old, r


@pytest.mark.asyncio
async def test_activar_la_2fa_corta_el_token_anterior(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    old, r = await _enable(client, user)
    assert r.status_code == 200, r.text
    client.cookies.clear()
    assert (await client.get("/api/v1/auth/me", headers=old)).status_code == 401


@pytest.mark.asyncio
async def test_quien_activa_recibe_una_sesion_nueva_que_funciona(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    _, r = await _enable(client, user)
    body = r.json()
    assert body["message"] == "2FA enabled successfully"
    assert body["access_token"] and body["refresh_token"]
    assert "whetzy_access" in r.cookies
    client.cookies.clear()
    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200


@pytest.mark.asyncio
async def test_el_refresh_anterior_deja_de_valer(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    stale = create_refresh_token(user.id, jwt_version=user.jwt_version)
    _, r = await _enable(client, user)
    assert r.status_code == 200
    client.cookies.clear()
    out = await client.post("/api/v1/auth/refresh", json={"refresh_token": stale})
    assert out.status_code == 401


@pytest.mark.asyncio
async def test_un_codigo_malo_no_corta_nada(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    old = {"Authorization": f"Bearer {create_access_token(user.id, jwt_version=user.jwt_version)}"}
    await client.post("/api/v1/auth/2fa/setup", headers=old)
    bad = await client.post("/api/v1/auth/2fa/enable", json={"totp_code": "000000"}, headers=old)
    assert bad.status_code == 400
    client.cookies.clear()
    assert (await client.get("/api/v1/auth/me", headers=old)).status_code == 200
    row = (await db_session.execute(select(User.jwt_version).where(User.id == user.id))).scalar_one()
    assert row == 1


@pytest.mark.asyncio
async def test_las_sesiones_registradas_quedan_revocadas_y_solo_vive_la_nueva(
    client: AsyncClient, db_session: AsyncSession
):
    user = await _user(db_session)
    uid = user.id
    viejas = [await create_session(uid, "203.0.113.9", "robada", db_session) for _ in range(2)]
    _, r = await _enable(client, user)
    assert r.status_code == 200, r.text

    db_session.expire_all()
    filas = (await db_session.execute(select(UserSession).where(UserSession.user_id == uid))).scalars().all()
    vivas = [f for f in filas if not f.revoked]
    assert len(filas) == 3 and len(vivas) == 1
    assert str(vivas[0].id) not in {str(v) for v in viejas}
