"""Lifecycle tests for retained FastAPI background tasks."""

from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace

import pytest

from app.core.background import cancel_background_tasks, track_background_task


@pytest.mark.asyncio
async def test_tracked_task_is_removed_after_completion() -> None:
    tasks: set[asyncio.Task[object]] = set()
    started = asyncio.Event()
    release = asyncio.Event()

    async def worker() -> object:
        started.set()
        await release.wait()
        return "done"

    task = track_background_task(tasks, worker(), name="test-worker")
    await started.wait()
    assert task in tasks

    release.set()
    assert await task == "done"
    await asyncio.sleep(0)
    assert task not in tasks


@pytest.mark.asyncio
async def test_cancel_background_tasks_awaits_cancellation_and_clears_set() -> None:
    tasks: set[asyncio.Task[object]] = set()
    started = asyncio.Event()
    cancelled = asyncio.Event()

    async def worker() -> object:
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.set()
            raise

    task = track_background_task(tasks, worker(), name="test-cancellable")
    await started.wait()
    await cancel_background_tasks(tasks)

    assert cancelled.is_set()
    assert task.cancelled()
    assert tasks == set()


@pytest.mark.asyncio
async def test_unexpected_task_error_is_logged_and_reference_released(caplog) -> None:
    tasks: set[asyncio.Task[object]] = set()

    async def broken() -> object:
        raise RuntimeError("expected-background-failure")

    with caplog.at_level(logging.ERROR, logger="whetzy.background"):
        task = track_background_task(tasks, broken(), name="test-broken")
        with pytest.raises(RuntimeError, match="expected-background-failure"):
            await task
        await asyncio.sleep(0)

    assert task not in tasks
    assert "Background task test-broken failed" in caplog.text



@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("job_type", "reason_fragment"),
    [
        ("send_email", "no producer"),
        ("export_csv", "no approved CSV schema"),
        ("dkt_retrain", "offline-only"),
        ("reactivation_check", "fire-and-forget"),
    ],
)
async def test_legacy_unsupported_jobs_fail_terminally_without_false_success(
    monkeypatch, job_type: str, reason_fragment: str
) -> None:
    """Legacy rows cannot turn missing implementations into fake successful jobs."""
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=987,
        user_id=uuid4(),
        job_type=job_type,
        status="queued",
        payload={},
    )

    async def claim_one(_db, max_jobs: int = 1):
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.claim_token = uuid4()
        return [job]

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    processed = await job_worker.process_pending_jobs(db)

    assert processed == 1
    assert job.status == "failed"
    assert job.completed_at is not None
    assert job.error is not None
    assert job.error == "job_type_disabled"
    assert job_type not in job.error
    assert reason_fragment in job_worker._DISABLED_JOB_TYPES[job_type]
    assert job.result is None
    assert db.execute.await_count == 1
    assert db.commit.await_count == 1
    assert job_type not in job_worker._JOB_HANDLERS


@pytest.mark.asyncio
async def test_unknown_job_type_fails_closed_before_handler_lookup() -> None:
    from uuid import uuid4

    from app.models.job import Job
    from app.services.job_worker import UnknownJobTypeError, execute_job

    job = Job(id=989, user_id=uuid4(), job_type="unregistered_job", payload={})
    with pytest.raises(UnknownJobTypeError, match="unknown_job_type") as exc_info:
        await execute_job(job, db=None)  # type: ignore[arg-type]
    assert "unregistered_job" not in str(exc_info.value)


@pytest.mark.asyncio
async def test_disabled_job_type_fails_before_handler_lookup() -> None:
    from uuid import uuid4

    import pytest

    from app.models.job import Job
    from app.services.job_worker import DisabledJobTypeError, execute_job

    job = Job(id=988, user_id=uuid4(), job_type="dkt_retrain", payload={})
    with pytest.raises(DisabledJobTypeError, match="job_type_disabled") as exc_info:
        await execute_job(job, db=None)  # type: ignore[arg-type]
    assert "dkt_retrain" not in str(exc_info.value)


@pytest.mark.asyncio
async def test_cancelled_job_is_terminal_unknown_and_not_requeued(monkeypatch) -> None:
    """A shutdown during a side effect must not silently retry the job."""
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=991,
        user_id=uuid4(),
        job_type="blocking_test",
        status="queued",
        payload={},
    )
    started = asyncio.Event()
    requested_batch_sizes: list[int] = []

    async def claim_one(_db, max_jobs: int = 1):
        requested_batch_sizes.append(max_jobs)
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.claim_token = uuid4()
        return [job]

    async def blocking_handler(_job, _db):
        started.set()
        await asyncio.Event().wait()
        return {"should_not_be_recorded": True}

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["blocking_test"] = blocking_handler
    task = asyncio.create_task(job_worker.process_pending_jobs(db))
    try:
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    finally:
        job_worker._JOB_HANDLERS.pop("blocking_test", None)

    assert requested_batch_sizes == [1]
    assert job.status == "failed"
    assert job.completed_at is not None
    assert job.result is None
    assert job.error is not None
    assert job.error.startswith("job_execution_cancelled_outcome_unknown:")
    assert "reconcile side effects" in job.error
    assert db.rollback.await_count == 1
    assert db.execute.await_count == 1
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_cancelled_claim_releases_unstarted_job_back_to_queue() -> None:
    """A cancelled claim commit must not strand work that never began executing."""
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services.job_worker import claim_pending_jobs

    class ScalarRows:
        def all(self):
            return [job]

    job = Job(
        id=992,
        user_id=uuid4(),
        job_type="known_job",
        status="queued",
        payload={},
    )
    async def release_owned_claim(statement):
        sql = str(statement)
        assert "jobs.status" in sql
        assert "jobs.claim_token" in sql
        params = statement.compile().params
        assert job.claim_token in params.values()
        job.status = "queued"
        job.started_at = None
        job.claim_token = None
        job.completed_at = None
        job.error = None
        return SimpleNamespace(rowcount=1)

    db = SimpleNamespace(
        scalars=AsyncMock(return_value=ScalarRows()),
        execute=AsyncMock(side_effect=release_owned_claim),
        commit=AsyncMock(side_effect=[asyncio.CancelledError(), None]),
        rollback=AsyncMock(),
    )

    with pytest.raises(asyncio.CancelledError):
        await claim_pending_jobs(db)

    assert db.execute.await_count == 1
    assert job.status == "queued"
    assert job.started_at is None
    assert job.claim_token is None
    assert job.completed_at is None
    assert job.error is None
    assert db.rollback.await_count == 1
    assert db.commit.await_count == 2


@pytest.mark.asyncio
async def test_cancelled_claim_does_not_release_a_successor_workers_claim() -> None:
    """The cleanup UPDATE is fenced by this claim's random UUID token."""
    from datetime import timedelta
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import UUID, uuid4

    from app.models.job import Job
    from app.services.job_worker import claim_pending_jobs

    class ScalarRows:
        def all(self):
            return [job]

    job = Job(
        id=993,
        user_id=uuid4(),
        job_type="known_job",
        status="queued",
        payload={},
    )

    successor_claim: list[UUID] = []

    async def simulate_successor_claim(statement):
        params = statement.compile().params
        original_claim = next(value for value in params.values() if isinstance(value, UUID))
        # Simulate another worker having reclaimed the row after our rollback.
        job.status = "running"
        job.claim_token = uuid4()
        job.started_at = job.started_at + timedelta(microseconds=1)
        successor_claim.append(job.claim_token)
        assert job.claim_token != original_claim
        return SimpleNamespace(rowcount=0)

    db = SimpleNamespace(
        scalars=AsyncMock(return_value=ScalarRows()),
        execute=AsyncMock(side_effect=simulate_successor_claim),
        commit=AsyncMock(side_effect=[asyncio.CancelledError(), None]),
        rollback=AsyncMock(),
    )

    with pytest.raises(asyncio.CancelledError):
        await claim_pending_jobs(db)

    assert job.status == "running"
    assert job.started_at is not None
    assert job.claim_token is not None
    assert successor_claim == [job.claim_token]
    assert db.execute.await_count == 1


@pytest.mark.asyncio
async def test_handler_exception_is_recorded_as_unknown_without_raw_error_text(monkeypatch, caplog) -> None:
    """A handler may have completed an external side effect before raising."""
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=994,
        user_id=uuid4(),
        job_type="side_effect_then_error",
        status="queued",
        payload={},
    )

    async def claim_one(_db, max_jobs: int = 1):
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.claim_token = uuid4()
        return [job]

    async def handler(_job, _db):
        raise RuntimeError("provider_ack_lost_after_send")

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["side_effect_then_error"] = handler
    try:
        processed = await job_worker.process_pending_jobs(db)
    finally:
        job_worker._JOB_HANDLERS.pop("side_effect_then_error", None)

    assert processed == 1
    assert job.status == "failed"
    assert job.result is None
    assert job.error is not None
    assert job.error.startswith("job_execution_outcome_unknown:")
    assert "RuntimeError" in job.error
    assert "provider_ack_lost_after_send" not in job.error
    assert "provider_ack_lost_after_send" not in caplog.text
    assert "manual retry" in job.error
    assert db.rollback.await_count == 1
    assert db.execute.await_count == 1
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_lost_done_commit_ack_does_not_overwrite_already_committed_done_state(monkeypatch) -> None:
    """A commit that persisted but lost its acknowledgement must not be changed to failed."""
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=995,
        user_id=uuid4(),
        job_type="quick_success",
        status="queued",
        payload={},
    )

    async def claim_one(_db, max_jobs: int = 1):
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.claim_token = uuid4()
        job.heartbeat_at = job.started_at
        job.lease_expires_at = job.started_at + timedelta(minutes=2)
        return [job]

    async def handler(_job, _db):
        return {"external_reference": "provider-accepted"}

    async def guarded_update(_statement):
        # The first update prepares status=done. A simulated acknowledged-lost
        # commit makes that state durable; the recovery update must not match.
        if db.execute.await_count == 1:
            return SimpleNamespace(rowcount=1)
        return SimpleNamespace(rowcount=0)

    commit_calls = 0

    async def uncertain_commit():
        nonlocal commit_calls
        commit_calls += 1
        if commit_calls == 1:
            job.status = "done"
            job.result = {"external_reference": "provider-accepted"}
            job.claim_token = None
            raise RuntimeError("connection_lost_after_commit")
        raise AssertionError("A committed done row must not be rewritten")

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    db = SimpleNamespace(
        execute=AsyncMock(side_effect=guarded_update),
        commit=AsyncMock(side_effect=uncertain_commit),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["quick_success"] = handler
    try:
        processed = await job_worker.process_pending_jobs(db)
    finally:
        job_worker._JOB_HANDLERS.pop("quick_success", None)

    assert processed == 1
    assert job.status == "done"
    assert job.error is None
    assert job.result == {"external_reference": "provider-accepted"}
    assert job.claim_token is None
    assert db.execute.await_count == 2
    assert db.rollback.await_count == 2
    assert db.commit.await_count == 1


@pytest.mark.asyncio
async def test_failed_done_commit_is_marked_unknown_when_row_remains_running(monkeypatch) -> None:
    """When the terminal commit did not persist, retain a manual-reconciliation state."""
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=996,
        user_id=uuid4(),
        job_type="quick_success_uncommitted",
        status="queued",
        payload={},
    )

    async def claim_one(_db, max_jobs: int = 1):
        job.status = "running"
        job.started_at = datetime.utcnow()
        job.claim_token = uuid4()
        job.heartbeat_at = job.started_at
        job.lease_expires_at = job.started_at + timedelta(minutes=2)
        return [job]

    async def handler(_job, _db):
        return {"attempted": True}

    async def guarded_update(_statement):
        if db.execute.await_count == 1:
            return SimpleNamespace(rowcount=1)
        return SimpleNamespace(rowcount=1)

    commit_calls = 0

    async def uncertain_commit():
        nonlocal commit_calls
        commit_calls += 1
        if commit_calls == 1:
            raise RuntimeError("connection_lost_before_commit")
        return None

    monkeypatch.setattr(job_worker, "claim_pending_jobs", claim_one)
    db = SimpleNamespace(
        execute=AsyncMock(side_effect=guarded_update),
        commit=AsyncMock(side_effect=uncertain_commit),
        rollback=AsyncMock(),
    )
    job_worker._JOB_HANDLERS["quick_success_uncommitted"] = handler
    try:
        processed = await job_worker.process_pending_jobs(db)
    finally:
        job_worker._JOB_HANDLERS.pop("quick_success_uncommitted", None)

    assert processed == 1
    assert job.status == "failed"
    assert job.result is None
    assert job.error is not None
    assert job.error.startswith("job_terminal_commit_outcome_unknown:")
    assert "RuntimeError" in job.error
    assert "connection_lost_before_commit" not in job.error
    assert db.execute.await_count == 2
    assert db.rollback.await_count == 1
    assert db.commit.await_count == 2


@pytest.mark.asyncio
async def test_terminal_job_transition_is_conditioned_on_claim_uuid() -> None:
    """A stale worker cannot complete a row after ownership moved elsewhere."""
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services.job_worker import _persist_terminal_job_state

    claim_token = uuid4()
    job = Job(
        id=997,
        user_id=uuid4(),
        job_type="terminal_guard",
        status="running",
        payload={},
        started_at=datetime.utcnow(),
        claim_token=claim_token,
        lease_expires_at=datetime.utcnow() + timedelta(minutes=2),
    )
    statements = []

    async def execute(statement):
        statements.append(statement)
        sql = str(statement)
        params = statement.compile().params
        assert "jobs.status" in sql
        assert "jobs.claim_token" in sql
        assert claim_token in params.values()
        assert "claim_token" in statement.compile().params
        return SimpleNamespace(rowcount=1)

    db = SimpleNamespace(execute=AsyncMock(side_effect=execute), commit=AsyncMock(), rollback=AsyncMock())
    persisted = await _persist_terminal_job_state(
        db,
        job,
        job.id,
        claim_token,
        status="done",
        result={"ok": True},
        error=None,
    )

    assert persisted is True
    assert len(statements) == 1
    assert db.commit.await_count == 1
    assert job.status == "done"
    assert job.result == {"ok": True}
    assert job.claim_token is None


@pytest.mark.asyncio
async def test_terminal_job_transition_skips_a_changed_claim_without_overwriting_it() -> None:
    """A terminal update with a stale UUID must not mutate the ORM state or commit."""
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services.job_worker import _persist_terminal_job_state

    claim_token = uuid4()
    successor_token = uuid4()
    job = Job(
        id=998,
        user_id=uuid4(),
        job_type="terminal_guard_stale",
        status="running",
        payload={},
        started_at=datetime.utcnow(),
        claim_token=successor_token,
    )
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=0)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    persisted = await _persist_terminal_job_state(
        db,
        job,
        job.id,
        claim_token,
        status="done",
        result={"must_not_apply": True},
        error=None,
    )

    assert persisted is False
    assert job.status == "running"
    assert job.claim_token == successor_token
    assert job.result is None
    assert db.commit.await_count == 0
    assert db.rollback.await_count == 1


@pytest.mark.asyncio
async def test_worker_rejects_multi_job_claim_without_batch_lease_heartbeats() -> None:
    from unittest.mock import AsyncMock

    from app.services.job_worker import claim_pending_jobs

    db = SimpleNamespace(scalars=AsyncMock(), commit=AsyncMock())
    with pytest.raises(ValueError, match="max_jobs=1"):
        await claim_pending_jobs(db, max_jobs=2)

    db.scalars.assert_not_awaited()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_running_claim_without_uuid_fails_closed_instead_of_stranding(monkeypatch) -> None:
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services import job_worker

    job = Job(
        id=1099,
        user_id=uuid4(),
        job_type="must_not_execute_without_token",
        status="running",
        payload={},
        claim_token=None,
    )
    monkeypatch.setattr(job_worker, "claim_pending_jobs", AsyncMock(return_value=[job]))
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    processed = await job_worker.process_pending_jobs(db)

    assert processed == 1
    assert job.status == "failed"
    assert job.error == "job_claim_token_missing"
    assert job.result is None
    assert job.completed_at is not None
    assert db.execute.await_count == 1
    assert db.commit.await_count == 1
    assert db.rollback.await_count == 0
    assert "must_not_execute_without_token" not in job_worker._JOB_HANDLERS


@pytest.mark.asyncio
async def test_terminal_success_is_rejected_when_lease_expiry_is_missing() -> None:
    """A UUID alone cannot authorize success without a live, non-null lease."""
    from datetime import datetime
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

    from app.models.job import Job
    from app.services.job_worker import _persist_terminal_job_state

    claim_token = uuid4()
    job = Job(
        id=1098,
        user_id=uuid4(),
        job_type="missing_lease_terminal_guard",
        status="running",
        payload={},
        started_at=datetime.utcnow(),
        claim_token=claim_token,
        lease_expires_at=None,
    )
    statement_holder = []

    async def execute(statement):
        statement_holder.append(statement)
        return SimpleNamespace(rowcount=0)

    db = SimpleNamespace(
        execute=AsyncMock(side_effect=execute),
        commit=AsyncMock(),
        rollback=AsyncMock(),
    )

    persisted = await _persist_terminal_job_state(
        db,
        job,
        job.id,
        claim_token,
        status="done",
        result={"must_not_complete": True},
        error=None,
    )

    assert persisted is False
    assert "jobs.lease_expires_at >" in str(statement_holder[0])
    assert job.status == "running"
    assert job.claim_token == claim_token
    assert job.result is None
    assert db.commit.await_count == 0
    assert db.rollback.await_count == 1


@pytest.mark.parametrize(
    "timeout_seconds",
    [0, -1, True, 1.5],
    ids=["zero", "negative", "boolean", "float"],
)
def test_job_handler_deadline_must_be_a_positive_integer(timeout_seconds) -> None:
    from app.services.job_worker import register_job_handler

    with pytest.raises(ValueError, match="positive integer"):
        register_job_handler("invalid_timeout_contract", timeout_seconds=timeout_seconds)
