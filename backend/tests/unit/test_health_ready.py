from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.main import health_ready


@pytest.mark.asyncio
async def test_development_readiness_checks_database_without_requiring_redis(monkeypatch) -> None:
    db = Mock()
    db.execute = AsyncMock()
    monkeypatch.setattr(settings, "ENVIRONMENT", "development")

    def unexpected_redis():
        raise AssertionError("development must not require shared Redis")

    monkeypatch.setattr("app.core.shared_redis.get_shared_redis", unexpected_redis)

    assert await health_ready(db) == {"status": "ready"}
    db.execute.assert_awaited_once()


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.asyncio
async def test_production_readiness_checks_shared_redis_after_database(
    monkeypatch, environment: str
) -> None:
    db = Mock()
    db.execute = AsyncMock()
    redis = Mock()
    redis.ping = AsyncMock(return_value=True)
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)
    monkeypatch.setattr("app.core.shared_redis.get_shared_redis", lambda: redis)

    assert await health_ready(db) == {"status": "ready"}
    db.execute.assert_awaited_once()
    redis.ping.assert_awaited_once()


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.asyncio
async def test_readiness_fails_closed_when_shared_redis_is_unavailable(
    monkeypatch, environment: str
) -> None:
    db = Mock()
    db.execute = AsyncMock()
    redis = Mock()
    redis.ping = AsyncMock(side_effect=OSError("redis unavailable"))
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)
    monkeypatch.setattr("app.core.shared_redis.get_shared_redis", lambda: redis)

    with pytest.raises(HTTPException) as error:
        await health_ready(db)

    assert error.value.status_code == 503
    assert error.value.detail == "Shared control store not ready"
    redis.ping.assert_awaited_once()


@pytest.mark.asyncio
async def test_readiness_stops_at_database_failure(monkeypatch) -> None:
    db = Mock()
    db.execute = AsyncMock(side_effect=OSError("database unavailable"))
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    redis = Mock()
    redis.ping = AsyncMock()
    monkeypatch.setattr("app.core.shared_redis.get_shared_redis", lambda: redis)

    with pytest.raises(HTTPException) as error:
        await health_ready(db)

    assert error.value.status_code == 503
    assert error.value.detail == "Database not ready"
    redis.ping.assert_not_awaited()
