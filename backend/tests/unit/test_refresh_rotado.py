"""S-3: el refresh se rota en cada uso y reutilizar uno viejo cierra la sesión.

Hasta el 2026-11-06 el refresh era un JWT de 30 días sin estado: quien lo copiaba
(copia del navegador, log, dispositivo robado) podía seguir refrescando sin que
nadie lo notara, y el dueño legítimo tampoco se enteraba. Ahora cada sesión
guarda el `jti` vigente; un refresh se cambia por otro y el anterior solo vale
30 s (dos pestañas que refrescan a la vez). Pasado ese margen, reutilizar uno
viejo revoca la sesión.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_refresh_token, create_session, get_password_hash
from app.models.auth import UserSession
from app.models.user import User

PASSWORD = "Passw0rd!long"


async def _user(db: AsyncSession) -> User:
    uid = uuid.uuid4()
    u = User(id=uid, email=f"rt{uid.hex[:8]}@example.com", username=f"rt{uid.hex[:8]}",
             hashed_password=get_password_hash(PASSWORD), display_name="RT", language="es")
    db.add(u)
    await db.commit()
    return u


async def _login(client: AsyncClient, user: User) -> dict:
    client.cookies.clear()
    r = await client.post("/api/v1/auth/login", data={"username": user.email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return r.json()


async def _refresh(client: AsyncClient, token: str):
    client.cookies.clear()
    return await client.post("/api/v1/auth/refresh", json={"refresh_token": token})


def _jti(token: str) -> str | None:
    return jwt.decode(token, options={"verify_signature": False}).get("jti")


async def _atrasar(db: AsyncSession, sid: str, segundos: int) -> None:
    """Hace que la última rotación haya ocurrido hace `segundos`."""
    await db.execute(update(UserSession).where(UserSession.id == uuid.UUID(sid))
                     .values(refreshed_at=datetime.now(UTC) - timedelta(seconds=segundos)))
    await db.commit()


def _sid(token: str) -> str:
    return str(jwt.decode(token, options={"verify_signature": False})["sid"])


@pytest.mark.asyncio
async def test_cada_refresh_trae_otro_y_el_nuevo_funciona(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    t0 = await _login(client, user)
    assert _jti(t0["refresh_token"])
    r1 = await _refresh(client, t0["refresh_token"])
    assert r1.status_code == 200, r1.text
    t1 = r1.json()
    assert _jti(t1["refresh_token"]) and _jti(t1["refresh_token"]) != _jti(t0["refresh_token"])
    assert (await _refresh(client, t1["refresh_token"])).status_code == 200


@pytest.mark.asyncio
async def test_reutilizar_un_refresh_viejo_fuera_de_la_gracia_cierra_la_sesion(
    client: AsyncClient, db_session: AsyncSession
):
    user = await _user(db_session)
    t0 = await _login(client, user)
    sid = _sid(t0["refresh_token"])
    t1 = (await _refresh(client, t0["refresh_token"])).json()
    await _atrasar(db_session, sid, 120)

    robado = await _refresh(client, t0["refresh_token"])  # alguien reusa el viejo
    assert robado.status_code == 401

    db_session.expire_all()
    fila = (await db_session.execute(select(UserSession).where(UserSession.id == uuid.UUID(sid)))).scalar_one()
    assert fila.revoked is True
    # El refresh vigente también muere: no se sabe cuál de los dos está en manos del ladrón.
    assert (await _refresh(client, t1["refresh_token"])).status_code == 401


@pytest.mark.asyncio
async def test_dentro_de_la_gracia_el_viejo_vale_y_no_cierra_nada(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    t0 = await _login(client, user)
    sid = _sid(t0["refresh_token"])
    t1 = (await _refresh(client, t0["refresh_token"])).json()

    otra_pestana = await _refresh(client, t0["refresh_token"])  # misma ventana, segundos después
    assert otra_pestana.status_code == 200, otra_pestana.text
    assert _jti(otra_pestana.json()["refresh_token"]) == _jti(t1["refresh_token"])

    db_session.expire_all()
    fila = (await db_session.execute(select(UserSession).where(UserSession.id == uuid.UUID(sid)))).scalar_one()
    assert fila.revoked is False


@pytest.mark.asyncio
async def test_un_refresh_de_antes_del_cambio_se_acepta_una_vez_y_entra_en_la_cadena(
    client: AsyncClient, db_session: AsyncSession
):
    user = await _user(db_session)
    sid = await create_session(user.id, "203.0.113.5", "viejo", db_session)  # sesión sin jti guardado
    viejo = create_refresh_token(user.id, jwt_version=user.jwt_version, sid=sid)  # sin claim jti
    assert _jti(viejo) is None

    r = await _refresh(client, viejo)
    assert r.status_code == 200, r.text
    assert _jti(r.json()["refresh_token"])
    await _atrasar(db_session, str(sid), 120)
    assert (await _refresh(client, viejo)).status_code == 401


@pytest.mark.asyncio
async def test_un_refresh_legacy_sin_sid_se_rechaza_sin_emitir_otro(
    client: AsyncClient, db_session: AsyncSession
):
    user = await _user(db_session)
    viejo = create_refresh_token(user.id, jwt_version=user.jwt_version)
    assert jwt.decode(viejo, options={"verify_signature": False}).get("sid") is None

    r = await _refresh(client, viejo)
    assert r.status_code == 401
    assert r.json() == {"detail": "Invalid refresh token"}
    assert "set-cookie" not in r.headers


@pytest.mark.asyncio
async def test_un_refresh_de_otra_sesion_con_jti_inventado_no_vale(client: AsyncClient, db_session: AsyncSession):
    user = await _user(db_session)
    t0 = await _login(client, user)
    sid = uuid.UUID(_sid(t0["refresh_token"]))
    falso = create_refresh_token(user.id, jwt_version=user.jwt_version, sid=sid, jti="f" * 32)
    assert (await _refresh(client, falso)).status_code == 401


@pytest.mark.asyncio
async def test_la_gracia_solo_vale_para_el_refresh_inmediatamente_anterior(
    client: AsyncClient, db_session: AsyncSession
):
    user = await _user(db_session)
    t0 = await _login(client, user)
    sid = uuid.UUID(_sid(t0["refresh_token"]))
    assert (await _refresh(client, t0["refresh_token"])).status_code == 200  # rotó hace un instante
    ajeno = create_refresh_token(user.id, jwt_version=user.jwt_version, sid=sid, jti="a" * 32)
    assert (await _refresh(client, ajeno)).status_code == 401
