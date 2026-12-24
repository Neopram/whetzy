"""Autenticación y administración endurecidas (P0-B, 2026-11-01).

Cada test fija un fallo del diagnóstico:

- B8: revocar una sesión no cortaba nada (los tokens no nombraban sesión);
- B10: `/2fa/verify` y `/2fa/disable` dejaban probar códigos sin bloqueo;
- B11: el bloqueo del login usaba la IP del proxy, la misma para todos;
- escrituras sensibles del panel: segundo factor y fila en `admin_action_log`;
- `X-Admin-Key`: comparación en tiempo constante y registro sin la clave.
"""

from __future__ import annotations

import itertools
import logging
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.core.security import create_access_token, get_password_hash
from app.models.admin import AdminActionLog
from app.models.auth import LoginAttempt, User2FA, UserSession
from app.models.user import User
from tests.admin_signer import AdminSigner

AUTH = "/api/v1/auth"
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
_ip = itertools.count(1)


def _xff(ip: str | None = None) -> dict[str, str]:
    return {"X-Forwarded-For": ip or f"198.51.100.{next(_ip) % 250 + 1}"}


@pytest.fixture
async def ana(db_session):
    u = User(
        id=uuid.uuid4(), email="ana.p0b@example.com", username="anap0b",
        hashed_password=get_password_hash("Passw0rd!"), display_name="Ana", language="es",
    )
    db_session.add(u)
    await db_session.commit()
    return u


async def _login(client, user, ip: str | None = None):
    return await client.post(
        f"{AUTH}/login", data={"username": user.email, "password": "Passw0rd!"}, headers=_xff(ip)
    )


def _bearer(token: str, ip: str | None = None) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", **_xff(ip)}


async def _fail_attempts(db, email: str, ip: str, n: int) -> None:
    now = datetime.now(UTC)
    db.add_all([LoginAttempt(email=email, ip=ip, success=False, created_at=now) for _ in range(n)])
    await db.commit()


# ── B8: revocar una sesión la cierra de verdad ───────────────────────────────


@pytest.mark.asyncio
async def test_b8_revoking_a_session_cuts_its_access_and_refresh(client, db_session, ana):
    first = (await _login(client, ana)).json()
    second = (await _login(client, ana)).json()
    sessions = (await client.get(f"{AUTH}/sessions", headers=_bearer(second["access_token"]))).json()
    assert len(sessions) == 2

    # La sesión del primer login: la más antigua de las dos.
    oldest = min(sessions, key=lambda s: s["created_at"])["id"]
    r = await client.post(f"{AUTH}/sessions/{oldest}/revoke", headers=_bearer(second["access_token"]))
    assert r.status_code == 200

    me = await client.get(f"{AUTH}/me", headers=_bearer(first["access_token"]))
    assert (me.status_code, me.json()["detail"]) == (401, "Session revoked")
    refresh = await client.post(f"{AUTH}/refresh", json={"refresh_token": first["refresh_token"]}, headers=_xff())
    assert refresh.status_code == 401
    # La otra sesión sigue viva.
    assert (await client.get(f"{AUTH}/me", headers=_bearer(second["access_token"]))).status_code == 200


@pytest.mark.asyncio
async def test_b8_refresh_keeps_the_session(client, db_session, ana):
    tokens = (await _login(client, ana)).json()
    renewed = await client.post(f"{AUTH}/refresh", json={"refresh_token": tokens["refresh_token"]}, headers=_xff())
    assert renewed.status_code == 200, renewed.text

    [session] = (await db_session.execute(select(UserSession).where(UserSession.user_id == ana.id))).scalars()
    session.revoked = True
    await db_session.commit()
    # El access renovado pertenece a la misma sesión: se corta con ella.
    me = await client.get(f"{AUTH}/me", headers=_bearer(renewed.json()["access_token"]))
    assert me.status_code == 401


@pytest.mark.asyncio
async def test_b8_tokens_without_sid_still_work(client, ana):
    """Los tokens emitidos antes del cambio no nombran sesión: valen hasta caducar."""
    me = await client.get(f"{AUTH}/me", headers=_bearer(create_access_token(ana.id)))
    assert me.status_code == 200


@pytest.mark.asyncio
async def test_b8_logout_closes_every_listed_session(client, db_session, ana):
    tokens = (await _login(client, ana)).json()
    await _login(client, ana)
    r = await client.post(f"{AUTH}/logout", headers=_bearer(tokens["access_token"]))
    assert r.status_code == 200
    rows = (await db_session.execute(select(UserSession.revoked).where(UserSession.user_id == ana.id))).scalars()
    assert list(rows) == [True, True]


# ── B10: los códigos con sesión abierta cuentan para el bloqueo ──────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ["/2fa/verify", "/2fa/disable"])
async def test_b10_wrong_codes_count_and_lock(client, db_session, ana, endpoint):
    db_session.add(User2FA(user_id=ana.id, secret_key=SECRET, backup_codes=[], enabled=True))
    await db_session.commit()
    ip = "203.0.113.10"
    token = create_access_token(ana.id)

    r = await client.post(f"{AUTH}{endpoint}", json={"code": "000000"}, headers=_bearer(token, ip))
    assert r.status_code == 400
    failed = (await db_session.execute(
        select(LoginAttempt).where(LoginAttempt.email == ana.email, LoginAttempt.success.is_(False))
    )).scalars().all()
    assert [a.ip for a in failed] == [ip]

    await _fail_attempts(db_session, ana.email, ip, 8)  # 9 fallos: 16 s de espera
    r = await client.post(f"{AUTH}{endpoint}", json={"code": "000000"}, headers=_bearer(token, ip))
    assert r.status_code == 429


# ── B11: el bloqueo es por la IP del cliente, no la del proxy ────────────────


@pytest.mark.asyncio
async def test_b11_lockout_uses_the_client_ip(client, db_session, ana):
    await _fail_attempts(db_session, ana.email, "203.0.113.66", 8)

    assert (await _login(client, ana, ip="203.0.113.66")).status_code == 429
    # Otra persona (otra IP) con la contraseña correcta entra: el atacante no
    # puede dejar fuera al dueño de un correo desde detrás del mismo proxy.
    assert (await _login(client, ana, ip="203.0.113.77")).status_code == 200


# ── Escrituras sensibles del panel: 2FA y registro ───────────────────────────


@pytest.fixture
async def owner2fa(db_session, owner):
    db_session.add(User2FA(user_id=owner.id, secret_key=SECRET, backup_codes=[], enabled=True))
    session = UserSession(
        user_id=owner.id,
        fingerprint="c" * 64,
        ip="127.0.0.1",
        user_agent="p0b-admin-session",
        device_name="P0B admin session",
    )
    db_session.add(session)
    await db_session.commit()
    await db_session.refresh(session)
    owner.token = create_access_token(owner.id, jwt_version=owner.jwt_version, sid=session.id)
    return owner


@pytest.mark.asyncio
async def test_promo_batch_is_logged_without_the_codes(client, db_session, owner2fa):
    key = str(uuid.uuid4())
    r = await client.post(
        "/api/v1/admin/promo/batch?code_type=campaign&credits=50&count=2&reason=campa%C3%B1a%20oto%C3%B1o",
        headers={**_bearer(owner2fa.token), "Idempotency-Key": key},
    )
    assert r.status_code == 200, r.text
    [row] = (await db_session.execute(
        select(AdminActionLog).where(AdminActionLog.action == "promo_batch")
    )).scalars().all()
    assert (row.actor_id, row.reason, row.data["count"]) == (owner2fa.id, "campaña otoño", 2)
    assert row.data == {
        "code_type": "campaign",
        "credits": 50,
        "count": 2,
        "max_uses": 1,
        "campaign_id": None,
        "expires_days": None,
    }
    assert not any(code in str(row.data) for code in r.json()["codes"])
    assert row.ip is not None

    action_log = await client.get(
        "/api/v1/admin/action-log",
        headers=_bearer(owner2fa.token),
    )
    assert action_log.status_code == 200
    [public_row] = [item for item in action_log.json()["items"] if item["action"] == "promo_batch"]
    assert public_row["data"] == {"count": 2}
    assert not any(code in str(public_row["data"]) for code in r.json()["codes"])


@pytest.mark.asyncio
async def test_email_test_logs_without_the_address(client, db_session, owner2fa, monkeypatch):
    from app.services import email as email_svc

    monkeypatch.setattr(email_svc, "_send_now", lambda to, subject, html: "test")
    r = await client.post(
        "/api/v1/admin/email/test?to=otra.persona@example.com",
        headers={**_bearer(owner2fa.token), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 200, r.text
    [row] = (await db_session.execute(
        select(AdminActionLog).where(AdminActionLog.action == "email_test")
    )).scalars().all()
    assert row.data == {"to_self": False, "provider": "test"}  # sin la dirección ajena


# ── Peticiones de script firmadas (H2): la clave en claro ya no abre nada y no se escribe en el registro ────────


@pytest.mark.asyncio
async def test_admin_key_use_is_logged_without_the_key(client, monkeypatch, caplog):
    key = "clave-admin-de-prueba-p0b"
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", key)
    caplog.set_level(logging.INFO, logger="whetzy.admin_key")

    plain = await client.post("/api/v1/content/qa", json={}, headers={"X-Admin-Key": key, **_xff("192.0.2.9")})
    signed = await client.post("/api/v1/content/qa", json={}, headers=_xff("192.0.2.9"), auth=AdminSigner(key))

    assert plain.status_code == 401  # ni la clave correcta en claro
    assert signed.status_code != 401
    messages = [r.getMessage() for r in caplog.records if r.name == "whetzy.admin_key"]
    assert [m.split()[0] for m in messages] == ["admin_signed_rejected", "admin_signed_ok"]
    assert "reason=plain_key_not_accepted" in messages[0]
    assert all("path=/api/v1/content/qa" in m and "ip=192.0.2.9" in m for m in messages)
    assert not any(key in m for m in messages)


@pytest.mark.asyncio
async def test_admin_key_never_opens_without_a_configured_key(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", "")
    plain = await client.post("/api/v1/content/qa", json={}, headers={"X-Admin-Key": ""})
    firmada_con_clave_vacia = await client.post("/api/v1/content/qa", json={}, auth=AdminSigner(""))
    assert plain.status_code == 403
    assert firmada_con_clave_vacia.status_code == 403


@pytest.mark.asyncio
async def test_b8_refresh_keeps_a_used_session_out_of_the_90_day_purge(client, db_session, ana):
    """Revisión adversaria: nadie movía `last_activity`; la purga de 90 días
    borraba la sesión de quien la usa a diario y con ella cortaba su token."""
    from datetime import timedelta

    from app.services.periodic import purge_security_logs

    tokens = (await _login(client, ana)).json()
    [session] = (await db_session.execute(select(UserSession).where(UserSession.user_id == ana.id))).scalars()
    session.last_activity = datetime.now(UTC) - timedelta(days=91)
    await db_session.commit()

    r = await client.post(f"{AUTH}/refresh", json={"refresh_token": tokens["refresh_token"]}, headers=_xff())
    assert r.status_code == 200, r.text
    deleted = await purge_security_logs(db_session)
    assert deleted["user_sessions"] == 0
    assert (await client.get(f"{AUTH}/me", headers=_bearer(r.json()["access_token"]))).status_code == 200


@pytest.mark.asyncio
async def test_b8_suspending_closes_the_listed_sessions(client, db_session, ana, owner2fa):
    await _login(client, ana)
    r = await client.post(
        f"/api/v1/admin/users/{ana.id}/actions/suspend",
        json={"reason": "fraude"},
        headers={
            **_bearer(owner2fa.token),
            "Idempotency-Key": str(uuid.uuid4()),
        },
    )
    assert r.status_code == 200, r.text
    rows = (await db_session.execute(select(UserSession.revoked).where(UserSession.user_id == ana.id))).scalars()
    assert list(rows) == [True]
