"""PostgreSQL integration regressions for worker claim/lease ownership.

Run only against a disposable, fully migrated PostgreSQL database configured
through WHETZY_PG_TEST_URL. SQLite does not implement SELECT FOR UPDATE /
SKIP LOCKED and cannot prove these guarantees.
"""
from __future__ import annotations

import asyncio
import os
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.models.job import Job
from app.models.user import User
from app.services.job_worker import (
    JobLeaseLostError,
    _persist_terminal_job_state,
    claim_pending_jobs,
    recover_expired_job_leases,
    renew_job_lease,
)

PG_URL = os.environ.get("WHETZY_PG_TEST_URL")
pytestmark = pytest.mark.skipif(not PG_URL, reason="WHETZY_PG_TEST_URL no definido")


def _new_user() -> User:
    uid = uuid.uuid4()
    return User(
        id=uid,
        email=f"job-lease-{uid.hex[:10]}@whetzy.test",
        username=f"jl{uid.hex[:10]}",
        hashed_password="test-only",
        display_name="Job lease test",
        language="en",
    )


def _job_id() -> int:
    return 2_000_000_000 + uuid.uuid4().int % 100_000_000


@pytest.mark.asyncio
async def test_two_postgres_workers_claim_distinct_jobs_without_double_ownership() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=4, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user()
    ids = [_job_id(), _job_id()]
    try:
        async with factory() as session:
            session.add(user)
            await session.flush()
            session.add_all(
                [
                    Job(
                        id=job_id,
                        user_id=user.id,
                        job_type="unsupported_pg_claim_test",
                        status="queued",
                        payload={},
                    )
                    for job_id in ids
                ]
            )
            await session.commit()

        barrier = asyncio.Barrier(2)

        async def claim_one() -> list[int]:
            async with factory() as session:
                await barrier.wait()
                jobs = await claim_pending_jobs(session, max_jobs=1)
                return [job.id for job in jobs]

        claimed = await asyncio.gather(claim_one(), claim_one())
        flattened = [job_id for worker_ids in claimed for job_id in worker_ids]

        assert len(flattened) == 2, claimed
        assert len(set(flattened)) == 2, claimed
        assert set(flattened) == set(ids)

        async with factory() as session:
            rows = (
                await session.scalars(select(Job).where(Job.id.in_(ids)))
            ).all()
            assert all(row.status == "running" for row in rows)
            assert all(row.claim_token is not None for row in rows)
            assert all(row.lease_expires_at is not None for row in rows)
    finally:
        async with factory() as session:
            await session.execute(delete(Job).where(Job.id.in_(ids)))
            await session.execute(delete(User).where(User.id == user.id))
            await session.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_expired_postgres_lease_is_failed_as_unknown_and_never_requeued() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=2, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user()
    job_id = _job_id()
    claim_token = uuid.uuid4()
    now = datetime.now(UTC).replace(tzinfo=None)
    try:
        async with factory() as session:
            session.add(user)
            await session.flush()
            session.add(
                Job(
                    id=job_id,
                    user_id=user.id,
                    job_type="external_side_effect_unknown",
                    status="running",
                    payload={},
                    claim_token=claim_token,
                    heartbeat_at=now - timedelta(minutes=3),
                    lease_expires_at=now - timedelta(seconds=1),
                )
            )
            await session.commit()

        async with factory() as session:
            recovered = await recover_expired_job_leases(
                session,
                now=now,
            )
            assert recovered == 1

        async with factory() as session:
            row = await session.get(Job, job_id)
            assert row is not None
            assert row.status == "failed"
            assert row.claim_token is None
            assert row.result is None
            assert row.error is not None
            assert row.error.startswith("job_lease_expired_outcome_unknown")
    finally:
        async with factory() as session:
            await session.execute(delete(Job).where(Job.id == job_id))
            await session.execute(delete(User).where(User.id == user.id))
            await session.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_expired_owner_cannot_renew_or_commit_success_after_lease_deadline() -> None:
    assert PG_URL is not None
    engine = create_async_engine(PG_URL, pool_size=2, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    user = _new_user()
    job_id = _job_id()
    claim_token = uuid.uuid4()
    now = datetime.now(UTC).replace(tzinfo=None)
    try:
        async with factory() as session:
            session.add(user)
            await session.flush()
            session.add(
                Job(
                    id=job_id,
                    user_id=user.id,
                    job_type="expired_owner_test",
                    status="running",
                    payload={},
                    claim_token=claim_token,
                    heartbeat_at=now - timedelta(minutes=3),
                    lease_expires_at=now - timedelta(seconds=1),
                )
            )
            await session.commit()

        with pytest.raises(JobLeaseLostError):
            await renew_job_lease(factory, job_id, claim_token)

        async with factory() as session:
            row = await session.get(Job, job_id)
            assert row is not None
            saved = await _persist_terminal_job_state(
                session,
                row,
                job_id,
                claim_token,
                status="done",
                result={"must_not_commit": True},
                error=None,
            )
            assert saved is False

        async with factory() as session:
            assert await recover_expired_job_leases(session, now=now) == 1

        async with factory() as session:
            row = await session.get(Job, job_id)
            assert row is not None
            assert row.status == "failed"
            assert row.result is None
            assert row.error is not None
            assert "outcome_unknown" in row.error
    finally:
        async with factory() as session:
            await session.execute(delete(Job).where(Job.id == job_id))
            await session.execute(delete(User).where(User.id == user.id))
            await session.commit()
        await engine.dispose()
