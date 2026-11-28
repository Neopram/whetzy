"""Readiness must include shared controls when the environment depends on Redis."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core.config import settings


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["staging", "production"])
async def test_readiness_pings_shared_redis_in_deployed_environments(
    client,
    monkeypatch,
    environment: str,
) -> None:
    ping = AsyncMock(return_value=True)
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)
    monkeypatch.setattr(
        "app.core.shared_redis.get_shared_redis",
        lambda: SimpleNamespace(ping=ping),
    )

    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    ping.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["staging", "production"])
async def test_readiness_fails_when_shared_redis_is_unavailable(
    client,
    monkeypatch,
    environment: str,
) -> None:
    ping = AsyncMock(side_effect=OSError("redis unavailable"))
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)
    monkeypatch.setattr(
        "app.core.shared_redis.get_shared_redis",
        lambda: SimpleNamespace(ping=ping),
    )

    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Shared control store not ready"}
    ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_development_readiness_does_not_require_shared_redis(
    client,
    monkeypatch,
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

    def unexpected_redis_access():
        raise AssertionError("development readiness must not require Redis")

    monkeypatch.setattr("app.core.shared_redis.get_shared_redis", unexpected_redis_access)

    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
