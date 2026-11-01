"""Fase 0 del Command Center (2026-10-31): los defectos del panel que tocaban
cuentas reales, reproducidos y cerrados.

1. «Reactivar» una cuenta con borrado RGPD pendiente no cancelaba el borrado:
   la cuenta volvía 30 días y `purge_due` la purgaba igual.
2. Una cuenta que pidió el borrado y después fue suspendida se reactivaba sola
   al iniciar sesión (`restore_if_pending` no sabía de suspensiones), y
   cancelar el borrado desde RGPD también la reactivaba.
3. La 2FA solo cubría tres pestañas: Operación y Seguridad enseñaban correos e
   IP sin ella. Ahora la exige todo `/admin/*`.
4. Cancelar un borrado no dejaba fila en `admin_action_log`.
5. «Bloqueos» contaba por correo desde 3 fallos; el login bloquea por correo +
   IP desde 5 (`check_lockout`). El panel enseña ahora la misma regla.
6. Los ingresos leían `STRIPE_SECRET_KEY` con el cobro en Paddle (H.29).
"""

from __future__ import annotations

import itertools
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.security import (
    LOCKOUT_MIN_FAILURES,
    create_access_token,
    get_password_hash,
)
from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import LoginAttempt
from app.models.user import User
from app.services import account_deletion, admin_log

ADMIN = "/api/v1/admin"
_ip = itertools.count(30)


def _h(u: User) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {create_access_token(u.id)}",
        "X-Forwarded-For": f"203.0.113.{next(_ip) % 250 + 1}",
    }


@pytest.fixture
async def ana(db_session):
    u = User(
        id=uuid.uuid4(),
        email="ana.fase0@example.com",
        username="anafase0",
        hashed_password=get_password_hash("Passw0rd!"),
        display_name="Ana",
        language="es",
    )
    db_session.add(u)
    await db_session.commit()
    return u


async def _pending(db_session, user_id: uuid.UUID) -> GDPRRequest | None:
    return await db_session.scalar(
        select(GDPRRequest).where(
            GDPRRequest.user_id == user_id, GDPRRequest.request_type == "deletion"
        )
    )


# ── 1. Reactivar NO cancela el borrado pendiente (decisión del dueño, 2026-11-01) ──
#
# El 2026-10-31 esta Fase 0 decidió que «Reactivar» cancelaba un borrado pendiente.
# El dueño decidió el 2026-11-01 lo contrario («GDPR del usuario manda»): un borrado
# que pidió el propio alumno no lo deshace una acción del panel. Reactivar levanta la
# suspensión y nada más; el borrado sigue su gracia y la purga lo cumple. Si el alumno
# quiere volver, inicia sesión dentro de los 30 días (`restore_if_pending`), y si lo
# pide por correo, el dueño lo cancela desde RGPD con motivo.


@pytest.mark.asyncio
async def test_reactivar_no_cancela_el_borrado_pendiente(
    client, db_session, owner2fa, ana
):
    await account_deletion.request_deletion(db_session, ana)
    r = await client.post(
        f"{ADMIN}/users/{ana.id}/actions/reactivate",
        json={"reason": "volvió por correo"},
        headers=_h(owner2fa),
    )
    assert r.status_code == 200, r.text
    await db_session.refresh(ana)
    pending = await _pending(db_session, ana.id)
    assert ana.is_active is False  # sigue en la gracia del borrado que pidió
    assert pending is not None and pending.status == "pending"
    assert r.json()["data"]["status"] == "deletion_pending"
    # Y la purga de los 30 días lo cumple.
    assert (
        await account_deletion.purge_due(
            db_session, now=datetime.now(UTC) + timedelta(days=31)
        )
        == 1
    )
    await db_session.refresh(ana)
    assert ana.email != "ana.fase0@example.com"


# ── 2. La suspensión no se salta ──────────────────────────────────────────────


@pytest.mark.asyncio
async def test_login_en_gracia_no_reactiva_a_quien_el_dueno_suspendio(
    client, db_session, owner2fa, ana
):
    await account_deletion.request_deletion(db_session, ana)
    r = await client.post(
        f"{ADMIN}/users/{ana.id}/actions/suspend",
        json={"reason": "acoso"},
        headers=_h(owner2fa),
    )
    assert r.status_code == 200, r.text

    r = await client.post(
        "/api/v1/auth/login",
        data={"username": ana.email, "password": "Passw0rd!"},
        headers={"X-Forwarded-For": "203.0.113.250"},
    )
    assert r.status_code == 403, r.text
    await db_session.refresh(ana)
    assert ana.is_active is False
    pending = await _pending(db_session, ana.id)
    assert pending is not None and pending.status == "pending"


@pytest.mark.asyncio
async def test_cancelar_el_borrado_no_levanta_una_suspension(
    client, db_session, owner2fa, ana
):
    await account_deletion.request_deletion(db_session, ana)
    await client.post(
        f"{ADMIN}/users/{ana.id}/actions/suspend",
        json={"reason": "acoso"},
        headers=_h(owner2fa),
    )

    r = await client.post(
        f"{ADMIN}/gdpr/deletions/{ana.id}/cancel",
        json={"reason": "lo pidió por correo"},
        headers=_h(owner2fa),
    )
    assert r.status_code == 200, r.text
    assert r.json() == {
        "id": r.json()["id"],
        "status": "cancelled",
        "reactivated": False,
    }
    await db_session.refresh(ana)
    assert ana.is_active is False
    assert await admin_log.is_suspended(db_session, ana.id) is True


@pytest.mark.asyncio
async def test_reactivar_si_levanta_la_suspension_para_el_login(
    client, db_session, owner2fa, ana
):
    await client.post(
        f"{ADMIN}/users/{ana.id}/actions/suspend",
        json={"reason": "x"},
        headers=_h(owner2fa),
    )
    assert await admin_log.is_suspended(db_session, ana.id) is True
    await client.post(
        f"{ADMIN}/users/{ana.id}/actions/reactivate",
        json={"reason": "y"},
        headers=_h(owner2fa),
    )
    assert await admin_log.is_suspended(db_session, ana.id) is False


# ── 3. 2FA en todo /admin/* ──────────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "path",
    [
        "/metrics/users",
        "/ops/tutor-usage",
        "/security/auth-events",
        "/gdpr/deletions",
        "/economy/credits",
    ],
)
async def test_sin_2fa_ninguna_pestana_abre(client, owner, path):
    r = await client.get(f"{ADMIN}{path}", headers=_h(owner))
    assert r.status_code == 403
    assert r.json()["detail"] == "2fa_required"


@pytest.mark.asyncio
async def test_con_2fa_abre(client, owner2fa):
    r = await client.get(f"{ADMIN}/ops/tutor-usage", headers=_h(owner2fa))
    assert r.status_code == 200, r.text


# ── 4. Cancelar un borrado queda en el registro ──────────────────────────────


@pytest.mark.asyncio
async def test_cancelar_borrado_deja_fila_en_el_registro(
    client, db_session, owner2fa, ana
):
    await account_deletion.request_deletion(db_session, ana)
    r = await client.post(
        f"{ADMIN}/gdpr/deletions/{ana.id}/cancel",
        json={"reason": "se arrepintió"},
        headers=_h(owner2fa),
    )
    assert r.status_code == 200 and r.json()["reactivated"] is True
    fila = await db_session.scalar(
        select(AdminActionLog).where(AdminActionLog.action == "cancel_deletion")
    )
    assert fila is not None
    assert fila.actor_id == owner2fa.id and fila.target_user_id == ana.id
    assert fila.reason == "se arrepintió" and fila.data["reactivated"] is True
    # El motivo es obligatorio (dueño, 2026-11-01): sin cuerpo, 422 y la baja sigue.
    await account_deletion.request_deletion(db_session, ana)
    r = await client.post(
        f"{ADMIN}/gdpr/deletions/{ana.id}/cancel", headers=_h(owner2fa)
    )
    assert r.status_code == 422, r.text
    vivas = (await db_session.execute(
        select(GDPRRequest.id).where(
            GDPRRequest.user_id == ana.id, GDPRRequest.request_type == "deletion",
            GDPRRequest.status == "pending",
        )
    )).scalars().all()
    assert len(vivas) == 1


# ── 5. Bloqueos con la regla del login ───────────────────────────────────────


@pytest.mark.asyncio
async def test_bloqueos_siguen_la_regla_correo_mas_ip_desde_cinco(
    client, db_session, owner2fa
):
    now = datetime.now(UTC)
    # 4 fallos de una pareja: no bloqueada. 5 de otra: bloqueada. 3+3 del mismo
    # correo desde dos IP: ninguna de las dos (antes salía, por sumar 6 por correo).
    for _ in range(LOCKOUT_MIN_FAILURES - 1):
        db_session.add(
            LoginAttempt(
                email="casi@x.com", ip="10.0.0.1", success=False, created_at=now
            )
        )
    for _ in range(LOCKOUT_MIN_FAILURES):
        db_session.add(
            LoginAttempt(
                email="bloq@x.com", ip="10.0.0.2", success=False, created_at=now
            )
        )
    for ip in ("10.0.0.3", "10.0.0.4"):
        for _ in range(3):
            db_session.add(
                LoginAttempt(email="dos@x.com", ip=ip, success=False, created_at=now)
            )
    await db_session.commit()

    data = (await client.get(f"{ADMIN}/security/lockouts", headers=_h(owner2fa))).json()
    assert data["lockouts"] == [
        {
            "email": "bloq@x.com",
            "ip": "10.0.0.2",
            "failed_attempts": LOCKOUT_MIN_FAILURES,
        }
    ]
    assert data["rule"] == {"window_minutes": 15, "min_failures": LOCKOUT_MIN_FAILURES}


# ── 6. Los ingresos se rotulan por Paddle ────────────────────────────────────


@pytest.mark.asyncio
async def test_ingresos_dicen_live_solo_con_paddle_en_produccion(
    client, owner2fa, monkeypatch
):
    monkeypatch.setattr("app.core.config.settings.PADDLE_API_KEY", "pdl_live_apikey_x")
    monkeypatch.setattr("app.core.config.settings.PADDLE_ENVIRONMENT", "production")
    data = (await client.get(f"{ADMIN}/revenue/mrr", headers=_h(owner2fa))).json()
    assert (
        data["billing_provider"] == "paddle"
        and data["billing_mode"] == "live"
        and data["status"] == "live"
    )
    assert "stripe_mode" not in data

    monkeypatch.setattr("app.core.config.settings.PADDLE_ENVIRONMENT", "sandbox")
    data = (await client.get(f"{ADMIN}/revenue/churn", headers=_h(owner2fa))).json()
    assert data["billing_mode"] == "sandbox" and data["status"] == "test_mode"
