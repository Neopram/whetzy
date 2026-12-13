"""Request-correlated admin audit contract and safe client-supplied ID handling."""
from __future__ import annotations

import pytest
from sqlalchemy import select

from app.models.admin import AdminActionLog


@pytest.mark.asyncio
async def test_committed_admin_action_is_correlated_and_exposes_result(
    client, owner2fa, user, db_session
) -> None:
    request_id = "admin-action-test-20261129_01"
    headers = {
        "Authorization": f"Bearer {owner2fa.token}",
        "X-Request-ID": request_id,
        "Idempotency-Key": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    }
    response = await client.post(
        f"/api/v1/admin/users/{user.id}/actions/mark_internal",
        json={"reason": "verify request-correlated audit"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.headers["X-Request-ID"] == request_id

    row = (
        await db_session.execute(
            select(AdminActionLog)
            .where(AdminActionLog.action == "mark_internal")
            .order_by(AdminActionLog.id.desc())
        )
    ).scalars().first()
    assert row is not None
    assert row.result == "success"
    assert row.request_id == request_id

    log_response = await client.get(
        "/api/v1/admin/action-log",
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert log_response.status_code == 200, log_response.text
    item = next(entry for entry in log_response.json()["items"] if entry["id"] == row.id)
    assert item["result"] == "success"
    assert item["request_id"] == request_id


@pytest.mark.asyncio
async def test_oversized_client_request_id_is_replaced_before_persistence(
    client, owner2fa, user, db_session
) -> None:
    supplied = "x" * 65
    response = await client.post(
        f"/api/v1/admin/users/{user.id}/actions/mark_internal",
        json={"reason": "verify oversized request id is rejected"},
        headers={
            "Authorization": f"Bearer {owner2fa.token}",
            "X-Request-ID": supplied,
            "Idempotency-Key": "3fa85f64-5717-4562-b3fc-2c963f66afa7",
        },
    )
    assert response.status_code == 200, response.text
    generated = response.headers["X-Request-ID"]
    assert generated != supplied
    assert len(generated) == 36

    row = (
        await db_session.execute(
            select(AdminActionLog)
            .where(AdminActionLog.action == "mark_internal")
            .order_by(AdminActionLog.id.desc())
        )
    ).scalars().first()
    assert row is not None
    assert row.request_id == generated
    assert row.result == "success"
