"""HTTP readiness contract: PostgreSQL is the only mandatory shared store."""
from __future__ import annotations

import pytest

from app.core.config import settings


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["development", "staging", "production"])
async def test_readiness_route_does_not_depend_on_redis(
    client, monkeypatch, environment: str
) -> None:
    monkeypatch.setattr(settings, "ENVIRONMENT", environment)

    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
