"""Autenticación HMAC de las peticiones de administración por script (22.15 fase 3; H2, auditoría 2026-11).

Qué se fija aquí: la clave en claro (`X-Admin-Key`) no abre nada en NINGÚN entorno; la firma cubre método, ruta, query y
cuerpo; la repetición y la caducidad se rechazan; y `scripts/admin_request.py` firma exactamente lo que el servidor
comprueba.
"""

from __future__ import annotations

import importlib.util
import json
import secrets
import time
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI, Header, Request
from httpx import ASGITransport, AsyncClient

from app.core import admin_auth
from app.core.admin_auth import _seen_nonces, verify_signed_admin_request
from app.core.admin_signing import sign_request
from tests.admin_signer import AdminSigner

ADMIN_KEY = "test-admin-secret-key-for-hmac"
BASE = "http://test"

app = FastAPI()


async def _guard(
    request: Request,
    x_admin_timestamp: str = Header(default=""),
    x_admin_nonce: str = Header(default=""),
    x_admin_signature: str = Header(default=""),
) -> None:
    await verify_signed_admin_request(request, x_admin_timestamp, x_admin_nonce, x_admin_signature)


@app.get("/protected", dependencies=[Depends(_guard)])
async def protected_get() -> dict[str, bool]:
    return {"ok": True}


@app.post("/protected", dependencies=[Depends(_guard)])
async def protected_post(request: Request) -> dict[str, int]:
    return {"len": len(await request.body())}


@pytest.fixture(autouse=True)
def _clear_nonces():
    _seen_nonces.clear()
    yield
    _seen_nonces.clear()


@pytest.fixture
def _set_admin_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "development")


def _client() -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url=BASE)


@pytest.mark.asyncio
async def test_valid_signature_is_accepted(_set_admin_key):
    async with _client() as c:
        r = await c.get("/protected", auth=AdminSigner(ADMIN_KEY))
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_valid_signature_with_query_and_body(_set_admin_key):
    async with _client() as c:
        r = await c.post("/protected?credits=10", content=b'{"a": 1}', auth=AdminSigner(ADMIN_KEY))
    assert r.status_code == 200 and r.json() == {"len": 8}


@pytest.mark.asyncio
async def test_wrong_key_is_rejected(_set_admin_key):
    async with _client() as c:
        r = await c.get("/protected", auth=AdminSigner("wrong-key"))
    assert r.status_code == 401 and r.json()["detail"] == "Invalid signature"


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["development", "staging", "production"])
async def test_plain_key_never_opens_anything(monkeypatch, environment):
    """La clave correcta en claro se rechaza en todos los entornos, no solo en producción."""
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", environment)
    async with _client() as c:
        r = await c.get("/protected", headers={"X-Admin-Key": ADMIN_KEY})
    assert r.status_code == 401 and r.json()["detail"] == "HMAC signature required"


@pytest.mark.asyncio
async def test_unsigned_request_is_rejected(_set_admin_key):
    async with _client() as c:
        r = await c.get("/protected")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_without_a_configured_key_nothing_opens(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", "")
    async with _client() as c:
        r = await c.get("/protected", auth=AdminSigner(""))
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_tampering_with_the_query_invalidates_the_signature(_set_admin_key):
    """La versión anterior solo firmaba método y ruta: `?credits=10` se podía cambiar por `?credits=9999`."""
    headers = sign_request(ADMIN_KEY, "GET", "/protected", query="credits=10")
    async with _client() as c:
        r = await c.get("/protected?credits=9999", headers=headers)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_tampering_with_the_body_invalidates_the_signature(_set_admin_key):
    headers = sign_request(ADMIN_KEY, "POST", "/protected", body=b'{"credits": 10}')
    async with _client() as c:
        r = await c.post("/protected", content=b'{"credits": 9999}', headers=headers)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_a_signature_is_bound_to_method_and_path(_set_admin_key):
    headers = sign_request(ADMIN_KEY, "GET", "/protected")
    async with _client() as c:
        r = await c.post("/protected", headers=headers)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_expired_timestamp_is_rejected(_set_admin_key):
    headers = sign_request(ADMIN_KEY, "GET", "/protected", timestamp=int(time.time()) - 600)
    async with _client() as c:
        r = await c.get("/protected", headers=headers)
    assert r.status_code == 401 and "Timestamp" in r.json()["detail"]


@pytest.mark.asyncio
async def test_replayed_nonce_is_rejected(_set_admin_key):
    headers = sign_request(ADMIN_KEY, "GET", "/protected")
    async with _client() as c:
        first = await c.get("/protected", headers=headers)
        second = await c.get("/protected", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 401 and second.json()["detail"] == "Nonce already used"


@pytest.mark.asyncio
async def test_a_bad_signature_does_not_burn_the_nonce(_set_admin_key):
    """Quien no tiene la clave no puede gastar nonces ajenos: la firma se comprueba antes de registrarlos."""
    nonce = secrets.token_hex(16)
    bad = sign_request("wrong-key", "GET", "/protected", nonce=nonce)
    good = sign_request(ADMIN_KEY, "GET", "/protected", nonce=nonce)
    async with _client() as c:
        assert (await c.get("/protected", headers=bad)).status_code == 401
        assert (await c.get("/protected", headers=good)).status_code == 200


@pytest.mark.asyncio
async def test_a_non_ascii_signature_is_a_401_not_a_500(_set_admin_key):
    """`hmac.compare_digest` revienta con `str` no ASCII: una cabecera con un byte alto daba 500 sin autenticar."""
    headers: dict[str, str | bytes] = dict(sign_request(ADMIN_KEY, "GET", "/protected"))
    headers["X-Admin-Signature"] = ("é" * 64).encode("latin-1")  # bytes: httpx no deja pasar `str` no ASCII
    async with _client() as c:
        r = await c.get("/protected", headers=headers)
    assert r.status_code == 401 and r.json()["detail"] == "Invalid signature"


@pytest.mark.asyncio
async def test_short_nonce_is_rejected(_set_admin_key):
    headers = sign_request(ADMIN_KEY, "GET", "/protected", nonce="corto")
    async with _client() as c:
        r = await c.get("/protected", headers=headers)
    assert r.status_code == 400 and r.json()["detail"] == "Nonce too short"


@pytest.mark.asyncio
async def test_oversized_nonce_is_rejected_before_claiming_storage(_set_admin_key, monkeypatch):
    headers = sign_request(ADMIN_KEY, "GET", "/protected", nonce="n" * 129)

    async def unexpected_claim(*args, **kwargs):
        raise AssertionError("an oversized nonce must not reach the replay store")

    monkeypatch.setattr(admin_auth, "_claim_nonce", unexpected_claim)
    async with _client() as c:
        response = await c.get("/protected", headers=headers)

    assert response.status_code == 400
    assert response.json()["detail"] == "Nonce too long"


@pytest.mark.asyncio
async def test_the_script_signs_what_the_server_verifies(_set_admin_key):
    """`scripts/admin_request.py` y el servidor comparten `admin_signing`: una divergencia se vería aquí."""
    path = Path(__file__).resolve().parents[3] / "scripts" / "admin_request.py"
    spec = importlib.util.spec_from_file_location("admin_request", path)
    module = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    body = json.dumps({"track_id": "track01"})

    headers, raw = module.build_request("POST", f"{BASE}/protected?x=1", ADMIN_KEY, body)

    async with _client() as c:
        r = await c.post("/protected?x=1", content=raw, headers=headers)
    assert r.status_code == 200


class _SharedNonceStore:
    def __init__(self) -> None:
        self.values: set[str] = set()
        self.calls: list[tuple[str, bool, int]] = []

    async def set(self, key: str, value: str, *, nx: bool, ex: int):
        self.calls.append((key, nx, ex))
        if nx and key in self.values:
            return None
        self.values.add(key)
        return True


@pytest.mark.asyncio
async def test_production_nonce_is_claimed_atomically_in_shared_redis(monkeypatch):
    """Dos workers simulados comparten el mismo SET NX y solo uno acepta el nonce."""
    store = _SharedNonceStore()
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "production")
    monkeypatch.setattr(admin_auth, "get_shared_redis", lambda: store)
    headers = sign_request(ADMIN_KEY, "GET", "/protected", nonce="shared-nonce-0001")

    async with _client() as c:
        first = await c.get("/protected", headers=headers)
        second = await c.get("/protected", headers=headers)

    assert first.status_code == 200
    assert second.status_code == 401
    assert store.calls == [
        ("whetzy:production:admin:nonce:shared-nonce-0001", True, 600),
        ("whetzy:production:admin:nonce:shared-nonce-0001", True, 600),
    ]


@pytest.mark.asyncio
async def test_production_admin_auth_fails_closed_when_redis_is_unavailable(monkeypatch):
    class _Unavailable:
        async def set(self, *args, **kwargs):
            raise OSError("redis unavailable")

    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "production")
    monkeypatch.setattr(admin_auth, "get_shared_redis", lambda: _Unavailable())
    headers = sign_request(ADMIN_KEY, "GET", "/protected", nonce="shared-nonce-0002")

    async with _client() as c:
        response = await c.get("/protected", headers=headers)

    assert response.status_code == 503
    assert response.json()["detail"] == "Admin replay protection unavailable"
    assert "shared-nonce-0002" not in _seen_nonces
