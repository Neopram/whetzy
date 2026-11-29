"""Owner-only manual review for cross-provider billing conflicts."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.models.admin import AdminActionLog
from app.models.payment_provider_event import BillingProviderEvent


def _event(user_id: uuid.UUID, *, status: str = "manual_review") -> BillingProviderEvent:
    return BillingProviderEvent(
        provider="revenuecat",
        event_id=f"evt_{uuid.uuid4().hex}",
        event_type="INITIAL_PURCHASE",
        user_id=user_id,
        entity_id="transaction-manual-review",
        occurred_at=datetime.now(UTC),
        status=status,
    )


@pytest.mark.asyncio
async def test_owner_can_list_and_mark_manual_review_event(client, owner2fa, user, db_session):
    event = _event(user.id)
    db_session.add(event)
    await db_session.commit()
    await db_session.refresh(event)

    headers = {"Authorization": f"Bearer {owner2fa.token}"}
    response = await client.get(
        "/api/v1/admin/billing/provider-events?event_status=manual_review",
        headers=headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["events"][0]["id"] == str(event.id)
    assert body["events"][0]["event_id"] == event.event_id
    assert "payload" not in body["events"][0]

    reviewed = await client.post(
        f"/api/v1/admin/billing/provider-events/{event.id}/review",
        json={"reason": "revisado; conciliación externa realizada fuera de Whetzy"},
        headers=headers,
    )
    assert reviewed.status_code == 200, reviewed.text
    assert reviewed.json()["status"] == "reviewed"

    await db_session.refresh(event)
    assert event.status == "reviewed"
    log = await db_session.scalar(
        select(AdminActionLog).where(
            AdminActionLog.action == "review_billing_provider_event",
            AdminActionLog.target_user_id == user.id,
        )
    )
    assert log is not None
    assert log.actor_id == owner2fa.id
    assert log.reason == "revisado; conciliación externa realizada fuera de Whetzy"
    assert log.data["event_id"] == event.event_id


@pytest.mark.asyncio
async def test_owner_without_two_factor_cannot_read_or_review_billing_events(
    client, owner, db_session
):
    event = _event(owner.id)
    db_session.add(event)
    await db_session.commit()
    headers = {"Authorization": f"Bearer {owner.token}"}

    listed = await client.get("/api/v1/admin/billing/provider-events", headers=headers)
    reviewed = await client.post(
        f"/api/v1/admin/billing/provider-events/{event.id}/review",
        json={"reason": "intento sin segundo factor"},
        headers=headers,
    )
    assert listed.status_code == 403
    assert listed.json()["detail"] == "2fa_required"
    assert reviewed.status_code == 403
    assert reviewed.json()["detail"] == "2fa_required"
    await db_session.refresh(event)
    assert event.status == "manual_review"


@pytest.mark.asyncio
async def test_non_owner_cannot_read_or_review_billing_events(client, user, db_session):
    event = _event(user.id)
    db_session.add(event)
    await db_session.commit()

    headers = {"Authorization": f"Bearer {user.token}"}
    listed = await client.get("/api/v1/admin/billing/provider-events", headers=headers)
    reviewed = await client.post(
        f"/api/v1/admin/billing/provider-events/{event.id}/review",
        json={"reason": "no autorizado"},
        headers=headers,
    )
    assert listed.status_code == 403
    assert reviewed.status_code == 403
    await db_session.refresh(event)
    assert event.status == "manual_review"


@pytest.mark.asyncio
async def test_reviewing_an_already_reviewed_event_conflicts(client, owner2fa, user, db_session):
    event = _event(user.id, status="reviewed")
    db_session.add(event)
    await db_session.commit()

    response = await client.post(
        f"/api/v1/admin/billing/provider-events/{event.id}/review",
        json={"reason": "doble revisión"},
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert response.status_code == 409
