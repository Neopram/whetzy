"""Carrera real contra Postgres: dos `subscription.*` a la vez no dejan un estado viejo (Pg-2).

Solo corre si `WHETZY_PG_TEST_URL` apunta a un Postgres de pruebas ya migrado
(patrón de `test_streak_shop_race_pg.py`). Paddle no garantiza el orden de
entrega. `_is_stale` lee el último `occurred_at` aplicado y después el receptor
aplica el evento: si un evento viejo y uno nuevo llegan a la vez, los dos pasan
la comprobación, y si el viejo confirma el último deja su estado.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import time
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.v1.endpoints import webhooks
from app.core.config import settings
from app.core.db import get_db
from app.main import app
from app.models.user import User

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
SECRET = "pdl_ntfset_test_secret"
PLUS = "pri_plus_test"

pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _body(event_type: str, data: dict, occurred_at: datetime) -> bytes:
    return json.dumps({
        "event_id": f"evt_{uuid.uuid4().hex}", "event_type": event_type,
        "occurred_at": occurred_at.isoformat(), "notification_id": "ntf", "data": data,
    }).encode()


def _sign(body: bytes) -> str:
    ts = int(time.time())
    return f"ts={ts};h1=" + hmac.new(SECRET.encode(), f"{ts}:".encode() + body, hashlib.sha256).hexdigest()


def _sub(uid: uuid.UUID, sub_id: str, status: str) -> dict:
    ends = (datetime.now(UTC) + timedelta(days=30)).isoformat()
    return {
        "id": sub_id, "status": status, "items": [{"price": {"id": PLUS}}],
        "current_billing_period": {"starts_at": datetime.now(UTC).isoformat(), "ends_at": ends},
        "scheduled_change": None, "custom_data": {"user_id": str(uid)},
        "canceled_at": datetime.now(UTC).isoformat() if status == "canceled" else None,
    }


@pytest.mark.asyncio
async def test_un_evento_viejo_que_confirma_el_ultimo_no_pisa_al_nuevo(monkeypatch: pytest.MonkeyPatch) -> None:
    assert PG_URL is not None
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(settings, "PADDLE_PRICE_PLUS", PLUS)
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_TOLERANCE_SECONDS", 30)
    engine = create_async_engine(PG_URL, pool_size=8)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _override():  # una sesión por petición, como en producción
        async with factory() as s:
            yield s

    app.dependency_overrides[get_db] = _override
    uid = uuid.uuid4()
    sub_id = f"sub_pg2_{uid.hex[:8]}"
    t0 = datetime.now(UTC)
    try:
        async with factory() as s:
            s.add(User(id=uid, email=f"pg2-{uid.hex[:8]}@example.com", username=f"pg2{uid.hex[:8]}",
                       hashed_password="x", display_name="R", language="es"))
            await s.commit()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
            alta = _body("subscription.created", _sub(uid, sub_id, "active"), t0 - timedelta(minutes=2))
            assert (await c.post("/api/v1/webhooks/paddle", content=alta,
                                 headers={"Paddle-Signature": _sign(alta)})).status_code == 200

            real = webhooks._is_stale

            async def lento(db, entity_id, occurred_at, user_id=None):  # type: ignore[no-untyped-def]
                stale = await real(db, entity_id, occurred_at, user_id)
                # El viejo sale de la comprobación el último y confirma el último.
                await asyncio.sleep(0.8 if occurred_at < t0 - timedelta(seconds=30) else 0.1)
                return stale

            monkeypatch.setattr(webhooks, "_is_stale", lento)
            viejo = _body("subscription.updated", _sub(uid, sub_id, "active"), t0 - timedelta(minutes=1))
            nuevo = _body("subscription.canceled", _sub(uid, sub_id, "canceled"), t0)
            respuestas = await asyncio.gather(
                c.post("/api/v1/webhooks/paddle", content=viejo, headers={"Paddle-Signature": _sign(viejo)}),
                c.post("/api/v1/webhooks/paddle", content=nuevo, headers={"Paddle-Signature": _sign(nuevo)}),
            )
        assert [r.status_code for r in respuestas] == [200, 200]
        async with factory() as s:
            user = await s.get(User, uid)
        assert user is not None
        assert user.subscription_status == "canceled" and user.is_premium is False, (
            user.subscription_status, user.is_premium)
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()



@pytest.mark.asyncio
async def test_new_subscription_creation_replaces_current_and_stale_old_cancel_is_ignored(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert PG_URL is not None
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_SECRET", SECRET)
    monkeypatch.setattr(settings, "PADDLE_PRICE_PLUS", PLUS)
    monkeypatch.setattr(settings, "PADDLE_PRICE_PRO", "pri_pro_test")
    monkeypatch.setattr(settings, "PADDLE_WEBHOOK_TOLERANCE_SECONDS", 30)
    engine = create_async_engine(PG_URL, pool_size=8)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def _override():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override
    uid = uuid.uuid4()
    old_id, new_id = f"sub_old_{uid.hex[:6]}", f"sub_new_{uid.hex[:6]}"
    t0 = datetime.now(UTC)
    try:
        async with factory() as session:
            session.add(User(
                id=uid,
                email=f"pg2-switch-{uid.hex[:8]}@example.com",
                username=f"pg2switch{uid.hex[:8]}",
                hashed_password="x",
                display_name="R",
                language="es",
            ))
            await session.commit()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            old_created = _body("subscription.created", _sub(uid, old_id, "active"), t0)
            assert (await client.post(
                "/api/v1/webhooks/paddle",
                content=old_created,
                headers={"Paddle-Signature": _sign(old_created)},
            )).status_code == 200

            new_created = _body(
                "subscription.created",
                {**_sub(uid, new_id, "active"), "items": [{"price": {"id": "pri_pro_test"}}]},
                t0 + timedelta(seconds=30),
            )
            assert (await client.post(
                "/api/v1/webhooks/paddle",
                content=new_created,
                headers={"Paddle-Signature": _sign(new_created)},
            )).status_code == 200

            late_old_cancel = _body(
                "subscription.canceled",
                _sub(uid, old_id, "canceled"),
                t0 + timedelta(seconds=20),
            )
            assert (await client.post(
                "/api/v1/webhooks/paddle",
                content=late_old_cancel,
                headers={"Paddle-Signature": _sign(late_old_cancel)},
            )).status_code == 200

        async with factory() as session:
            user = await session.get(User, uid)
        assert user is not None
        assert user.paddle_subscription_id == new_id
        assert user.subscription_tier == "pro"
        assert user.is_premium is True
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
