"""Integrated Owner journey: permission gate, plan mutation and durable audit event.

The browser-facing contract remains in frontend/e2e/admin.spec.ts. This database
integration test ties the privileged mutation to the persisted entitlement and
the separately readable admin_action_log, and proves rejected actors leave no
business or audit side effect.
"""
from __future__ import annotations

import itertools

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.admin import AdminActionLog
from app.models.user import User

USERS = "/api/v1/admin/users"
ACTION_LOG = "/api/v1/admin/action-log"
_ip = itertools.count(70)


def _headers(actor: User) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {create_access_token(actor.id)}",
        "X-Forwarded-For": f"203.0.113.{next(_ip) % 250 + 1}",
    }


async def test_owner_grants_plan_and_audit_log_exposes_the_same_committed_action(
    client, db_session, owner2fa, ana
) -> None:
    reason = "QA-16 integrated owner journey"
    response = await client.post(
        f"{USERS}/{ana.id}/actions/grant_plan",
        json={"reason": reason, "tier": "pro", "days": 30},
        headers=_headers(owner2fa),
    )
    assert response.status_code == 200, response.text
    assert response.json()["ok"] is True
    assert response.json()["action"] == "grant_plan"

    await db_session.refresh(ana)
    assert ana.granted_tier == "pro"
    assert ana.granted_tier_expires_at is not None

    persisted = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(
                    AdminActionLog.actor_id == owner2fa.id,
                    AdminActionLog.target_user_id == ana.id,
                    AdminActionLog.action == "grant_plan",
                )
            )
        ).scalars().all()
    )
    assert len(persisted) == 1
    assert persisted[0].reason == reason
    assert persisted[0].data == {"tier": "pro", "days": 30}

    audit_response = await client.get(ACTION_LOG, headers=_headers(owner2fa))
    assert audit_response.status_code == 200, audit_response.text
    audit = audit_response.json()
    assert audit["total"] == 1
    [event] = audit["items"]
    assert event["action"] == "grant_plan"
    assert event["reason"] == reason
    assert event["actor_username"] == owner2fa.username
    assert event["target_username"] == ana.username
    assert event["target_user_id"] == str(ana.id)
    assert event["data"] == {"tier": "pro", "days": 30}


@pytest.mark.parametrize("actor_fixture", ["user", "owner"])
async def test_non_owner_and_owner_without_2fa_cannot_mutate_or_create_audit_event(
    request, client, db_session, ana, actor_fixture
) -> None:
    actor = request.getfixturevalue(actor_fixture)
    response = await client.post(
        f"{USERS}/{ana.id}/actions/grant_plan",
        json={"reason": "must be rejected", "tier": "pro", "days": 30},
        headers=_headers(actor),
    )
    assert response.status_code == 403

    await db_session.refresh(ana)
    assert ana.granted_tier is None
    assert ana.granted_tier_expires_at is None

    events = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(
                    AdminActionLog.target_user_id == ana.id,
                    AdminActionLog.action == "grant_plan",
                )
            )
        ).scalars().all()
    )
    assert events == []
