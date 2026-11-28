from __future__ import annotations

from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.main import health_ready


@pytest.mark.parametrize("environment", ["development", "test", "staging", "production"])
@pytest.mark.asyncio
async def test_readiness_uses_postgresql_without_requiring_redis(monkeypatch, environment: str) -> None:
    db = Mock()
    db.execute = AsyncMock()
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)

    assert await health_ready(db) == {"status": "ready"}
    db.execute.assert_awaited_once()


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.asyncio
async def test_readiness_fails_closed_when_postgresql_is_unavailable(
    monkeypatch, environment: str
) -> None:
    db = Mock()
    db.execute = AsyncMock(side_effect=OSError("database unavailable"))
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)

    with pytest.raises(HTTPException) as error:
        await health_ready(db)

    assert error.value.status_code == 503
    assert error.value.detail == "Database not ready"
