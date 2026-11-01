"""Estado de cuenta: suspensión y borrado pendiente no se pisan (54.1).

Dos marcas independientes, `suspended_at` y una solicitud de borrado `pending`,
y una regla: la cuenta solo vuelve a estar activa cuando ninguna de las dos
sigue en pie. Antes, reactivar ignoraba el borrado pendiente (la cuenta se
purgaba igualmente a los 30 días) y cancelar el borrado levantaba una
suspensión que nadie había retirado.
"""

from __future__ import annotations

import itertools
import uuid

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.admin import GDPRRequest
from app.models.auth import User2FA
from app.services import account_deletion

USERS = "/api/v1/admin/users"
_ip = itertools.count(40)


def _h(u) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(u.id)}", "X-Forwarded-For": f"203.0.115.{next(_ip) % 250 + 1}"}


@pytest.fixture
async def owner2fa(db_session, owner):
    db_session.add(User2FA(user_id=owner.id, secret_key="JBSWY3DPEHPK3PXP", backup_codes=[], enabled=True))
    await db_session.commit()
    return owner


async def _act(client, owner, target, action):
    return await client.post(f"{USERS}/{target.id}/actions/{action}", json={"reason": "prueba"}, headers=_h(owner))


async def _cancel(client, owner, target):
    return await client.post(f"/api/v1/admin/gdpr/deletions/{target.id}/cancel", headers=_h(owner))


async def _pending(db, user_id) -> list[GDPRRequest]:
    rows = await db.execute(
        select(GDPRRequest).where(
            GDPRRequest.user_id == user_id, GDPRRequest.request_type == "deletion", GDPRRequest.status == "pending"
        )
    )
    return list(rows.scalars())


async def test_suspender_y_reactivar_sigue_funcionando(client, db_session, owner2fa, user):
    assert (await _act(client, owner2fa, user, "suspend")).status_code == 200
    await db_session.refresh(user)
    assert user.is_active is False and user.suspended_at is not None
    assert (await _act(client, owner2fa, user, "reactivate")).status_code == 200
    await db_session.refresh(user)
    assert user.is_active is True and user.suspended_at is None


async def test_reactivar_con_borrado_pendiente_se_rechaza(client, db_session, owner2fa, user):
    await account_deletion.request_deletion(db_session, user)
    r = await _act(client, owner2fa, user, "reactivate")
    assert r.status_code == 409, r.text
    assert r.json()["detail"] == "deletion_pending"
    await db_session.refresh(user)
    assert user.is_active is False
    assert len(await _pending(db_session, user.id)) == 1


async def test_cancelar_el_borrado_no_levanta_una_suspension(client, db_session, owner2fa, user):
    await account_deletion.request_deletion(db_session, user)
    assert (await _act(client, owner2fa, user, "suspend")).status_code == 200
    r = await _cancel(client, owner2fa, user)
    assert r.status_code == 200, r.text
    await db_session.refresh(user)
    assert user.is_active is False, "la suspensión sigue en pie aunque se cancele el borrado"
    assert user.suspended_at is not None
    assert await _pending(db_session, user.id) == []


async def test_cancelar_el_borrado_de_una_cuenta_no_suspendida_la_reactiva(client, db_session, owner2fa, user):
    await account_deletion.request_deletion(db_session, user)
    assert (await _cancel(client, owner2fa, user)).status_code == 200
    await db_session.refresh(user)
    assert user.is_active is True


async def test_el_login_en_gracia_no_levanta_una_suspension(db_session, owner2fa, client, user):
    await account_deletion.request_deletion(db_session, user)
    assert (await _act(client, owner2fa, user, "suspend")).status_code == 200
    await db_session.refresh(user)
    assert await account_deletion.restore_if_pending(db_session, user) is False
    await db_session.refresh(user)
    assert user.is_active is False
    assert len(await _pending(db_session, user.id)) == 1


async def test_restaurar_en_gracia_una_cuenta_no_suspendida_la_reactiva(db_session, user):
    await account_deletion.request_deletion(db_session, user)
    assert await account_deletion.restore_if_pending(db_session, user) is True
    await db_session.refresh(user)
    assert user.is_active is True


async def test_una_cuenta_inexistente_no_cambia_nada(client, owner2fa):
    r = await client.post(f"{USERS}/{uuid.uuid4()}/actions/reactivate", json={"reason": "x"}, headers=_h(owner2fa))
    assert r.status_code == 404


async def test_la_ficha_distingue_suspendida_de_borrado_pendiente(client, db_session, owner2fa, user):
    await account_deletion.request_deletion(db_session, user)
    r = await client.get(f"{USERS}/{user.id}", headers=_h(owner2fa))
    assert r.status_code == 200, r.text
    assert r.json()["account"]["status"] == "deletion_pending"
    assert (await _cancel(client, owner2fa, user)).status_code == 200
    assert (await _act(client, owner2fa, user, "suspend")).status_code == 200
    r = await client.get(f"{USERS}/{user.id}", headers=_h(owner2fa))
    assert r.json()["account"]["status"] == "suspended"
