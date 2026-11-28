from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.core import shared_redis


def test_shared_redis_pool_is_reused_and_has_bounded_socket_timeouts(monkeypatch) -> None:
    calls: list[tuple[str, dict]] = []

    class FakeRedis:
        @staticmethod
        def from_url(url: str, **kwargs):
            calls.append((url, kwargs))
            return object()

    monkeypatch.setattr(shared_redis, "Redis", FakeRedis)
    monkeypatch.setattr(shared_redis.settings, "REDIS_URL", "redis://redis.test:6379/0")
    monkeypatch.setattr(shared_redis, "_client", None)

    first = shared_redis.get_shared_redis()
    second = shared_redis.get_shared_redis()

    assert first is second
    assert calls == [
        (
            "redis://redis.test:6379/0",
            {
                "decode_responses": True,
                "socket_connect_timeout": 2.0,
                "socket_timeout": 2.0,
                "health_check_interval": 30,
                "max_connections": 20,
            },
        )
    ]


@pytest.mark.asyncio
async def test_close_shared_redis_closes_and_clears_the_worker_pool(monkeypatch) -> None:
    client = type("FakeClient", (), {"aclose": AsyncMock()})()
    monkeypatch.setattr(shared_redis, "_client", client)

    await shared_redis.close_shared_redis()

    client.aclose.assert_awaited_once()
    assert shared_redis._client is None
