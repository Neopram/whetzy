"""Ciclo de vida de una cuenta: suspensión, borrado pendiente y purga (P0-A, 2026-11-01).

Regla del dueño: manda la decisión GDPR del alumno. Reactivar levanta la
suspensión y nada más; recuperar la cuenta durante la gracia cancela el borrado
pero no una suspensión; la purga no mira la suspensión; lo purgado no se toca.
Cada test fija uno de los fallos que encontró el diagnóstico (B1–B5, B15).
"""

from __future__ import annotations

import itertools
import uuid
from datetime import UTC, datetime, timedelta

import pyotp
import pytest
from sqlalchemy import select

from app.core.security import create_access_token, get_password_hash
from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import User2FA
from app.models.user import User
from app.services import account_deletion, account_lifecycle

AUTH = "/api/v1/auth"
USERS = "/api/v1/admin/users"
SECRET = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
_ip = itertools.count(1)


def _h(token: str | None = None) -> dict[str, str]:
    headers = {"X-Forwarded-For": f"192.0.2.{next(_ip) % 250 + 1}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


@pytest.fixture
async def owner2fa(db_session, owner):
    db_session.add(User2FA(user_id=owner.id, secret_key=SECRET, backup_codes=[], enabled=True))
    await db_session.commit()
    return owner


@pytest.fixture
async def eva(db_session):
    u = User(
        id=uuid.uuid4(), email="eva.ciclo@example.com", username="evaciclo",
        hashed_password=get_password_hash("Passw0rd!"), display_name="Eva", language="es",
    )
    db_session.add(u)
    await db_session.commit()
    return u


async def _act(client, owner, target, action, reason="prueba"):
    return await client.post(
        f"{USERS}/{target.id}/actions/{action}", json={"reason": reason}, headers=_h(create_access_token(owner.id))
    )


async def _statuses(db, user_id) -> list[str]:
    rows = await db.execute(
        select(GDPRRequest.status).where(GDPRRequest.user_id == user_id, GDPRRequest.request_type == "deletion")
    )
    return sorted(rows.scalars().all())


async def _login(client, user):
    return await client.post(f"{AUTH}/login", data={"username": user.email, "password": "Passw0rd!"}, headers=_h())


# ── B1: una cuenta suspendida no se des-suspende recuperando su borrado ──────


@pytest.mark.asyncio
async def test_b1_suspended_with_pending_deletion_cannot_log_in_or_cancel(client, db_session, owner2fa, eva):
    await account_deletion.request_deletion(db_session, eva)
    assert (await _act(client, owner2fa, eva, "suspend")).status_code == 200

    r = await _login(client, eva)

    assert r.status_code == 403
    await db_session.refresh(eva)
    assert eva.is_active is False
    assert eva.suspended_at is not None
    assert await _statuses(db_session, eva.id) == ["pending"]  # el borrado sigue su curso


# ── B2: una contraseña sola no cancela un borrado si hay 2FA ─────────────────


@pytest.mark.asyncio
async def test_b2_restore_waits_for_the_second_factor(client, db_session, eva):
    db_session.add(User2FA(user_id=eva.id, secret_key=SECRET, backup_codes=[], enabled=True))
    await db_session.commit()
    await account_deletion.request_deletion(db_session, eva)

    first = await _login(client, eva)
    assert first.status_code == 200, first.text
    mfa_token = first.json()["mfa_token"]
    await db_session.refresh(eva)
    assert eva.is_active is False
    assert await _statuses(db_session, eva.id) == ["pending"]

    bad = await client.post(f"{AUTH}/2fa/login", json={"mfa_token": mfa_token, "code": "000000"}, headers=_h())
    assert bad.status_code == 400
    assert await _statuses(db_session, eva.id) == ["pending"]

    ok = await client.post(
        f"{AUTH}/2fa/login", json={"mfa_token": mfa_token, "code": pyotp.TOTP(SECRET).now()}, headers=_h()
    )
    assert ok.status_code == 200, ok.text
    await db_session.refresh(eva)
    assert eva.is_active is True
    assert await _statuses(db_session, eva.id) == ["cancelled"]


@pytest.mark.asyncio
async def test_password_login_without_2fa_still_restores_within_grace(client, db_session, eva):
    await account_deletion.request_deletion(db_session, eva)
    r = await _login(client, eva)
    assert r.status_code == 200, r.text
    await db_session.refresh(eva)
    assert eva.is_active is True
    assert await _statuses(db_session, eva.id) == ["cancelled"]


# ── B4: reactivar no cancela el borrado y la purga sigue ─────────────────────


@pytest.mark.asyncio
async def test_b4_reactivate_lifts_suspension_but_not_the_deletion(client, db_session, owner2fa, eva):
    await account_deletion.request_deletion(db_session, eva)
    await _act(client, owner2fa, eva, "suspend")

    r = await _act(client, owner2fa, eva, "reactivate")

    assert r.status_code == 200, r.text
    assert r.json()["data"]["status"] == "deletion_pending"
    await db_session.refresh(eva)
    assert eva.suspended_at is None
    assert eva.is_active is False  # sigue en la gracia del borrado que pidió
    assert await _statuses(db_session, eva.id) == ["pending"]

    for req in (await db_session.execute(select(GDPRRequest).where(GDPRRequest.user_id == eva.id))).scalars():
        req.created_at = datetime.now(UTC) - timedelta(days=31)
    await db_session.commit()
    assert await account_deletion.purge_due(db_session) == 1


@pytest.mark.asyncio
async def test_purge_does_not_wait_for_a_suspension(db_session, eva):
    await account_deletion.request_deletion(db_session, eva)
    await account_lifecycle.suspend(db_session, eva, "fraude")
    await db_session.commit()
    for req in (await db_session.execute(select(GDPRRequest).where(GDPRRequest.user_id == eva.id))).scalars():
        req.created_at = datetime.now(UTC) - timedelta(days=31)
    await db_session.commit()

    assert await account_deletion.purge_due(db_session) == 1
    await db_session.refresh(eva)
    assert eva.suspended_reason is None  # lo escribió el titular sobre la persona
    assert (await account_lifecycle.account_state(db_session, eva)).label == "purged"


# ── B5: lo purgado no se suspende ni se reactiva ─────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["reactivate", "suspend"])
async def test_b5_purged_account_cannot_change_state(client, db_session, owner2fa, eva, action):
    await account_deletion.request_deletion(db_session, eva)
    for req in (await db_session.execute(select(GDPRRequest).where(GDPRRequest.user_id == eva.id))).scalars():
        req.created_at = datetime.now(UTC) - timedelta(days=31)
    await db_session.commit()
    await account_deletion.purge_due(db_session)

    r = await _act(client, owner2fa, eva, action)

    assert r.status_code == 409
    assert r.json()["detail"] == "account_purged"
    await db_session.refresh(eva)
    assert eva.is_active is False


# ── B3: cancelar desde el panel exige 2FA y motivo, y queda registrado ───────


@pytest.mark.asyncio
async def test_b3_owner_cancel_requires_2fa(client, db_session, owner, eva):
    await account_deletion.request_deletion(db_session, eva)
    r = await client.post(
        f"/api/v1/admin/gdpr/deletions/{eva.id}/cancel", json={"reason": "lo pidió por correo"},
        headers={**_h(create_access_token(owner.id)), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "2fa_required"
    assert await _statuses(db_session, eva.id) == ["pending"]


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [{}, {"reason": "   "}])
async def test_b3_owner_cancel_requires_a_reason(client, db_session, owner2fa, eva, body):
    await account_deletion.request_deletion(db_session, eva)
    r = await client.post(
        f"/api/v1/admin/gdpr/deletions/{eva.id}/cancel", json=body, headers={**_h(owner2fa.token), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 422
    assert await _statuses(db_session, eva.id) == ["pending"]


@pytest.mark.asyncio
async def test_b3_owner_cancel_is_logged_and_keeps_a_suspension(client, db_session, owner2fa, eva):
    await account_deletion.request_deletion(db_session, eva)
    await _act(client, owner2fa, eva, "suspend")

    r = await client.post(
        f"/api/v1/admin/gdpr/deletions/{eva.id}/cancel", json={"reason": "lo pidió por correo"},
        headers={**_h(owner2fa.token), "Idempotency-Key": str(uuid.uuid4())},
    )

    assert r.status_code == 200, r.text
    assert r.json()["reactivated"] is False  # sigue suspendida
    await db_session.refresh(eva)
    assert eva.is_active is False
    assert await _statuses(db_session, eva.id) == ["cancelled"]
    log = (await db_session.execute(
        select(AdminActionLog).where(AdminActionLog.action == "cancel_deletion")
    )).scalars().all()
    assert [(row.target_user_id, row.reason) for row in log] == [(eva.id, "lo pidió por correo")]


# ── B15: el panel distingue suspensión de borrado pendiente ──────────────────


@pytest.mark.asyncio
async def test_b15_admin_shows_deletion_pending_not_suspended(client, db_session, owner2fa, eva):
    await account_deletion.request_deletion(db_session, eva)
    token = create_access_token(owner2fa.id)

    listing = await client.get(f"{USERS}?q=evaciclo", headers=_h(token))
    detail = await client.get(f"{USERS}/{eva.id}", headers=_h(token))

    assert listing.status_code == 200, listing.text
    assert [i["status"] for i in listing.json()["items"]] == ["deletion_pending"]
    assert detail.json()["account"]["status"] == "deletion_pending"


@pytest.mark.parametrize(
    ("suspended", "pending", "purged", "label", "active"),
    [
        (False, False, False, "active", True),
        (True, False, False, "suspended", False),
        (False, True, False, "deletion_pending", False),
        (True, True, False, "suspended_deletion_pending", False),
        (True, True, True, "purged", False),
    ],
)
def test_state_labels(suspended, pending, purged, label, active):
    state = account_lifecycle.AccountState(suspended, pending, purged)
    assert state.label == label
    assert state.active is active
