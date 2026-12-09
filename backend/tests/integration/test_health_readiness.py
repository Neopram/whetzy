"""Health and readiness contract tests using the disposable backend DB fixture.

Authored during deferred validation; this module has NOT been executed.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator

from httpx import AsyncClient

from app.core.db import get_db
from app.main import app


async def test_readiness_returns_ready_when_disposable_database_is_available(
    client: AsyncClient,
    db_session,
) -> None:
    response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


async def test_liveness_stays_ok_but_readiness_fails_when_database_is_unavailable(
    client: AsyncClient,
) -> None:
    class _UnavailableDatabase:
        async def execute(self, statement: object) -> None:
            raise RuntimeError("synthetic database outage")

    async def unavailable_db() -> AsyncGenerator[_UnavailableDatabase, None]:
        yield _UnavailableDatabase()

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = unavailable_db
    try:
        live = await client.get("/health/live")
        ready = await client.get("/health/ready")
    finally:
        if previous is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous

    assert live.status_code == 200
    assert live.json() == {"status": "ok"}
    assert ready.status_code == 503
    assert ready.json() == {"detail": "Database not ready"}
    assert "synthetic database outage" not in ready.text


async def test_legacy_health_endpoint_remains_liveness_only(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
