"""Controles multi-worker contra un Redis real del job de CI.

TEST_REDIS_URL apunta a una instancia efímera dedicada a pruebas. No se usa
REDIS_URL global para preservar el aislamiento de las suites existentes.
"""
from __future__ import annotations

import os
import uuid
from datetime import UTC, datetime

import pytest
from fastapi import Request
from redis.asyncio import Redis

TEST_REDIS_URL = os.getenv("TEST_REDIS_URL")


def _request() -> Request:
    return Request(
        {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/protected",
            "raw_path": b"/protected",
            "query_string": b"",
            "headers": [(b"host", b"test")],
            "server": ("test", 80),
            "client": ("127.0.0.1", 12345),
            "root_path": "",
        }
    )


@pytest.mark.asyncio
@pytest.mark.skipif(not TEST_REDIS_URL, reason="TEST_REDIS_URL no configurado; CI provisiona Redis")
async def test_nonce_replay_is_rejected_across_two_real_redis_clients(monkeypatch):
    from app.core import admin_auth

    first = Redis.from_url(TEST_REDIS_URL, decode_responses=True)
    second = Redis.from_url(TEST_REDIS_URL, decode_responses=True)
    nonce = uuid.uuid4().hex
    key = f"whetzy:staging:admin:nonce:{nonce}"
    try:
        await first.ping()
        await first.delete(key)
        monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "staging")
        monkeypatch.setattr(admin_auth, "get_shared_redis", lambda: first)
        accepted_first = await admin_auth._claim_nonce(_request(), nonce)

        # Otro worker tiene otra conexión/pool, pero el mismo Redis compartido.
        monkeypatch.setattr(admin_auth, "get_shared_redis", lambda: second)
        accepted_second = await admin_auth._claim_nonce(_request(), nonce)

        assert accepted_first is True
        assert accepted_second is False
        assert 0 < await first.ttl(key) <= 600
    finally:
        await first.delete(key)
        await first.aclose()
        await second.aclose()


@pytest.mark.asyncio
@pytest.mark.skipif(not TEST_REDIS_URL, reason="TEST_REDIS_URL no configurado; CI provisiona Redis")
async def test_daily_llm_budget_is_shared_by_two_real_redis_clients(monkeypatch):
    from app.services.ai import provider as provider_module
    from app.services.ai.provider import GuardedProvider, NullProvider

    first_client = Redis.from_url(TEST_REDIS_URL, decode_responses=True)
    second_client = Redis.from_url(TEST_REDIS_URL, decode_responses=True)
    today = datetime.now(UTC).date().isoformat()
    key = f"whetzy:staging:llm:daily_calls:{today}"
    try:
        await first_client.ping()
        await first_client.delete(key)
        monkeypatch.setattr("app.core.config.settings.ENVIRONMENT", "staging")

        first = GuardedProvider(NullProvider(), None, daily_limit=1)
        second = GuardedProvider(NullProvider(), None, daily_limit=1)

        monkeypatch.setattr(provider_module, "get_shared_redis", lambda: first_client)
        allowed_first = await first._take_budget()
        monkeypatch.setattr(provider_module, "get_shared_redis", lambda: second_client)
        allowed_second = await second._take_budget()

        assert allowed_first is True
        assert allowed_second is False
        assert 0 < await first_client.ttl(key) <= 86_400
        assert await first_client.get(key) == "2"
    finally:
        await first_client.delete(key)
        await first_client.aclose()
        await second_client.aclose()
