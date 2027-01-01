"""Rate limiting abstraction with in-memory and Redis backends.

Series 22.6: Use Redis if REDIS_URL is set, otherwise fall back to in-memory.
22.1: Rate-limit hit stats for admin visibility.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from abc import ABC, abstractmethod
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.core.config import settings

logger = logging.getLogger("whetzy")

MAX_RATE_LIMIT_KEYS = 10_000
_OVERFLOW_KEY = "__whetzy_rate_limit_overflow__"


def anonymize_client_ip(client_ip: str) -> str:
    """Return a stable, non-reversible reference for rate-limit keys and stats."""
    digest = hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        client_ip.encode("utf-8", errors="replace"),
        hashlib.sha256,
    ).hexdigest()[:20]
    return f"anon:{digest}"


@dataclass
class RateLimitStats:
    """Bounded, pseudonymized in-process counters for rate-limit denials."""

    max_clients: int = 4096
    _hits: OrderedDict[str, int] = field(default_factory=OrderedDict, init=False)
    _by_bucket: dict[str, int] = field(default_factory=lambda: defaultdict(int), init=False)
    _total_blocked: int = field(default=0, init=False)
    _first_seen: datetime = field(default_factory=lambda: datetime.now(UTC), init=False)

    def record_hit(self, client_ip: str, bucket: str) -> None:
        client_ref = anonymize_client_ip(client_ip)
        if client_ref in self._hits:
            self._hits.move_to_end(client_ref)
        else:
            if len(self._hits) >= max(1, self.max_clients):
                self._hits.popitem(last=False)
            self._hits[client_ref] = 0
        self._hits[client_ref] += 1
        self._by_bucket[bucket] += 1
        self._total_blocked += 1

    def summary(self) -> dict[str, object]:
        top_clients = sorted(self._hits.items(), key=lambda x: x[1], reverse=True)[:20]
        return {
            "total_blocked": self._total_blocked,
            "since": self._first_seen.isoformat(),
            "by_bucket": dict(self._by_bucket),
            "top_ips": [{"client_ref": ref, "hits": count} for ref, count in top_clients],
        }


_rate_limit_stats = RateLimitStats()


def get_rate_limit_stats() -> RateLimitStats:
    return _rate_limit_stats


class RateLimiter(ABC):
    """Abstract rate limiter interface."""

    @abstractmethod
    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        """Check if a request is allowed. Return True if allowed, False if rate limited."""


class InMemoryRateLimiter(RateLimiter):
    """Single-instance, in-memory fixed-window rate limiter (no persistence)."""

    def __init__(self, max_keys: int = MAX_RATE_LIMIT_KEYS) -> None:
        self._hits: OrderedDict[str, list[float]] = OrderedDict()
        # Reserve one slot for a shared overflow bucket. Active client buckets
        # are never evicted: doing so would reset a victim's limit under key churn.
        self._max_keys = max(2, max_keys)
        self._client_capacity = self._max_keys - 1

    def _drop_expired(self, window_start: float) -> None:
        """Free only expired LRU buckets; never reset an active client's window."""
        # OrderedDict is ordered by most-recent request. Since monotonic time
        # only advances, once the oldest bucket is still live, every later
        # bucket is live too; reclaiming from the front is both safe and cheap.
        while self._hits:
            oldest_key = next(iter(self._hits))
            timestamps = self._hits[oldest_key]
            if timestamps and timestamps[-1] >= window_start:
                break
            self._hits.popitem(last=False)

    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        """Check the client bucket, failing closed when cardinality is exhausted."""
        now = time.monotonic()
        window_start = now - window_seconds
        bucket = self._hits.get(key)
        if bucket is None:
            self._drop_expired(window_start)
            client_keys = len(self._hits) - int(_OVERFLOW_KEY in self._hits)
            if client_keys < self._client_capacity and key != _OVERFLOW_KEY:
                bucket = []
                self._hits[key] = bucket
            else:
                # Unknown identities share one conservative budget until an
                # expired client slot becomes available. This keeps memory
                # bounded without evicting an active key and reopening its limit.
                bucket = self._hits.get(_OVERFLOW_KEY)
                if bucket is None:
                    bucket = []
                    self._hits[_OVERFLOW_KEY] = bucket
                else:
                    self._hits.move_to_end(_OVERFLOW_KEY)
        else:
            self._hits.move_to_end(key)

        bucket[:] = [timestamp for timestamp in bucket if timestamp >= window_start]
        if len(bucket) >= limit:
            return False

        bucket.append(now)
        return True


class RedisRateLimiter(RateLimiter):
    """Redis-backed fixed-window rate limiter (horizontal scale across instances)."""

    def __init__(self, redis_url: str) -> None:
        import redis.asyncio as aioredis

        # Cliente asincrono: el sincrono bloquea el event loop dentro de
        # `async def is_allowed`, que es justo lo contrario de lo que busca 22.6.
        self._redis = aioredis.from_url(
            redis_url, decode_responses=True
        )
        # Si Redis no responde se limita en memoria, no se deja pasar todo:
        # en produccion REDIS_URL caia en localhost, que no existe, y el login
        # quedaba sin limite (logs del 2026-09-26/27, «allowing request»).
        self._fallback = InMemoryRateLimiter()
        self._fallback_warned = False
        # Never log REDIS_URL: it may embed a username/password or token.
        logger.info("Rate limiter: Using Redis backend")

    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        """Check rate limit using Redis."""
        import redis

        redis_client = self._redis
        cache_key = f"rate_limit:{key}"

        try:
            # Increment counter
            count = await redis_client.incr(cache_key)

            # Set expiration on first increment
            if count == 1:
                await redis_client.expire(cache_key, window_seconds)

            return bool(count <= limit)
        except (redis.RedisError, RuntimeError, OSError) as e:
            # Not just redis.RedisError (2026-09-26/27 incident, see __init__):
            # a torn-down connection can also surface as a plain RuntimeError
            # ("Event loop is closed") or OSError from asyncio/the transport
            # itself, underneath redis-py's own exception hierarchy. Any of
            # them means the same thing here -- Redis is unusable right now --
            # and the whole point of this fallback is to degrade instead of
            # raise, so it has to catch whatever shape that unusability takes.
            if not self._fallback_warned:
                logger.warning(
                    "Redis rate limiter error (%s); limiting in memory",
                    type(e).__name__,
                )
                self._fallback_warned = True
            return await self._fallback.is_allowed(key, limit, window_seconds)


def get_rate_limiter(redis_url: str | None = None) -> RateLimiter:
    """Factory: return Redis limiter if available, else in-memory."""
    if redis_url:
        try:
            return RedisRateLimiter(redis_url)
        except Exception as e:  # noqa: BLE001 - cualquier fallo al abrir Redis cae al limitador en memoria
            logger.warning(
                "Failed to initialize Redis limiter (%s); falling back to in-memory",
                type(e).__name__,
            )
    return InMemoryRateLimiter()
