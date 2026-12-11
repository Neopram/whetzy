"""Independent persistence contract for failed admin request evidence."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from starlette.requests import Request
from starlette.responses import Response

from app.core.admin_failure_audit import AdminFailureAuditMiddleware


class _FakeSession:
    def __init__(self, sink, *, fail_commit=False):
        self.sink = sink
        self.fail_commit = fail_commit

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return None

    def add(self, row):
        self.sink.append(row)

    async def commit(self):
        if self.fail_commit:
            raise RuntimeError("audit database unavailable")


def _request():
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/admin/users/secret-id/actions/disable",
        "headers": [],
        "query_string": b"token=must-not-be-recorded",
        "server": ("test", 80),
        "client": ("127.0.0.1", 1234),
        "scheme": "http",
        "root_path": "",
        "route": SimpleNamespace(path="/api/v1/admin/users/{user_id}/actions/disable"),
    }
    request = Request(scope)
    request.state.request_id = "admin-failure-test-01"
    return request


@pytest.mark.asyncio
async def test_unhandled_admin_exception_is_recorded_in_separate_session(monkeypatch):
    from app.core import db

    sink = []
    monkeypatch.setattr(db, "AsyncSessionLocal", lambda: _FakeSession(sink))
    middleware = AdminFailureAuditMiddleware(app=None)

    async def fail(_request):
        raise RuntimeError("message is deliberately not retained")

    with pytest.raises(RuntimeError, match="deliberately not retained"):
        await middleware.dispatch(_request(), fail)

    assert len(sink) == 1
    row = sink[0]
    assert row.request_id == "admin-failure-test-01"
    assert row.method == "POST"
    assert row.route == "/api/v1/admin/users/{user_id}/actions/disable"
    assert row.status_code == 500
    assert row.error_type == "RuntimeError"


@pytest.mark.asyncio
async def test_admin_5xx_response_is_recorded_but_4xx_is_not(monkeypatch):
    from app.core import db

    sink = []
    monkeypatch.setattr(db, "AsyncSessionLocal", lambda: _FakeSession(sink))
    middleware = AdminFailureAuditMiddleware(app=None)

    async def unavailable(_request):
        return Response(status_code=503)

    async def rejected(_request):
        return Response(status_code=403)

    await middleware.dispatch(_request(), unavailable)
    await middleware.dispatch(_request(), rejected)

    assert len(sink) == 1
    assert sink[0].status_code == 503
    assert sink[0].error_type == "http_5xx"


@pytest.mark.asyncio
async def test_audit_database_failure_does_not_mask_admin_error(monkeypatch):
    from app.core import db

    sink = []
    monkeypatch.setattr(
        db, "AsyncSessionLocal", lambda: _FakeSession(sink, fail_commit=True)
    )
    middleware = AdminFailureAuditMiddleware(app=None)

    async def unavailable(_request):
        return Response(status_code=503)

    response = await middleware.dispatch(_request(), unavailable)
    assert response.status_code == 503
    assert len(sink) == 1
