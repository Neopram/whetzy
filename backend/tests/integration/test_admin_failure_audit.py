"""Owner-facing read contract for independent admin failure evidence."""

from __future__ import annotations

import uuid

import pytest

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
