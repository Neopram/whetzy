"""Session-bound idempotency and CSRF contracts for privileged Owner actions.

All identities and keys are synthetic. These contracts are authored for the
final acceptance gate and deliberately remain NOT_RUN during construction.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import select

from app.core.cookies import ACCESS_COOKIE
from app.core.security import create_access_token
from app.models.admin import AdminActionLog
from app.models.auth import UserSession
from app.models.user import User

USERS = "/api/v1/admin/users"


def _action_headers(token: str, key: uuid.UUID) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": str(key),
    }


async def _grant_plan(client, target: User, token: str, key: uuid.UUID, *, days: int = 30):
    return await client.post(
        f"{USERS}/{target.id}/actions/grant_plan",
        json={"reason": "QA-23 synthetic replay contract", "tier": "pro", "days": days},
        headers=_action_headers(token, key),
    )


async def test_same_owner_session_replay_returns_original_result_without_reapplying(
    client, db_session, owner2fa, qa_target_user
):
    key = uuid.uuid4()
    first = await _grant_plan(client, qa_target_user, owner2fa.token, key)
    assert first.status_code == 200, first.text
    first_body = first.json()
    assert first_body["replayed"] is False
    assert first_body["data"]["tier"] == "pro"

    await db_session.refresh(qa_target_user)
    original_expiry = qa_target_user.granted_tier_expires_at
    assert original_expiry is not None

    replay = await _grant_plan(client, qa_target_user, owner2fa.token, key)
    assert replay.status_code == 200, replay.text
    replay_body = replay.json()
    assert replay_body["replayed"] is True
    assert replay_body["data"] == first_body["data"]

    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier == "pro"
    assert qa_target_user.granted_tier_expires_at == original_expiry

    keyed_rows = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(AdminActionLog.idempotency_key == key)
            )
        ).scalars().all()
    )
    assert len(keyed_rows) == 1
    assert keyed_rows[0].action == "grant_plan"
    assert keyed_rows[0].result == "success"
    assert keyed_rows[0].actor_session_id is not None

    replay_rows = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(
                    AdminActionLog.target_user_id == qa_target_user.id,
                    AdminActionLog.action == "action_replayed",
                    AdminActionLog.result == "replayed",
                )
            )
        ).scalars().all()
    )
    assert len(replay_rows) == 1
    assert replay_rows[0].data == {
        "original_action": "grant_plan",
        "original_log_id": keyed_rows[0].id,
    }


@pytest.mark.asyncio
async def test_idempotency_key_cannot_be_reused_for_changed_payload_or_another_session(
    client, db_session, owner2fa, qa_target_user
):
    key = uuid.uuid4()
    first = await _grant_plan(client, qa_target_user, owner2fa.token, key)
    assert first.status_code == 200, first.text
    await db_session.refresh(qa_target_user)
    original_expiry = qa_target_user.granted_tier_expires_at

    changed_payload = await _grant_plan(
        client, qa_target_user, owner2fa.token, key, days=60
    )
    assert changed_payload.status_code == 409
    assert changed_payload.json()["detail"] == "idempotency_key_reused"

    # A different still-live session for the same Owner is not the same
    # idempotency principal; the old session's key cannot be replayed there.
    second_session = UserSession(
        user_id=owner2fa.id,
        fingerprint="b" * 64,
        ip="127.0.0.2",
        user_agent="whetzy-qa-second-owner-session",
        device_name="QA second session",
    )
    db_session.add(second_session)
    await db_session.commit()
    await db_session.refresh(second_session)
    second_token = create_access_token(
        owner2fa.id,
        jwt_version=owner2fa.jwt_version,
        sid=second_session.id,
    )
    changed_session = await _grant_plan(
        client, qa_target_user, second_token, key
    )
    assert changed_session.status_code == 409
    assert changed_session.json()["detail"] == "idempotency_key_reused"

    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier == "pro"
    assert qa_target_user.granted_tier_expires_at == original_expiry

    rejected = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(
                    AdminActionLog.target_user_id == qa_target_user.id,
                    AdminActionLog.action == "action_rejected",
                    AdminActionLog.result == "failed",
                    AdminActionLog.reason == "idempotency_key_reused",
                )
            )
        ).scalars().all()
    )
    assert len(rejected) == 2


async def test_cookie_authenticated_admin_action_rejects_untrusted_origin_before_mutation(
    client, db_session, owner2fa, qa_target_user
):
    key = uuid.uuid4()
    response = await client.post(
        f"{USERS}/{qa_target_user.id}/actions/grant_plan",
        json={"reason": "CSRF must not mutate", "tier": "pro", "days": 30},
        cookies={ACCESS_COOKIE: owner2fa.token},
        headers={
            "Origin": "https://attacker.example",
            "Idempotency-Key": str(key),
        },
    )
    assert response.status_code == 403
    assert "CSRF" in response.json()["detail"]

    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier is None
    assert qa_target_user.granted_tier_expires_at is None
    assert (
        await db_session.scalar(
            select(AdminActionLog.id).where(AdminActionLog.idempotency_key == key)
        )
        is None
    )


async def test_legacy_owner_access_token_without_session_cannot_mutate_reserved_action(
    client, db_session, owner2fa, qa_target_user
):
    key = uuid.uuid4()
    sessionless_token = create_access_token(
        owner2fa.id,
        jwt_version=owner2fa.jwt_version,
    )
    response = await _grant_plan(
        client, qa_target_user, sessionless_token, key
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "owner_session_required"

    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier is None
    assert qa_target_user.granted_tier_expires_at is None

    rejected = await db_session.scalar(
        select(AdminActionLog).where(
            AdminActionLog.target_user_id == qa_target_user.id,
            AdminActionLog.action == "action_rejected",
            AdminActionLog.reason == "owner_session_required",
        )
    )
    assert rejected is not None
    assert rejected.idempotency_key is None


async def test_non_uuid4_idempotency_key_is_rejected_and_audited(
    client, db_session, owner2fa, qa_target_user
):
    response = await client.post(
        f"{USERS}/{qa_target_user.id}/actions/grant_plan",
        json={"reason": "invalid idempotency key", "tier": "pro", "days": 30},
        headers=_action_headers(
            owner2fa.token,
            uuid.UUID("3fa85f64-5717-1562-b3fc-2c963f66afa6"),
        ),
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "idempotency_key_must_be_uuid4"

    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier is None
    failed = await db_session.scalar(
        select(AdminActionLog).where(
            AdminActionLog.target_user_id == qa_target_user.id,
            AdminActionLog.action == "action_rejected",
            AdminActionLog.reason == "idempotency_key_must_be_uuid4",
        )
    )
    assert failed is not None

async def test_known_rejected_action_reserves_key_and_cannot_be_replayed_as_another_action(
    client, db_session, owner2fa
):
    key = uuid.uuid4()
    response = await client.post(
        f"{USERS}/{owner2fa.id}/actions/suspend",
        json={"reason": "self-suspension is forbidden"},
        headers=_action_headers(owner2fa.token, key),
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "cannot_suspend_self"

    same_request = await client.post(
        f"{USERS}/{owner2fa.id}/actions/suspend",
        json={"reason": "self-suspension is forbidden"},
        headers=_action_headers(owner2fa.token, key),
    )
    assert same_request.status_code == 409
    assert same_request.json()["detail"] == "action_previously_failed"

    changed_action = await client.post(
        f"{USERS}/{owner2fa.id}/actions/mark_internal",
        json={"reason": "reuse of rejected key is forbidden"},
        headers=_action_headers(owner2fa.token, key),
    )
    assert changed_action.status_code == 409
    assert changed_action.json()["detail"] == "idempotency_key_reused"

    await db_session.refresh(owner2fa)
    assert owner2fa.suspended_at is None
    assert owner2fa.is_internal is False

    original = await db_session.scalar(
        select(AdminActionLog).where(AdminActionLog.idempotency_key == key)
    )
    assert original is not None
    assert original.action == "suspend"
    assert original.result == "failed"
    assert original.reason == "cannot_suspend_self"
    assert original.request_fingerprint is not None

    status = await client.get(
        f"{USERS}/{owner2fa.id}/actions/suspend/status",
        params={"idempotency_key": str(key)},
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert status.status_code == 200, status.text
    assert status.json()["status"] == "failed"
    assert status.json()["reason"] == "cannot_suspend_self"
    assert status.json()["same_session"] is True

async def test_successful_action_status_can_be_reconciled_from_a_new_owner_session(
    client, db_session, owner2fa, qa_target_user
):
    key = uuid.uuid4()
    action = await _grant_plan(client, qa_target_user, owner2fa.token, key)
    assert action.status_code == 200, action.text

    second_session = UserSession(
        user_id=owner2fa.id,
        fingerprint="c" * 64,
        ip="127.0.0.3",
        user_agent="whetzy-qa-reconcile-session",
        device_name="QA reconciliation session",
    )
    db_session.add(second_session)
    await db_session.commit()
    await db_session.refresh(second_session)
    second_token = create_access_token(
        owner2fa.id,
        jwt_version=owner2fa.jwt_version,
        sid=second_session.id,
    )

    status = await client.get(
        f"{USERS}/{qa_target_user.id}/actions/grant_plan/status",
        params={"idempotency_key": str(key)},
        headers={"Authorization": f"Bearer {second_token}"},
    )
    assert status.status_code == 200, status.text
    assert status.json()["status"] == "success"
    assert status.json()["same_session"] is False
    assert status.json()["data"] == action.json()["data"]

    # Reconciliation is a read; it must not create another grant or replay row.
    await db_session.refresh(qa_target_user)
    assert qa_target_user.granted_tier == "pro"
    rows = list(
        (
            await db_session.execute(
                select(AdminActionLog).where(
                    AdminActionLog.idempotency_key == key,
                    AdminActionLog.action == "grant_plan",
                )
            )
        ).scalars().all()
    )
    assert len(rows) == 1

