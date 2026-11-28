"""Rate-limiting strategies.

Production and staging use PostgreSQL fixed-window counters shared by all
workers. Redis remains an optional development adapter; local development
defaults to an in-memory limiter and does not need another service.
"""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.core.config import settings
from app.services.shared_controls import consume_rate_limit_bucket

logger = logging.getLogger("whetzy")


@dataclass
class RateLimitStats:
    """In-process counters for admin visibility (not the enforcement source)."""

    _hits: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    _first_seen: datetime = field(default_factory=lambda: datetime.now(UTC))

    def record_hit(self, client_ip: str, bucket: str) -> None:
        self._hits[f"{client_ip}:{bucket}"] += 1

    def summary(self) -> dict[str, object]:
        by_bucket: dict[str, int] = defaultdict(int)
        by_ip: dict[str, int] = defaultdict(int)
        for key, count in self._hits.items():
            ip, bucket = key.rsplit(":", 1)
            by_bucket[bucket] += count
            by_ip[ip] += count
        top_ips = sorted(by_ip.items(), key=lambda x: x[1], reverse=True)[:20]
        return {
            "total_blocked": sum(self._hits.values()),
            "since": self._first_seen.isoformat(),
            "by_bucket": dict(by_bucket),
            "top_ips": [{"ip": ip, "hits": hits} for ip, hits in top_ips],
        }


_rate_limit_stats = RateLimitStats()


def get_rate_limit_stats() -> RateLimitStats:
    return _rate_limit_stats


class RateLimiter(ABC):
    """Abstract rate limiter interface."""

    @abstractmethod
    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        """Return True when the request is within the configured limit."""


class RateLimitStoreUnavailable(RuntimeError):
    """Raised when the mandatory shared production rate-limit store is unavailable."""


class InMemoryRateLimiter(RateLimiter):
    """Single-process sliding-window limiter for development and isolated tests."""

    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = defaultdict(list)

    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        now = time.monotonic()
        window_start = now - window_seconds
        bucket = self._hits[key]
        bucket[:] = [timestamp for timestamp in bucket if timestamp >= window_start]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


class PostgresRateLimiter(RateLimiter):
    """Fixed-window limiter enforced atomically by the existing PostgreSQL DB."""

    def __init__(self) -> None:
        self._last_cleanup_window: int | None = None

    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        if window_seconds < 1:
            raise ValueError("window_seconds must be positive")
        current_window = int(time.time()) // window_seconds * window_seconds
        cleanup_due = self._last_cleanup_window != current_window
        try:
            allowed = await consume_rate_limit_bucket(
                key, limit, window_seconds, cleanup=cleanup_due
            )
        except Exception as exc:
            logger.error("postgres_rate_limit_store_unavailable", exc_info=True)
            raise RateLimitStoreUnavailable(
                "The shared rate-limit store is temporarily unavailable"
            ) from exc
        if cleanup_due:
            self._last_cleanup_window = current_window
        return allowed


class RedisRateLimiter(RateLimiter):
    """Optional Redis fixed-window adapter for explicitly configured development use."""

    def __init__(self, redis_url: str) -> None:
        import redis.asyncio as aioredis

        self._redis = aioredis.from_url(redis_url, decode_responses=True)
        self._fallback = InMemoryRateLimiter()
        self._fallback_warned = False
        logger.info("Rate limiter: Using optional Redis backend")

    async def is_allowed(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        import redis

        cache_key = f"rate_limit:{key}"
        try:
            count = await self._redis.incr(cache_key)
            if count == 1:
                await self._redis.expire(cache_key, window_seconds)
            return bool(count <= limit)
        except (redis.RedisError, RuntimeError, OSError) as exc:
            if not self._fallback_warned:
                logger.warning("Redis rate limiter error: %s; limiting in memory", exc)
                self._fallback_warned = True
            return await self._fallback.is_allowed(key, limit, window_seconds)


def get_rate_limiter(redis_url: str | None = None) -> RateLimiter:
    """Use PostgreSQL in deployed environments; optional Redis is never required there."""
    if settings.ENVIRONMENT in {"staging", "production"}:
        return PostgresRateLimiter()
    if redis_url:
        try:
            return RedisRateLimiter(redis_url)
        except Exception as exc:  # noqa: BLE001 - optional Redis falls back locally
            logger.warning("Failed to initialize optional Redis limiter: %s", exc)
    return InMemoryRateLimiter()
