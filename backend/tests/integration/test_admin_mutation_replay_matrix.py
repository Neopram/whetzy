"""QA-23-005 — replay matrix for privileged Owner mutations.

These integration contracts intentionally remain NOT_RUN until the repository's
final acceptance gate. The ML rollback route is excluded from certification here:
its active registry is process-local and has no durable, multi-worker desired state.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.admin import AdminActionLog, GDPRRequest
from app.models.economy import CreditLedger, Referral
from app.models.instructor import Instructor, InstructorCourse, InstructorPayout
from app.models.moderation import UserReport
from app.models.payment_provider_event import BillingProviderEvent
from app.models.user import User

ADMIN = "/api/v1/admin"


def _headers(owner: User, key: uuid.UUID | str) -> dict[str, str]:
    token = getattr(owner, "token", None)
    if not token:
        raise AssertionError("Owner fixture must provide a live session-bound token")
    return {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": str(key),
    }


async def _logs(db_session, action: str) -> list[AdminActionLog]:
    result = await db_session.execute(
        select(AdminActionLog).where(AdminActionLog.action == action)
    )
    return list(result.scalars().all())


async def test_gdpr_cancel_replays_same_result_and_does_not_cancel_twice(
    client, db_session, owner2fa, user
) -> None:
    user.is_active = False
    deletion = GDPRRequest(
        user_id=user.id,
        request_type="deletion",
        status="pending",
    )
    db_session.add(deletion)
    await db_session.commit()

    key = uuid.uuid4()
    body = {"reason": "QA-23 synthetic cancellation"}
    url = f"{ADMIN}/gdpr/deletions/{user.id}/cancel"
    first = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert first.status_code == 200, first.text

    replay = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert replay.status_code == 200
    assert replay.json() == first.json()

    await db_session.refresh(deletion)
    assert deletion.status == "cancelled"
    rows = await _logs(db_session, "cancel_deletion")
    assert len(rows) == 1
    assert rows[0].result == "success"
    assert rows[0].idempotency_key == key


async def test_billing_review_replays_and_new_key_is_a_terminal_conflict(
    client, db_session, owner2fa, user
) -> None:
    event = BillingProviderEvent(
        provider="revenuecat",
        event_id=f"qa23-{uuid.uuid4().hex[:12]}",
        event_type="SYNTHETIC_REVIEW",
        user_id=user.id,
        entity_id="synthetic-subscription",
        occurred_at=datetime.now(UTC),
        status="manual_review",
    )
    db_session.add(event)
    await db_session.commit()

    url = f"{ADMIN}/billing/provider-events/{event.id}/review"
    body = {"reason": "QA-23 synthetic review"}
    key = uuid.uuid4()
    first = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert first.status_code == 200, first.text
    replay = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert replay.status_code == 200
    assert replay.json() == first.json()

    terminal = await client.post(
        url,
        json=body,
        headers=_headers(owner2fa, uuid.uuid4()),
    )
    assert terminal.status_code == 409
    await db_session.refresh(event)
    assert event.status == "reviewed"
    rows = await _logs(db_session, "review_billing_provider_event")
    assert len([row for row in rows if row.result == "success"]) == 1


async def test_referral_clawback_replay_does_not_repeat_ledger_or_milestone_effects(
    client, db_session, owner2fa, user
) -> None:
    referral = Referral(
        referrer_id=owner2fa.id,
        referred_id=user.id,
        status="credited",
        credited_at=datetime.now(UTC),
    )
    db_session.add(referral)
    await db_session.commit()

    url = f"{ADMIN}/economy/referrals/{referral.id}/clawback"
    body = {"reason": "fraud"}
    key = uuid.uuid4()
    first = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert first.status_code == 200, first.text
    replay = await client.post(url, json=body, headers=_headers(owner2fa, key))
    assert replay.status_code == 200
    assert replay.json() == first.json()

    await db_session.refresh(referral)
    assert referral.status == "clawed_back"
    rows = await _logs(db_session, "referral_clawback")
    assert len(rows) == 1
    assert rows[0].result == "success"
    # No positive balance was seeded, so this contract specifically proves that
    # a replay does not add a second clawback ledger debit.
    debits = (
        await db_session.execute(
            select(CreditLedger).where(
                CreditLedger.ref_type == "clawback",
                CreditLedger.ref_id == str(referral.id),
            )
        )
    ).scalars().all()
    assert len(debits) <= 1


async def test_promo_batch_replay_returns_exact_codes_without_logging_them(
    client, db_session, owner2fa
) -> None:
    url = f"{ADMIN}/promo/batch"
    params = {
        "code_type": "campaign",
        "credits": 35,
        "count": 3,
        "max_uses": 5,
        "language": "en",
        "campaign_id": "qa23-synthetic",
    }
    key = uuid.uuid4()
    first = await client.post(url, params=params, headers=_headers(owner2fa, key))
    assert first.status_code == 200, first.text
    replay = await client.post(url, params=params, headers=_headers(owner2fa, key))
    assert replay.status_code == 200
    assert replay.json() == first.json()
    assert len(first.json()["codes"]) == 3

    rows = await _logs(db_session, "promo_batch")
    assert len(rows) == 1
    assert rows[0].result == "success"
    assert set(rows[0].data) == {"promo_code_ids", "count"}
    serialized_log = str(rows[0].data)
    for code in first.json()["codes"]:
        assert code not in serialized_log

    status_response = await client.get(
        f"{ADMIN}/actions/promo_batch/status",
        params={"idempotency_key": str(key)},
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "success"
    assert status_response.json()["data"] == {"count": 3}
    assert status_response.json()["same_session"] is True


async def test_email_test_replay_calls_fake_provider_only_once(
    client, owner2fa, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services import email as email_service

    calls: list[tuple[str, str, str]] = []

    def fake_send(to: str, subject: str, html: str) -> str:
        calls.append((to, subject, html))
        return "synthetic-provider"

    monkeypatch.setattr(email_service, "_send_now", fake_send)
    key = uuid.uuid4()
    url = f"{ADMIN}/email/test"
    first = await client.post(url, headers=_headers(owner2fa, key))
    assert first.status_code == 200, first.text
    replay = await client.post(url, headers=_headers(owner2fa, key))
    assert replay.status_code == 200
    assert replay.json() == first.json()
    assert len(calls) == 1
    assert calls[0][0] == owner2fa.email


async def test_email_unknown_provider_outcome_stays_pending_and_is_never_retried(
    client, db_session, owner2fa, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services import email as email_service

    calls = 0

    def uncertain_send(_to: str, _subject: str, _html: str) -> str:
        nonlocal calls
        calls += 1
        raise TimeoutError("synthetic transport timeout after possible acceptance")

    monkeypatch.setattr(email_service, "_send_now", uncertain_send)
    key = uuid.uuid4()
    url = f"{ADMIN}/email/test"
    first = await client.post(url, headers=_headers(owner2fa, key))
    assert first.status_code == 503
    assert "pendiente" in first.json()["detail"]

    rows = await _logs(db_session, "email_test")
    assert len(rows) == 1
    assert rows[0].result == "pending"
    assert rows[0].data is None

    replay = await client.post(url, headers=_headers(owner2fa, key))
    assert replay.status_code == 409
    assert replay.json()["detail"] == "action_outcome_unknown"

    # Read-only reconciliation can inspect the pending outcome, never resend.
    status_response = await client.get(
        f"{ADMIN}/actions/email_test/status",
        params={"idempotency_key": str(key)},
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "pending"
    assert status_response.json()["same_session"] is True
    assert status_response.json()["data"] == {}
    assert calls == 1


async def test_course_and_payout_status_replay_keep_original_response_and_date(
    client, db_session, owner2fa
) -> None:
    instructor = Instructor(
        user_id=owner2fa.id,
        display_name="QA-23 synthetic instructor",
    )
    db_session.add(instructor)
    await db_session.flush()

    course = InstructorCourse(
        instructor_id=instructor.id,
        title="QA-23 synthetic course",
        description="No real course material",
        price_cents=0,
        status="draft",
    )
    now = datetime.now(UTC)
    payout = InstructorPayout(
        instructor_id=instructor.id,
        period_start=now - timedelta(days=30),
        period_end=now,
        earnings_cents=500,
        status="processing",
    )
    db_session.add_all([course, payout])
    await db_session.commit()

    course_url = f"{ADMIN}/instructor/courses/{course.id}/status"
    course_params = {"new_status": "published"}
    course_key = uuid.uuid4()
    course_first = await client.patch(
        course_url, params=course_params, headers=_headers(owner2fa, course_key)
    )
    assert course_first.status_code == 200, course_first.text
    course_replay = await client.patch(
        course_url, params=course_params, headers=_headers(owner2fa, course_key)
    )
    assert course_replay.status_code == 200
    assert course_replay.json() == course_first.json()
    course_conflict = await client.patch(
        course_url,
        params=course_params,
        headers=_headers(owner2fa, uuid.uuid4()),
    )
    assert course_conflict.status_code == 409

    payout_url = f"{ADMIN}/instructor/payouts/{payout.id}/status"
    payout_params = {"new_status": "completed"}
    payout_key = uuid.uuid4()
    payout_first = await client.patch(
        payout_url, params=payout_params, headers=_headers(owner2fa, payout_key)
    )
    assert payout_first.status_code == 200, payout_first.text
    payout_replay = await client.patch(
        payout_url, params=payout_params, headers=_headers(owner2fa, payout_key)
    )
    assert payout_replay.status_code == 200
    assert payout_replay.json() == payout_first.json()
    payout_conflict = await client.patch(
        payout_url,
        params=payout_params,
        headers=_headers(owner2fa, uuid.uuid4()),
    )
    assert payout_conflict.status_code == 409
    await db_session.refresh(payout)
    assert payout.payout_date is not None
    assert payout_replay.json()["payout_date"] == payout.payout_date.isoformat()


async def test_resolve_report_same_key_replays_and_changed_reason_conflicts(
    client, db_session, owner2fa, user, plus_user
) -> None:
    report = UserReport(
        reporter_id=user.id,
        reported_id=plus_user.id,
        reason="harassment",
        context="league",
    )
    db_session.add(report)
    await db_session.commit()

    url = f"{ADMIN}/moderation/reports/{report.id}/resolve"
    key = uuid.uuid4()
    first = await client.post(
        url,
        json={"reason": "QA-23 synthetic resolution"},
        headers=_headers(owner2fa, key),
    )
    assert first.status_code == 200, first.text
    replay = await client.post(
        url,
        json={"reason": "QA-23 synthetic resolution"},
        headers=_headers(owner2fa, key),
    )
    assert replay.status_code == 200
    assert replay.json() == first.json()

    changed = await client.post(
        url,
        json={"reason": "different command"},
        headers=_headers(owner2fa, key),
    )
    assert changed.status_code == 409
    assert changed.json()["detail"] == "idempotency_key_reused"


async def test_mutation_requires_key_and_session_bound_owner_token(
    client, owner2fa, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.security import create_access_token
    from app.services import email as email_service

    calls = 0

    def fake_send(_to: str, _subject: str, _html: str) -> str:
        nonlocal calls
        calls += 1
        return "synthetic-provider"

    monkeypatch.setattr(email_service, "_send_now", fake_send)
    url = f"{ADMIN}/email/test"
    no_key = await client.post(
        url,
        headers={"Authorization": f"Bearer {owner2fa.token}"},
    )
    assert no_key.status_code == 422

    no_sid_token = create_access_token(owner2fa.id, jwt_version=owner2fa.jwt_version)
    no_sid = await client.post(
        url,
        headers={
            "Authorization": f"Bearer {no_sid_token}",
            "Idempotency-Key": str(uuid.uuid4()),
        },
    )
    assert no_sid.status_code == 403
    assert no_sid.json()["detail"] == "owner_session_required"
    assert calls == 0

@pytest.mark.parametrize(
    ("method", "path", "params", "body", "action"),
    [
        (
            "POST",
            f"{ADMIN}/gdpr/deletions/{uuid.uuid4()}/cancel",
            None,
            {"reason": "synthetic missing GDPR target"},
            "cancel_deletion",
        ),
        (
            "POST",
            f"{ADMIN}/billing/provider-events/{uuid.uuid4()}/review",
            None,
            {"reason": "synthetic missing billing event"},
            "review_billing_provider_event",
        ),
        (
            "POST",
            f"{ADMIN}/economy/referrals/{uuid.uuid4()}/clawback",
            None,
            {"reason": "fraud"},
            "referral_clawback",
        ),
        (
            "PATCH",
            f"{ADMIN}/instructor/courses/{uuid.uuid4()}/status",
            {"new_status": "published"},
            None,
            "course_status",
        ),
        (
            "PATCH",
            f"{ADMIN}/instructor/payouts/{uuid.uuid4()}/status",
            {"new_status": "completed"},
            None,
            "payout_status",
        ),
        (
            "POST",
            f"{ADMIN}/moderation/reports/{uuid.uuid4()}/resolve",
            None,
            {"reason": "synthetic missing report"},
            "resolve_report",
        ),
    ],
)
async def test_missing_target_failure_is_reserved_and_same_key_is_not_replayed(
    client, db_session, owner2fa, method, path, params, body, action
) -> None:
    key = uuid.uuid4()
    headers = _headers(owner2fa, key)

    first = await client.request(
        method,
        path,
        params=params,
        json=body,
        headers=headers,
    )
    assert first.status_code == 404, first.text

    same_key_retry = await client.request(
        method,
        path,
        params=params,
        json=body,
        headers=headers,
    )
    assert same_key_retry.status_code == 409
    assert same_key_retry.json()["detail"] == "action_previously_failed"

    rows = await _logs(db_session, action)
    assert len(rows) == 1
    assert rows[0].result == "failed"
    assert rows[0].idempotency_key == key
    assert rows[0].data == {"status_code": 404}

