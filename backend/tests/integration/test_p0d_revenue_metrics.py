"""Cifras de negocio del panel (P0-D, 2026-11-01).

- Una suscripción en prueba no ha cobrado nada: no cuenta en el MRR ni como «de pago».
- El dueño y las cuentas internas (pruebas, equipo) no son clientes.
- `status` (cobros reales o no) sale de Paddle, el raíl que cobra, no de Stripe.
"""

from __future__ import annotations

import uuid

import pytest

from app.core.config import settings
from app.core.security import create_access_token
from app.models.auth import User2FA
from app.models.user import User

ADMIN = "/api/v1/admin"


@pytest.fixture
async def owner2fa(db_session, owner):
    db_session.add(User2FA(user_id=owner.id, secret_key="JBSWY3DPEHPK3PXP", backup_codes=[], enabled=True))
    await db_session.commit()
    return owner


def _h(u: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


async def _sub(db, status: str, *, internal: bool = False, role: str = "user") -> User:
    u = User(
        id=uuid.uuid4(), email=f"m-{uuid.uuid4().hex[:8]}@example.com", username=f"m{uuid.uuid4().hex[:8]}",
        hashed_password="x", display_name="M", language="es", subscription_tier="plus",
        subscription_status=status, is_internal=internal, role=role,
    )
    db.add(u)
    await db.commit()
    return u


@pytest.fixture
async def mix(db_session, owner):
    owner.subscription_tier, owner.subscription_status = "plus", "active"
    await db_session.commit()
    await _sub(db_session, "active")
    await _sub(db_session, "active")
    await _sub(db_session, "trialing")
    await _sub(db_session, "active", internal=True)


@pytest.mark.asyncio
async def test_mrr_counts_only_active_paying_customers(client, owner2fa, mix):
    body = (await client.get(f"{ADMIN}/revenue/mrr?segment=all", headers=_h(owner2fa))).json()
    assert body["active_subscriptions"] == 2  # ni la prueba, ni el dueño, ni la interna
    assert body["trialing_subscriptions"] == 1
    assert body["mrr"] == round(2 * settings.PLAN_PRICE_PLUS_USD, 2)


@pytest.mark.asyncio
async def test_kpi_and_churn_use_the_same_definition(client, owner2fa, mix):
    kpi = (await client.get(f"{ADMIN}/kpi/dashboard?segment=all", headers=_h(owner2fa))).json()["kpis"]
    assert (kpi["paying"]["value"], kpi["registered"]["value"]) == (2, 3)  # 3: dos activas y una en prueba; sin el dueño ni la interna
    churn = (await client.get(f"{ADMIN}/revenue/churn?window=30d&segment=all", headers=_h(owner2fa))).json()
    assert churn["active_subscriptions"] == 2
    conv = (await client.get(f"{ADMIN}/revenue/conversions?range_days=30&segment=all", headers=_h(owner2fa))).json()
    assert (conv["registered"], conv["conversions"]) == (3, 2)  # fuera el dueño y la interna


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("api_key", "env", "mode", "status"),
    [("", "production", "unconfigured", "test_mode"), ("pdl_k", "sandbox", "sandbox", "test_mode"),
     ("pdl_k", "production", "live", "live")],
)
async def test_billing_status_follows_paddle(client, owner2fa, monkeypatch, api_key, env, mode, status):
    """El modo de cobro sale de Paddle (clave y entorno), como fijó #363; Stripe no decide."""
    monkeypatch.setattr(settings, "PADDLE_API_KEY", api_key)
    monkeypatch.setattr(settings, "PADDLE_ENVIRONMENT", env)
    monkeypatch.setattr(settings, "STRIPE_SECRET_KEY", "sk_live_no_decide")
    body = (await client.get(f"{ADMIN}/revenue/mrr?segment=all", headers=_h(owner2fa))).json()
    assert (body["billing_provider"], body["billing_mode"], body["status"]) == ("paddle", mode, status)


@pytest.mark.asyncio
async def test_owner_marks_an_account_internal_and_it_leaves_the_numbers(client, db_session, owner2fa):
    tester = await _sub(db_session, "active")
    before = (await client.get(f"{ADMIN}/revenue/mrr?segment=all", headers=_h(owner2fa))).json()
    r = await client.post(
        f"{ADMIN}/users/{tester.id}/actions/mark_internal", json={"reason": "cuenta de pruebas"},
        headers=_h(owner2fa),
    )
    assert r.status_code == 200, r.text
    assert r.json()["data"] == {"is_internal": True}
    after = (await client.get(f"{ADMIN}/revenue/mrr?segment=all", headers=_h(owner2fa))).json()
    assert (before["active_subscriptions"], after["active_subscriptions"]) == (1, 0)
    detail = (await client.get(f"{ADMIN}/users/{tester.id}", headers=_h(owner2fa))).json()
    assert detail["account"]["is_internal"] is True


@pytest.mark.asyncio
async def test_churn_numerator_skips_the_owner_and_internal_accounts(client, db_session, owner2fa):
    """Revisión adversaria: el denominador ya los excluía; el numerador no."""
    from datetime import UTC, datetime, timedelta

    gone = datetime.now(UTC) - timedelta(days=1)
    for internal in (False, True):
        u = await _sub(db_session, "canceled", internal=internal)
        u.subscription_expires_at = gone
    owner2fa.subscription_status, owner2fa.subscription_expires_at = "canceled", gone
    await db_session.commit()
    churn = (await client.get(f"{ADMIN}/revenue/churn?window=30d&segment=all", headers=_h(owner2fa))).json()
    assert churn["cancelled_subscriptions"] == 1
