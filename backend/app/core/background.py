"""Lifecycle helpers for long-running FastAPI background tasks."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine
from typing import Any

logger = logging.getLogger("whetzy.background")


def track_background_task(
    tasks: set[asyncio.Task[Any]],
    coroutine: Coroutine[Any, Any, Any],
    *,
    name: str,
) -> asyncio.Task[Any]:
    """Retain a task until completion and make unexpected failures observable."""
    task = asyncio.create_task(coroutine, name=name)
    tasks.add(task)

    def _finished(completed: asyncio.Task[Any]) -> None:
        tasks.discard(completed)
        if completed.cancelled():
            return
        error = completed.exception()
        if error is not None:
            logger.error(
                "Background task %s failed",
                completed.get_name(),
                exc_info=(type(error), error, error.__traceback__),
            )

    task.add_done_callback(_finished)
    return task


async def cancel_background_tasks(tasks: set[asyncio.Task[Any]]) -> None:
    """Cancel and await all retained tasks before dependent resources are closed."""
    pending = tuple(tasks)
    for task in pending:
        if not task.done():
            task.cancel()
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)
    tasks.clear()
