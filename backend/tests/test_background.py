"""Lifecycle tests for retained FastAPI background tasks."""

from __future__ import annotations

import asyncio
import logging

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
    assert job.error.startswith(f"job_type_disabled:{job_type}:")
    assert reason_fragment in job.error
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
    with pytest.raises(UnknownJobTypeError, match="unknown_job_type:unregistered_job"):
        await execute_job(job, db=None)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_disabled_job_type_fails_before_handler_lookup() -> None:
    from uuid import uuid4

    import pytest

    from app.models.job import Job
    from app.services.job_worker import DisabledJobTypeError, execute_job

    job = Job(id=988, user_id=uuid4(), job_type="dkt_retrain", payload={})
    with pytest.raises(DisabledJobTypeError, match="job_type_disabled:dkt_retrain"):
        await execute_job(job, db=None)  # type: ignore[arg-type]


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
        assert "jobs.started_at" in sql
        params = statement.compile().params
        assert job.started_at in params.values()
        job.status = "queued"
        job.started_at = None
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
    assert job.completed_at is None
    assert job.error is None
    assert db.rollback.await_count == 1
    assert db.commit.await_count == 2


@pytest.mark.asyncio
async def test_cancelled_claim_does_not_release_a_successor_workers_claim() -> None:
    """The cleanup UPDATE is fenced by this claim's timestamp."""
    from datetime import datetime, timedelta
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from uuid import uuid4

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

    successor_claim: list[datetime] = []

    async def simulate_successor_claim(statement):
        params = statement.compile().params
        original_claim = next(value for value in params.values() if isinstance(value, datetime))
        # Simulate another worker having reclaimed the row after our rollback.
        job.status = "running"
        job.started_at = original_claim + timedelta(microseconds=1)
        successor_claim.append(job.started_at)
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
    assert successor_claim == [job.started_at]
    assert db.execute.await_count == 1
