"""QA-23-005 — concurrent HTTP mutation replay against disposable PostgreSQL.

Every HTTP request receives a new AsyncSession from a dedicated async engine.
SQLite and a shared test AsyncSession cannot prove row-lock/unique-index behavior.
These tests are authored only; they remain NOT_RUN until the FINAL gate.
"""
from __future__ import annotations

import asyncio
import os
import threading
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.v1.endpoints import admin as admin_routes, admin_moderation as moderation_routes
from app.core.db import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import User2FA, UserSession
from app.models.economy import PromoCode, Referral
from app.models.instructor import Instructor, InstructorCourse, InstructorPayout
from app.models.moderation import UserReport
from app.models.payment_provider_event import BillingProviderEvent
from app.models.user import User
from app.services import email as email_service

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")

ADMIN = "/api/v1/admin"


@asynccontextmanager
async def _postgres_clients() -> AsyncIterator[
    tuple[async_sessionmaker[AsyncSession], AsyncClient, AsyncClient]
]:
    """Two clients; each request opens its own AsyncSession/connection."""
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=12, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    previous_overrides = app.dependency_overrides.copy()

    async def override_db() -> AsyncIterator[AsyncSession]:
        async with factory() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    transport_a = ASGITransport(app=app)
    transport_b = ASGITransport(app=app)
    try:
        async with (
            AsyncClient(transport=transport_a, base_url="http://testserver") as client_a,
            AsyncClient(transport=transport_b, base_url="http://testserver") as client_b,
        ):
            yield factory, client_a, client_b
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        await engine.dispose()


def _owner_headers(token: str, key: uuid.UUID) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": str(key),
    }


async def _seed_owner_and_targets(
    factory: async_sessionmaker[AsyncSession],
    *,
    prefix: str,
) -> dict[str, Any]:
    owner_id, target_id, reporter_id, reported_id = (uuid.uuid4() for _ in range(4))
    session_id = uuid.uuid4()
    tag = f"{prefix}-{uuid.uuid4().hex[:8]}"
    owner = User(
        id=owner_id,
        email=f"{tag}-owner@whetzy.test",
        username=f"{tag}-owner",
        hashed_password="synthetic-only",
        display_name="QA-23 synthetic Owner",
        language="en",
        role="owner",
    )
    target = User(
        id=target_id,
        email=f"{tag}-target@whetzy.test",
        username=f"{tag}-target",
        hashed_password="synthetic-only",
        display_name="QA-23 synthetic GDPR target",
        language="en",
        is_active=False,
    )
    reporter = User(
        id=reporter_id,
        email=f"{tag}-reporter@whetzy.test",
        username=f"{tag}-reporter",
        hashed_password="synthetic-only",
        display_name="QA-23 synthetic reporter",
        language="en",
    )
    reported = User(
        id=reported_id,
        email=f"{tag}-reported@whetzy.test",
        username=f"{tag}-reported",
        hashed_password="synthetic-only",
        display_name="QA-23 synthetic reported user",
        language="en",
    )

    now = datetime.now(UTC)
    deletion = GDPRRequest(
        id=uuid.uuid4(),
        user_id=target_id,
        request_type="deletion",
        status="pending",
    )
    billing = BillingProviderEvent(
        id=uuid.uuid4(),
        provider="revenuecat",
        event_id=f"{tag}-billing-event",
        event_type="SYNTHETIC_REVIEW",
        user_id=target_id,
        entity_id=f"{tag}-subscription",
        occurred_at=now,
        status="manual_review",
    )
    referral = Referral(
        id=uuid.uuid4(),
        referrer_id=owner_id,
        referred_id=reporter_id,
        status="credited",
        credited_at=now - timedelta(days=1),
    )
    instructor = Instructor(
        id=uuid.uuid4(),
        user_id=owner_id,
        display_name="QA-23 synthetic instructor",
    )
    course = InstructorCourse(
        id=uuid.uuid4(),
        instructor_id=instructor.id,
        title="QA-23 concurrency course",
        description="Synthetic only",
        price_cents=0,
        status="draft",
    )
    payout = InstructorPayout(
        id=uuid.uuid4(),
        instructor_id=instructor.id,
        period_start=now - timedelta(days=30),
        period_end=now,
        earnings_cents=500,
        status="processing",
    )
    report = UserReport(
        id=uuid.uuid4(),
        reporter_id=reporter_id,
        reported_id=reported_id,
        reason="harassment",
        context="profile",
    )
    session = UserSession(
        id=session_id,
        user_id=owner_id,
        fingerprint="f" * 64,
        ip="127.0.0.1",
        user_agent="qa23-disposable-concurrency",
        device_name="QA-23 synthetic PostgreSQL session",
    )
    two_factor = User2FA(
        id=uuid.uuid4(),
        user_id=owner_id,
        secret_key="JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
        backup_codes=[],
        enabled=True,
    )

    async with factory() as db:
        db.add_all([
            owner, target, reporter, reported, deletion, billing, referral,
            instructor, course, payout, report, session, two_factor,
        ])
        await db.commit()
        await db.refresh(owner)

    token = create_access_token(
        owner.id,
        jwt_version=owner.jwt_version,
        sid=session_id,
    )
    return {
        "owner_id": owner_id,
        "user_ids": [owner_id, target_id, reporter_id, reported_id],
        "session_id": session_id,
        "token": token,
        "target_id": target_id,
        "deletion_id": deletion.id,
        "billing_id": billing.id,
        "referral_id": referral.id,
        "instructor_id": instructor.id,
        "course_id": course.id,
        "payout_id": payout.id,
        "report_id": report.id,
        "campaign_id": f"{tag}-campaign",
        "prefix": tag,
    }


async def _cleanup_seed(
    factory: async_sessionmaker[AsyncSession],
    seed: dict[str, Any],
    keys: list[uuid.UUID],
) -> None:
    async with factory() as db:
        await db.execute(
            delete(AdminActionLog).where(AdminActionLog.idempotency_key.in_(keys))
        )
        await db.execute(delete(UserReport).where(UserReport.id == seed["report_id"]))
        await db.execute(delete(Referral).where(Referral.id == seed["referral_id"]))
        await db.execute(
            delete(PromoCode).where(PromoCode.campaign_id == seed["campaign_id"])
        )
        await db.execute(
            delete(InstructorPayout).where(InstructorPayout.id == seed["payout_id"])
        )
        await db.execute(
            delete(InstructorCourse).where(InstructorCourse.id == seed["course_id"])
        )
        await db.execute(
            delete(Instructor).where(Instructor.id == seed["instructor_id"])
        )
        await db.execute(
            delete(BillingProviderEvent).where(BillingProviderEvent.id == seed["billing_id"])
        )
        await db.execute(
            delete(GDPRRequest).where(GDPRRequest.id == seed["deletion_id"])
        )
        await db.execute(
            delete(UserSession).where(UserSession.id == seed["session_id"])
        )
        await db.execute(
            delete(User2FA).where(User2FA.user_id == seed["owner_id"])
        )
        await db.execute(delete(User).where(User.id.in_(seed["user_ids"])))
        await db.commit()


async def _race_same_command(
    client_a: AsyncClient,
    client_b: AsyncClient,
    *,
    method: str,
    path: str,
    headers: dict[str, str],
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Submit one logical mutation concurrently through independent clients."""
    response_a, response_b = await asyncio.gather(
        client_a.request(method, path, headers=headers, params=params, json=body),
        client_b.request(method, path, headers=headers, params=params, json=body),
    )
    assert response_a.status_code == 200, response_a.text
    assert response_b.status_code == 200, response_b.text
    assert response_a.json() == response_b.json()
    return response_a.json(), response_b.json()


@pytest.mark.asyncio
async def test_active_database_mutations_are_single_commit_under_concurrent_http_replay(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Same key sent at once through separate PostgreSQL sessions mutates each target once."""
    keys = [uuid.uuid4() for _ in range(7)]
    # Hold both requests immediately before the helper's first read/reservation,
    # proving the unique-index arbitration path is exercised, not merely a
    # later request arriving after the first commit.
    claim_barrier = asyncio.Barrier(2)
    original_admin_reserve = admin_routes.reserve_admin_action
    original_moderation_reserve = moderation_routes.reserve_admin_action

    async def synchronized_admin_reserve(*args: Any, **kwargs: Any) -> Any:
        await claim_barrier.wait()
        return await original_admin_reserve(*args, **kwargs)

    async def synchronized_moderation_reserve(*args: Any, **kwargs: Any) -> Any:
        await claim_barrier.wait()
        return await original_moderation_reserve(*args, **kwargs)

    monkeypatch.setattr(admin_routes, "reserve_admin_action", synchronized_admin_reserve)
    monkeypatch.setattr(moderation_routes, "reserve_admin_action", synchronized_moderation_reserve)

    async with _postgres_clients() as (factory, client_a, client_b):
        seed = await _seed_owner_and_targets(factory, prefix="qa23-http-race")
        headers = [_owner_headers(seed["token"], key) for key in keys]
        try:
            # GDPR cancellation: user + deletion request are one logical transition.
            await _race_same_command(
                client_a, client_b,
                method="POST",
                path=f"{ADMIN}/gdpr/deletions/{seed['target_id']}/cancel",
                headers=headers[0],
                body={"reason": "QA-23 concurrent synthetic cancellation"},
            )
            # Billing review: no provider refund/cancel is issued by this route.
            await _race_same_command(
                client_a, client_b,
                method="POST",
                path=f"{ADMIN}/billing/provider-events/{seed['billing_id']}/review",
                headers=headers[1],
                body={"reason": "QA-23 concurrent synthetic review"},
            )
            # Referral clawback: the target has no credit balance; row state and replay log
            # still must commit once. Beneficiary serialization has a separate PG service race.
            await _race_same_command(
                client_a, client_b,
                method="POST",
                path=f"{ADMIN}/economy/referrals/{seed['referral_id']}/clawback",
                headers=headers[2],
                body={"reason": "fraud"},
            )
            # Promo batch: both callers must receive exactly the same redeemable codes/CSV.
            promo_params = {
                "code_type": "campaign",
                "credits": 35,
                "count": 3,
                "max_uses": 5,
                "language": "en",
                "campaign_id": seed["campaign_id"],
            }
            promo_a, promo_b = await _race_same_command(
                client_a, client_b,
                method="POST",
                path=f"{ADMIN}/promo/batch",
                headers=headers[3],
                params=promo_params,
            )
            assert len(promo_a["codes"]) == 3
            assert promo_a["csv"] == promo_b["csv"]

            # Instructor course/payout state changes are row-locked and replayable.
            await _race_same_command(
                client_a, client_b,
                method="PATCH",
                path=f"{ADMIN}/instructor/courses/{seed['course_id']}/status",
                headers=headers[4],
                params={"new_status": "published"},
            )
            await _race_same_command(
                client_a, client_b,
                method="PATCH",
                path=f"{ADMIN}/instructor/payouts/{seed['payout_id']}/status",
                headers=headers[5],
                params={"new_status": "completed"},
            )
            # Moderation resolve is row-locked; the response timestamp must be identical.
            await _race_same_command(
                client_a, client_b,
                method="POST",
                path=f"{ADMIN}/moderation/reports/{seed['report_id']}/resolve",
                headers=headers[6],
                body={"reason": "QA-23 concurrent synthetic resolution"},
            )

            async with factory() as db:
                expected_actions = {
                    "cancel_deletion",
                    "review_billing_provider_event",
                    "referral_clawback",
                    "promo_batch",
                    "course_status",
                    "payout_status",
                    "resolve_report",
                }
                rows = (
                    await db.execute(
                        select(AdminActionLog).where(
                            AdminActionLog.idempotency_key.in_(keys)
                        )
                    )
                ).scalars().all()
                assert len(rows) == len(expected_actions)
                assert {row.action for row in rows} == expected_actions
                assert all(row.result == "success" for row in rows)

                promo_row = next(row for row in rows if row.action == "promo_batch")
                assert promo_row.data["count"] == 3
                assert len(promo_row.data["promo_code_ids"]) == 3
                assert not any(
                    code in str(promo_row.data)
                    for code in promo_a["codes"]
                )
                promo_rows = (
                    await db.execute(
                        select(PromoCode).where(
                            PromoCode.campaign_id == seed["campaign_id"]
                        )
                    )
                ).scalars().all()
                assert len(promo_rows) == 3
                assert {row.code for row in promo_rows} == set(promo_a["codes"])

                deletion = await db.get(GDPRRequest, seed["deletion_id"])
                billing = await db.get(BillingProviderEvent, seed["billing_id"])
                referral = await db.get(Referral, seed["referral_id"])
                course = await db.get(InstructorCourse, seed["course_id"])
                payout = await db.get(InstructorPayout, seed["payout_id"])
                report = await db.get(UserReport, seed["report_id"])
                assert deletion is not None and deletion.status == "cancelled"
                assert billing is not None and billing.status == "reviewed"
                assert referral is not None and referral.status == "clawed_back"
                assert course is not None and course.status == "published"
                assert payout is not None and payout.status == "completed"
                assert payout.payout_date is not None
                assert report is not None and report.resolved_at is not None
                assert report.resolved_by_id == seed["owner_id"]
        finally:
            await _cleanup_seed(factory, seed, keys)


@pytest.mark.asyncio
async def test_email_mutation_commits_pending_before_call_and_blocks_concurrent_duplicate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Second request sees durable pending while the first fake-provider call is held."""
    key = uuid.uuid4()
    entered_provider = threading.Event()
    release_provider = threading.Event()
    provider_calls = 0

    def blocking_fake_send(_to: str, _subject: str, _html: str) -> str:
        nonlocal provider_calls
        provider_calls += 1
        entered_provider.set()
        if not release_provider.wait(timeout=10):
            raise TimeoutError("synthetic fake-provider release timeout")
        return "synthetic-provider"

    monkeypatch.setattr(email_service, "_send_now", blocking_fake_send)

    async with _postgres_clients() as (factory, client_a, client_b):
        seed = await _seed_owner_and_targets(factory, prefix="qa23-email-race")
        headers = _owner_headers(seed["token"], key)
        try:
            first_task = asyncio.create_task(
                client_a.post(f"{ADMIN}/email/test", headers=headers)
            )
            entered = await asyncio.to_thread(entered_provider.wait, 5)
            assert entered, "first request did not reach the counting fake provider"

            second = await client_b.post(
                f"{ADMIN}/email/test",
                headers=headers,
            )
            assert second.status_code == 409, second.text
            assert second.json()["detail"] == "action_outcome_unknown"
            assert provider_calls == 1

            status_response = await client_b.get(
                f"{ADMIN}/actions/email_test/status",
                params={"idempotency_key": str(key)},
                headers={"Authorization": f"Bearer {seed['token']}"},
            )
            assert status_response.status_code == 200, status_response.text
            assert status_response.json()["status"] == "pending"
            assert status_response.json()["same_session"] is True

            release_provider.set()
            first = await first_task
            assert first.status_code == 200, first.text
            assert first.json()["provider"] == "synthetic-provider"
            assert provider_calls == 1

            async with factory() as db:
                rows = (
                    await db.execute(
                        select(AdminActionLog).where(
                            AdminActionLog.idempotency_key == key
                        )
                    )
                ).scalars().all()
                assert len(rows) == 1
                assert rows[0].action == "email_test"
                assert rows[0].result == "success"
                assert rows[0].data == {
                    "provider": "synthetic-provider",
                    "to_self": True,
                }
        finally:
            release_provider.set()
            await _cleanup_seed(factory, seed, [key])
