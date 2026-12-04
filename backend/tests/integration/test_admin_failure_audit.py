"""Owner-facing read contract for independent admin failure evidence."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from starlette.requests import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.admin_failure_audit import AdminFailureAuditMiddleware
from app.models.admin import AdminActionFailure


@pytest.mark.asyncio
async def test_owner_2fa_can_list_minimal_failure_evidence(
    client, owner2fa, db_session
) -> None:
    row = AdminActionFailure(
        request_id="admin-failure-list-01",
        method="POST",
        route="/api/v1/admin/users/{user_id}/actions/disable",
        status_code=500,
        error_type="RuntimeError",
    )
    db_session.add(row)
    await db_session.commit()

    response = await client.get(
        "/api/v1/admin/action-failures",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] >= 1
    item = next(entry for entry in payload["items"] if entry["id"] == str(row.id))
    assert item == {
        "id": str(row.id),
        "request_id": "admin-failure-list-01",
        "method": "POST",
        "route": "/api/v1/admin/users/{user_id}/actions/disable",
        "status_code": 500,
        "error_type": "RuntimeError",
        "created_at": item["created_at"],
    }
    assert "body" not in item
    assert "ip" not in item
    assert "headers" not in item


@pytest.mark.asyncio
async def test_failure_middleware_persists_only_route_template_and_correlation(
    db_session, monkeypatch: pytest.MonkeyPatch,
) -> None:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/v1/admin/users/12345/disable",
        "raw_path": b"/api/v1/admin/users/12345/disable",
        "query_string": b"email=private@example.test&token=must-not-be-saved",
        "headers": [
            (b"host", b"whetzy.test"),
            (b"authorization", b"Bearer must-not-be-saved"),
            (b"x-forwarded-for", b"203.0.113.99"),
        ],
        "client": ("203.0.113.99", 443),
        "server": ("whetzy.test", 443),
        "route": SimpleNamespace(path="/api/v1/admin/users/{user_id}/disable"),
        "state": {"request_id": "audit-minimal-001"},
    }
    request = Request(scope)

    # _record must open an independent session, but point it at this test's
    # isolated database rather than the process-global in-memory engine.
    from app.core import admin_failure_audit as audit_module

    audit_sessions = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    monkeypatch.setattr(audit_module, "AsyncSessionLocal", audit_sessions)
    await AdminFailureAuditMiddleware._record(request, 500, "RuntimeError")

    row = await db_session.scalar(
        select(AdminActionFailure).where(
            AdminActionFailure.request_id == "audit-minimal-001"
        )
    )
    assert row is not None
    assert row.method == "POST"
    assert row.route == "/api/v1/admin/users/{user_id}/disable"
    assert row.status_code == 500
    assert row.error_type == "RuntimeError"
    assert "12345" not in row.route
    assert not hasattr(row, "body")
    assert not hasattr(row, "ip")
    assert not hasattr(row, "headers")
    assert not hasattr(row, "query_string")
