"""Proceso-level Redis connection shared by cross-worker safety controls.

Callers must fail closed when a control depends on this store. This module owns
one async connection pool per application worker and closes it during lifespan
shutdown.
"""
from __future__ import annotations

import threading

from redis.asyncio import Redis

from app.core.config import settings

_lock = threading.Lock()
_client: Redis | None = None


def get_shared_redis() -> Redis:
    """Return this worker's pooled Redis client.

    Redis itself is shared across workers/replicas; the Python client/pool is
    intentionally process-local.
    """
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                _client = Redis.from_url(
                    settings.REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=2.0,
                    socket_timeout=2.0,
                    health_check_interval=30,
                    max_connections=20,
                )
    return _client


async def close_shared_redis() -> None:
    """Close the process-local pool on application shutdown."""
    global _client
    with _lock:
        client, _client = _client, None
    if client is not None:
        await client.aclose()
