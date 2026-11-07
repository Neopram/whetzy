"""Avisos de seguridad por correo (dueño, 2026-10-28; PR 3 del correo).

Cuando cambia algo que protege la cuenta —la verificación en dos pasos, la
contraseña— o se pide borrarla, el dueño de la cuenta recibe un aviso con «si no
fuiste tú, escribe a support@whetzy.com». Si quien lo hizo fue un tercero con la
sesión robada, el aviso es la única forma de enterarse. Un intento fallido no
avisa: no cambió nada.

No hay aviso de «correo cambiado» porque la app no permite cambiar el correo
(`PATCH /auth/me` no lo admite), ni de «dispositivo nuevo»: detectarlo pide
comparar sesiones, que es seguimiento (ADR-58), y lo decide el dueño.
"""

from __future__ import annotations

import hashlib
import secrets
import time
import uuid
from datetime import UTC, datetime, timedelta

import pyotp
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, get_password_hash
from app.models.user import User
from app.services import email as email_svc

PASSWORD = "Passw0rd!long"


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    calls: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        email_svc, "_dispatch",
        lambda to, subject, html, unsubscribe_url=None: calls.append((to, subject, html)),
    )
    return calls


async def _user(db: AsyncSession, lang: str = "es") -> User:
    uid = uuid.uuid4()
    u = User(id=uid, email=f"av{uid.hex[:8]}@example.com", username=f"av{uid.hex[:8]}",
             hashed_password=get_password_hash(PASSWORD), display_name="Ana", language=lang)
    db.add(u)
    await db.commit()
    return u


_VERSION: dict[object, int] = {}  # S-4: activar la 2FA sube jwt_version; el token viejo ya no vale


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id, jwt_version=_VERSION.get(user.id, 1))}"}


async def _enable_2fa(client: AsyncClient, user: User) -> pyotp.TOTP:
    setup = await client.post("/api/v1/auth/2fa/setup", headers=_auth(user))
    totp = pyotp.TOTP(setup.json()["secret"])
    r = await client.post("/api/v1/auth/2fa/enable", json={"totp_code": totp.now()}, headers=_auth(user))
    assert r.status_code == 200, r.text
    _VERSION[user.id] = _VERSION.get(user.id, 1) + 1
    return totp


def _aviso(sent: list[tuple[str, str, str]], to: str) -> tuple[str, str]:
    mios = [(s, h) for t, s, h in sent if t == to]
    assert len(mios) == 1, mios
    return mios[0]


async def test_activar_la_2fa_avisa(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    u = await _user(db_session)
    await _enable_2fa(client, u)
    subject, html = _aviso(sent, u.email)
    assert "dos pasos" in subject
    assert "support@whetzy.com" in html and "No fuiste tú" in html


async def test_desactivar_la_2fa_avisa_y_un_codigo_malo_no(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    u = await _user(db_session, "en")
    totp = await _enable_2fa(client, u)
    sent.clear()
    bad = await client.post("/api/v1/auth/2fa/disable", json={"code": "000000"}, headers=_auth(u))
    assert bad.status_code == 400 and sent == []
    ok = await client.post("/api/v1/auth/2fa/disable", json={"code": totp.at(time.time() + totp.interval)}, headers=_auth(u))
    assert ok.status_code == 200
    subject, html = _aviso(sent, u.email)
    assert "two-step" in subject.lower()
    assert "support@whetzy.com" in html and "wasn't you" in html.lower()


async def test_cambiar_la_contrasena_avisa_y_la_actual_mal_no(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    u = await _user(db_session)
    email, auth = u.email, _auth(u)
    bad = await client.patch("/api/v1/auth/me/password", json={"current_password": "otra-cosa-123", "new_password": "N3w!Passw0rdX"}, headers=auth)
    assert bad.status_code == 400 and sent == []
    ok = await client.patch("/api/v1/auth/me/password", json={"current_password": PASSWORD, "new_password": "N3w!Passw0rdX"}, headers=auth)
    assert ok.status_code == 200, ok.text
    subject, html = _aviso(sent, email)
    assert "contraseña" in subject.lower()
    assert "support@whetzy.com" in html


async def test_restablecer_la_contrasena_avisa(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    from app.models.password_reset import PasswordResetToken

    u = await _user(db_session)
    raw = secrets.token_urlsafe(32)
    db_session.add(PasswordResetToken(
        user_id=u.id, token_hash=hashlib.sha256(raw.encode()).hexdigest(),
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    ))
    await db_session.commit()
    email = u.email
    r = await client.post("/api/v1/auth/reset-password", json={"token": raw, "new_password": "N3w!Passw0rdX"})
    assert r.status_code == 200, r.text
    subject, _html = _aviso(sent, email)
    assert "contraseña" in subject.lower()


async def test_pedir_el_borrado_avisa_con_la_fecha_y_como_volver(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    u = await _user(db_session)
    email = u.email
    r = await client.delete("/api/v1/auth/me/account", headers=_auth(u))
    assert r.status_code == 200
    purge = r.json()["purge_after"][:10]
    subject, html = _aviso(sent, email)
    assert purge in subject or purge in html
    assert "inicia sesión" in html and "support@whetzy.com" in html


async def test_los_avisos_son_de_servicio_sin_baja(client: AsyncClient, db_session: AsyncSession, sent) -> None:
    u = await _user(db_session)
    await _enable_2fa(client, u)
    _subject, html = _aviso(sent, u.email)
    assert "Darte de baja" not in html and "Unsubscribe" not in html
