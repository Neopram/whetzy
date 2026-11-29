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
