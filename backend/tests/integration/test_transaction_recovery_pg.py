"""Cancellation and PostgreSQL deadlock recovery contracts. Authored, NOT RUN."""

from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.analytics import AnalyticsEvent
from app.models.instructor import Instructor, InstructorPayout
from app.models.job import Job
from app.models.user import User
from app.services import job_worker

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")


@pytest.mark.asyncio
async def test_cancelled_worker_rolls_back_uncommitted_effect_and_records_unknown_outcome(
    db_session, user, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cancellation must never leave a partial DB effect or a safely retryable job."""
    job_type = f"cancel_recovery_{uuid4().hex[:10]}"
    event_type = f"synthetic_job_side_effect_{uuid4().hex[:10]}"
    job = Job(
        id=uuid4().int % 2_000_000_000 + 1,
        user_id=user.id,
        job_type=job_type,
        status="queued",
        payload={},
    )
    db_session.add(job)
    await db_session.commit()

    handler_started = asyncio.Event()

    async def handler(_job: Job, db: AsyncSession) -> dict[str, object]:
        db.add(
            AnalyticsEvent(
                user_id=user.id,
                event_type=event_type,
                properties={"synthetic": True},
            )
        )
        await db.flush()
        handler_started.set()
        await asyncio.Event().wait()

    monkeypatch.setitem(job_worker._JOB_HANDLERS, job_type, handler)
    monkeypatch.setitem(job_worker._JOB_HANDLER_TIMEOUT_SECONDS, job_type, 60)

    task = asyncio.create_task(job_worker.process_pending_jobs(db_session))
    try:
        await asyncio.wait_for(handler_started.wait(), timeout=2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        job_worker._JOB_HANDLERS.pop(job_type, None)
        job_worker._JOB_HANDLER_TIMEOUT_SECONDS.pop(job_type, None)
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    await db_session.refresh(job)
    side_effect_count = await db_session.scalar(
        select(func.count()).select_from(AnalyticsEvent).where(
            AnalyticsEvent.event_type == event_type
        )
    )

    assert side_effect_count == 0
    assert job.status == "failed"
    assert job.error is not None
    assert job.error.startswith("job_execution_cancelled_outcome_unknown:")
    assert job.claim_token is None
    assert job.lease_expires_at is None


@pytest.mark.asyncio
@pytest.mark.skipif(PG_URL is None, reason="WHETZY_PG_TEST_URL not configured")
async def test_postgres_deadlock_rolls_back_loser_payout_transaction_without_partial_rows() -> None:
    """Two reverse-order row locks cause one victim; its staged payout must roll back."""
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    first_user_id, second_user_id = uuid4(), uuid4()
    first_instructor_id, second_instructor_id = uuid4(), uuid4()
    user_ids = [first_user_id, second_user_id]
    instructor_ids = [first_instructor_id, second_instructor_id]
    first_user = User(
        id=first_user_id,
        email=f"deadlock-a-{first_user_id.hex[:10]}@whetzy.test",
        username=f"deadlocka{first_user_id.hex[:10]}",
        hashed_password="synthetic-only",
        display_name="Deadlock A",
        language="en",
    )
    second_user = User(
        id=second_user_id,
        email=f"deadlock-b-{second_user_id.hex[:10]}@whetzy.test",
        username=f"deadlockb{second_user_id.hex[:10]}",
        hashed_password="synthetic-only",
        display_name="Deadlock B",
        language="en",
    )
    first_instructor = Instructor(
        id=first_instructor_id, user_id=first_user_id, display_name="Deadlock instructor A"
    )
    second_instructor = Instructor(
        id=second_instructor_id, user_id=second_user_id, display_name="Deadlock instructor B"
    )
    barrier = asyncio.Barrier(2)
    period_start = datetime(2026, 12, 1, tzinfo=UTC)
    period_end = datetime(2026, 12, 31, 23, 59, 59, tzinfo=UTC)

    async def reverse_lock_transaction(
        own_id: UUID, other_id: UUID, payout_instructor_id: UUID
    ) -> str:
        async with factory() as session:
            try:
                async with session.begin():
                    own = await session.scalar(
                        select(Instructor.id)
                        .where(Instructor.id == own_id)
                        .with_for_update()
                    )
                    assert own == own_id
                    session.add(
                        InstructorPayout(
                            instructor_id=payout_instructor_id,
                            period_start=period_start,
                            period_end=period_end,
                            earnings_cents=100,
                            status="pending",
                        )
                    )
                    await session.flush()
                    await barrier.wait()
                    other = await session.scalar(
                        select(Instructor.id)
                        .where(Instructor.id == other_id)
                        .with_for_update()
                    )
                    assert other == other_id
                return "committed"
            except DBAPIError as exc:
                sqlstate = getattr(exc.orig, "sqlstate", None) or getattr(
                    exc.orig, "pgcode", None
                )
                if sqlstate != "40P01":
                    raise
                await session.rollback()
                return "deadlock_aborted"

    try:
        async with factory() as session:
            session.add_all([first_user, second_user])
            await session.flush()
            session.add_all([first_instructor, second_instructor])
            await session.commit()

        outcomes = await asyncio.wait_for(
            asyncio.gather(
                reverse_lock_transaction(
                    first_instructor_id, second_instructor_id, first_instructor_id
                ),
                reverse_lock_transaction(
                    second_instructor_id, first_instructor_id, second_instructor_id
                ),
            ),
            timeout=20,
        )
        assert sorted(outcomes) == ["committed", "deadlock_aborted"]

        async with factory() as session:
            count = await session.scalar(
                select(func.count()).select_from(InstructorPayout).where(
                    InstructorPayout.instructor_id.in_(instructor_ids)
                )
            )
            rows = list(
                (
                    await session.scalars(
                        select(InstructorPayout).where(
                            InstructorPayout.instructor_id.in_(instructor_ids)
                        )
                    )
                ).all()
            )
        assert count == 1
        assert len(rows) == 1
        assert rows[0].earnings_cents == 100
        assert rows[0].status == "pending"
    finally:
        async with factory() as session:
            await session.execute(
                delete(InstructorPayout).where(
                    InstructorPayout.instructor_id.in_(instructor_ids)
                )
            )
            await session.execute(
                delete(Instructor).where(Instructor.id.in_(instructor_ids))
            )
            await session.execute(delete(User).where(User.id.in_(user_ids)))
            await session.commit()
        await engine.dispose()
