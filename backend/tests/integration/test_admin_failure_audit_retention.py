"""Retention contract for independent administrative failure evidence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.admin import AdminActionFailure
from app.services.periodic import purge_security_logs


@pytest.mark.asyncio
async def test_admin_failure_evidence_expires_after_published_90_day_window(
    db_session,
) -> None:
    now = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    expired = AdminActionFailure(
        request_id="expired-admin-failure",
        method="POST",
        route="/api/v1/admin/test",
        status_code=500,
        error_type="RuntimeError",
        created_at=now - timedelta(days=91),
    )
    recent = AdminActionFailure(
        request_id="recent-admin-failure",
        method="POST",
        route="/api/v1/admin/test",
        status_code=503,
        error_type="http_5xx",
        created_at=now - timedelta(days=89),
    )
    db_session.add_all([expired, recent])
    await db_session.flush()

    result = await purge_security_logs(db_session, now=now)
    await db_session.flush()

    remaining = (
        await db_session.execute(
            select(AdminActionFailure).order_by(AdminActionFailure.request_id)
        )
    ).scalars().all()

    assert result["admin_action_failures"] == 1
    assert [row.request_id for row in remaining] == ["recent-admin-failure"]
