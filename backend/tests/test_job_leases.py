"""Lease and heartbeat tests for background-job ownership fencing."""
from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.models.job import Job
from app.services import job_worker


class _AsyncSessionContext:
    def __init__(self, session) -> None:
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, *_args):
        return False


def _factory(session):
    return lambda: _AsyncSessionContext(session)


@pytest.mark.asyncio
async def test_renew_job_lease_is_fenced_by_running_status_and_claim_uuid() -> None:
    claim_token = uuid4()
    statements = []

    async def execute(statement):
        statements.append(statement)
        return SimpleNamespace(rowcount=1)

    session = SimpleNamespace(
        execute=AsyncMock(side_effect=execute),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    await job_worker.renew_job_lease(_factory(session), 1201, claim_token)

    assert len(statements) == 1
    sql = str(statements[0])
    params = statements[0].compile().params
    assert "jobs.status" in sql
    assert "jobs.claim_token" in sql
    assert "jobs.lease_expires_at" in sql
    assert claim_token in params.values()
    assert 1201 in params.values()
    assert session.commit.await_count == 1
    assert session.rollback.await_count == 0


@pytest.mark.asyncio
async def test_renew_job_lease_fails_closed_when_claim_was_lost() -> None:
    claim_token = uuid4()
    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=0)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    with pytest.raises(job_worker.JobLeaseLostError):
        await job_worker.renew_job_lease(_factory(session), 1202, claim_token)

    assert session.rollback.await_count == 1
    assert session.commit.await_count == 0


@pytest.mark.asyncio
async def test_expired_leases_become_unknown_failures_never_queued() -> None:
    statements = []

    async def execute(statement):
        statements.append(statement)
        return SimpleNamespace(rowcount=2)

    session = SimpleNamespace(
        execute=AsyncMock(side_effect=execute),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    cutoff = datetime(2026, 11, 29, 15, 0, 0, tzinfo=UTC)

    recovered = await job_worker.recover_expired_job_leases(session, now=cutoff)

    assert recovered == 2
    assert len(statements) == 1
    sql = str(statements[0])
    assert "jobs.status" in sql
    assert "jobs.claim_token IS NOT NULL" in sql
    assert "jobs.lease_expires_at IS NULL" in sql
    assert "jobs.lease_expires_at <=" in sql
    params = statements[0].compile().params
    assert "failed" in params.values()
    assert any(
        isinstance(value, str) and value.startswith("job_lease_expired_outcome_unknown:")
        for value in params.values()
    )
    assert "queued" not in params.values()
    assert session.commit.await_count == 1


@pytest.mark.asyncio
async def test_lease_heartbeat_runs_while_handler_is_active(monkeypatch) -> None:
    monkeypatch.setattr(job_worker, "JOB_HEARTBEAT_SECONDS", 0.001)
    claim_token = uuid4()
    heartbeat_called = asyncio.Event()
    release_handler = asyncio.Event()
    job = Job(
        id=1203,
        user_id=uuid4(),
        job_type="lease_heartbeat_test",
        status="running",
        payload={},
        claim_token=claim_token,
        lease_expires_at=datetime.utcnow() + timedelta(minutes=2),
    )

    async def handler(_job, _db):
        await release_handler.wait()
        return {"complete": True}

    async def execute(_statement):
        heartbeat_called.set()
        return SimpleNamespace(rowcount=1)

    heartbeat_session = SimpleNamespace(
        execute=AsyncMock(side_effect=execute),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["lease_heartbeat_test"] = handler
    task = asyncio.create_task(
        job_worker._execute_job_with_lease(
            job,
            db=None,  # type: ignore[arg-type]
            db_factory=_factory(heartbeat_session),
            claim_token=claim_token,
        )
    )
    try:
        await asyncio.wait_for(heartbeat_called.wait(), timeout=1)
        release_handler.set()
        assert await asyncio.wait_for(task, timeout=1) == {"complete": True}
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        job_worker._JOB_HANDLERS.pop("lease_heartbeat_test", None)

    assert heartbeat_session.commit.await_count == 1


@pytest.mark.asyncio
async def test_lost_lease_cancels_handler_and_surfaces_unknown_outcome(monkeypatch) -> None:
    monkeypatch.setattr(job_worker, "JOB_HEARTBEAT_SECONDS", 0.001)
    claim_token = uuid4()
    handler_started = asyncio.Event()
    handler_cancelled = asyncio.Event()
    job = Job(
        id=1204,
        user_id=uuid4(),
        job_type="lease_lost_test",
        status="running",
        payload={},
        claim_token=claim_token,
        lease_expires_at=datetime.utcnow() + timedelta(minutes=2),
    )

    async def handler(_job, _db):
        handler_started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            handler_cancelled.set()
            raise

    heartbeat_session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=0)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["lease_lost_test"] = handler
    try:
        with pytest.raises(job_worker.JobLeaseLostError):
            await asyncio.wait_for(
                job_worker._execute_job_with_lease(
                    job,
                    db=None,  # type: ignore[arg-type]
                    db_factory=_factory(heartbeat_session),
                    claim_token=claim_token,
                ),
                timeout=1,
            )
    finally:
        job_worker._JOB_HANDLERS.pop("lease_lost_test", None)

    assert handler_started.is_set()
    assert handler_cancelled.is_set()
    assert heartbeat_session.rollback.await_count == 1


@pytest.mark.asyncio
async def test_claim_assigns_uuid_heartbeat_and_initial_lease() -> None:
    from app.services.job_worker import JOB_LEASE_SECONDS, claim_pending_jobs

    job = Job(
        id=1205,
        user_id=uuid4(),
        job_type="claim_test",
        status="queued",
        payload={},
    )

    class _Rows:
        def all(self):
            return [job]

    db = SimpleNamespace(
        scalars=AsyncMock(return_value=_Rows()),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    before = datetime.utcnow()
    claimed = await claim_pending_jobs(db, max_jobs=1)
    after = datetime.utcnow()

    assert claimed == [job]
    assert job.status == "running"
    assert job.claim_token is not None
    assert job.heartbeat_at is not None
    assert before <= job.heartbeat_at <= after
    assert job.lease_expires_at is not None
    assert timedelta(seconds=JOB_LEASE_SECONDS - 1) <= job.lease_expires_at - job.heartbeat_at
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_heartbeat_timeout_cancels_handler_and_fences_worker(monkeypatch) -> None:
    monkeypatch.setattr(job_worker, "JOB_HEARTBEAT_SECONDS", 0.001)
    monkeypatch.setattr(job_worker, "JOB_HEARTBEAT_TIMEOUT_SECONDS", 0.01)
    claim_token = uuid4()
    handler_started = asyncio.Event()
    handler_cancelled = asyncio.Event()
    job = Job(
        id=1206,
        user_id=uuid4(),
        job_type="heartbeat_timeout_test",
        status="running",
        payload={},
        claim_token=claim_token,
        lease_expires_at=datetime.utcnow() + timedelta(minutes=2),
    )

    async def handler(_job, _db):
        handler_started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            handler_cancelled.set()
            raise

    async def stalled_execute(_statement):
        await asyncio.sleep(1)
        return SimpleNamespace(rowcount=1)

    heartbeat_session = SimpleNamespace(
        execute=AsyncMock(side_effect=stalled_execute),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["heartbeat_timeout_test"] = handler
    try:
        with pytest.raises(job_worker.JobLeaseLostError):
            await asyncio.wait_for(
                job_worker._execute_job_with_lease(
                    job,
                    db=None,  # type: ignore[arg-type]
                    db_factory=_factory(heartbeat_session),
                    claim_token=claim_token,
                ),
                timeout=1,
            )
    finally:
        job_worker._JOB_HANDLERS.pop("heartbeat_timeout_test", None)

    assert handler_started.is_set()
    assert handler_cancelled.is_set()
    assert heartbeat_session.commit.await_count == 0


@pytest.mark.asyncio
async def test_run_payouts_handler_does_not_forge_the_15th(monkeypatch) -> None:
    from types import SimpleNamespace

    from datetime import UTC, datetime as DateTime

    today = DateTime(2026, 11, 14, 12, 0, tzinfo=UTC)
    observed = {}

    async def fake_process_monthly_payouts(_db, now=None):
        observed["now"] = now
        return {"processed_count": 0, "total_paid_cents": 0, "filtered_out_count": 0}

    import app.services.periodic as periodic

    monkeypatch.setattr(job_worker, "datetime", SimpleNamespace(now=lambda _tz: today))
    monkeypatch.setattr(periodic, "process_monthly_payouts", fake_process_monthly_payouts)
    db = SimpleNamespace(commit=AsyncMock())
    job = Job(
        id=1207,
        user_id=uuid4(),
        job_type="run_payouts",
        status="running",
        payload={},
    )

    result = await job_worker.handle_run_payouts(job, db)

    assert observed["now"] == today
    assert observed["now"].day == 14
    assert result["processed_count"] == 0
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_worker_loop_reaps_expired_leases_before_claiming(monkeypatch) -> None:
    calls: list[str] = []
    session = SimpleNamespace()

    class _Context:
        async def __aenter__(self):
            return session

        async def __aexit__(self, *_args):
            return False

    def factory():
        return _Context()

    async def reaper(_db):
        calls.append("reaper")
        return 0

    async def process(_db, *, db_factory=None):
        assert db_factory is factory
        calls.append("process")
        return 0

    async def stop_after_one_cycle(_delay):
        raise asyncio.CancelledError

    monkeypatch.setattr(job_worker, "recover_expired_job_leases", reaper)
    monkeypatch.setattr(job_worker, "process_pending_jobs", process)
    monkeypatch.setattr(job_worker.asyncio, "sleep", stop_after_one_cycle)

    await job_worker.job_worker_loop(factory)

    assert calls == ["reaper", "process"]


@pytest.mark.asyncio
async def test_registered_handler_deadline_cancels_the_handler(monkeypatch) -> None:
    from app.services.job_worker import JobHandlerTimeoutError

    cancelled = asyncio.Event()
    job = Job(
        id=1210,
        user_id=uuid4(),
        job_type="deadline_test",
        status="running",
        payload={},
    )

    async def slow_handler(_job, _db):
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    monkeypatch.setitem(job_worker._JOB_HANDLERS, "deadline_test", slow_handler)
    monkeypatch.setitem(job_worker._JOB_HANDLER_TIMEOUT_SECONDS, "deadline_test", 0.01)

    with pytest.raises(JobHandlerTimeoutError, match="job_handler_timeout_outcome_unknown"):
        await job_worker.execute_job(job, db=None)  # type: ignore[arg-type]

    assert cancelled.is_set()


@pytest.mark.asyncio
async def test_provider_timeout_is_not_misclassified_as_worker_deadline(monkeypatch) -> None:
    job = Job(
        id=1211,
        user_id=uuid4(),
        job_type="provider_timeout_test",
        status="running",
        payload={},
    )

    async def provider_timeout(_job, _db):
        raise TimeoutError("provider request timed out")

    monkeypatch.setitem(job_worker._JOB_HANDLERS, "provider_timeout_test", provider_timeout)
    monkeypatch.setitem(job_worker._JOB_HANDLER_TIMEOUT_SECONDS, "provider_timeout_test", 60)

    with pytest.raises(TimeoutError, match="provider request timed out") as exc_info:
        await job_worker.execute_job(job, db=None)  # type: ignore[arg-type]

    assert not isinstance(exc_info.value, job_worker.JobHandlerTimeoutError)


@pytest.mark.asyncio
async def test_handler_deadline_is_persisted_as_unknown_outcome_without_requeue(monkeypatch) -> None:
    job = Job(
        id=1212,
        user_id=uuid4(),
        job_type="process_deadline_test",
        status="queued",
        payload={},
    )
    claim_token = uuid4()

    async def claim_one(_db, max_jobs=1):
        assert max_jobs == 1
        job.status = "running"
        job.claim_token = claim_token
        job.heartbeat_at = datetime.utcnow()
        job.lease_expires_at = datetime.utcnow() + timedelta(minutes=2)
        return [job]

    async def slow_handler(_job, _db):
        await asyncio.Event().wait()

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    monkeypatch.setitem(job_worker._JOB_HANDLERS, "process_deadline_test", slow_handler)
    monkeypatch.setitem(job_worker._JOB_HANDLER_TIMEOUT_SECONDS, "process_deadline_test", 0.01)

    session = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    processed = await job_worker.process_pending_jobs(session)

    assert processed == 1
    assert job.status == "failed"
    assert job.result is None
    assert job.error is not None
    assert job.error.startswith("job_handler_timeout_outcome_unknown:")
    assert "reconcile side effects" in job.error
    assert session.rollback.await_count == 1
    assert session.execute.await_count == 1
    assert session.commit.await_count == 1
