"""Tests for rate limiting (Series 22.6) and rate-limit stats (22.1)."""

import pytest

from app.core.rate_limiter import InMemoryRateLimiter, RateLimitStats, get_rate_limiter


@pytest.mark.asyncio
async def test_in_memory_rate_limiter_allows_within_limit():
    """Verify in-memory limiter allows requests within limit."""
    limiter = InMemoryRateLimiter()
    
    # Allow 5 requests per 60 seconds
    key = "test_ip"
    limit = 5
    
    for i in range(limit):
        allowed = await limiter.is_allowed(key, limit)
        assert allowed is True, f"Request {i+1} should be allowed"


@pytest.mark.asyncio
async def test_in_memory_rate_limiter_blocks_over_limit():
    """Verify in-memory limiter blocks requests over limit."""
    limiter = InMemoryRateLimiter()
    
    key = "test_ip"
    limit = 3
    
    # Allow first 3
    for i in range(limit):
        allowed = await limiter.is_allowed(key, limit)
        assert allowed is True
    
    # 4th should be blocked
    allowed = await limiter.is_allowed(key, limit)
    assert allowed is False, "Request exceeding limit should be blocked"


@pytest.mark.asyncio
async def test_rate_limiter_per_key():
    """Verify rate limiter tracks separate keys independently."""
    limiter = InMemoryRateLimiter()
    
    key1 = "ip_1"
    key2 = "ip_2"
    limit = 2
    
    # Fill up key1
    await limiter.is_allowed(key1, limit)
    await limiter.is_allowed(key1, limit)
    
    # key2 should still be able to make requests
    allowed = await limiter.is_allowed(key2, limit)
    assert allowed is True


@pytest.mark.asyncio
async def test_get_rate_limiter_returns_in_memory_by_default():
    """Verify factory returns in-memory limiter by default."""
    limiter = get_rate_limiter(redis_url=None)
    assert isinstance(limiter, InMemoryRateLimiter)


def test_get_rate_limiter_factory():
    """Verify rate limiter factory can be called."""
    # Should not raise
    limiter = get_rate_limiter()
    assert limiter is not None


def test_redis_connection_credentials_are_not_written_to_logs(monkeypatch, caplog):
    """Redis URLs may contain passwords and must never appear in application logs."""
    import logging

    import app.core.rate_limiter as rate_limiter_module

    secret_url = "redis://whetzy-user:private-token@redis.internal:6379/0"

    class FailingRedisLimiter:
        def __init__(self, _redis_url: str):
            raise RuntimeError(secret_url)

    monkeypatch.setattr(rate_limiter_module, "RedisRateLimiter", FailingRedisLimiter)
    caplog.set_level(logging.WARNING, logger="whetzy")
    limiter = get_rate_limiter(redis_url=secret_url)

    assert isinstance(limiter, InMemoryRateLimiter)
    assert "private-token" not in caplog.text
    assert "redis://" not in caplog.text
    assert "RuntimeError" in caplog.text


def test_rate_limit_stats_empty():
    stats = RateLimitStats()
    s = stats.summary()
    assert s["total_blocked"] == 0
    assert s["by_bucket"] == {}
    assert s["top_ips"] == []


def test_rate_limit_stats_records_hits():
    stats = RateLimitStats()
    stats.record_hit("1.2.3.4", "auth")
    stats.record_hit("1.2.3.4", "auth")
    stats.record_hit("5.6.7.8", "api")
    s = stats.summary()
    assert s["total_blocked"] == 3
    assert s["by_bucket"]["auth"] == 2
    assert s["by_bucket"]["api"] == 1
    assert len(s["top_ips"]) == 2
    assert s["top_ips"][0]["client_ref"].startswith("anon:")
    assert "1.2.3.4" not in str(s["top_ips"])
    assert s["top_ips"][0]["hits"] == 2


@pytest.mark.asyncio
async def test_redis_caido_limita_en_memoria_y_no_deja_pasar_todo():
    """Produccion 2026-09-27: REDIS_URL apuntaba a localhost sin Redis y cada
    peticion salia por «allowing request»: el login no tenia limite."""
    from app.core.rate_limiter import RedisRateLimiter

    limiter = RedisRateLimiter("redis://127.0.0.1:1/0")
    resultados = [await limiter.is_allowed("login:1.2.3.4", 3, 60) for _ in range(5)]
    assert resultados == [True, True, True, False, False]
    # Y por clave, como el limitador en memoria.
    assert await limiter.is_allowed("login:5.6.7.8", 3, 60) is True


@pytest.mark.asyncio
async def test_redis_event_loop_closed_tambien_limita_en_memoria():
    """Encontrado corriendo la suite entera (2026-09-28): una conexión de
    redis-py rota bajo pytest-asyncio no siempre sale como redis.RedisError --
    "Event loop is closed" es un RuntimeError liso, de asyncio, por debajo de
    la jerarquía de excepciones de redis-py. El except solo cazaba
    redis.RedisError, así que este caso se colaba sin caer al limitador en
    memoria (justo lo que el incidente de producción de más arriba dice que
    no debe pasar) -- se propagaba como un 500 en vez de degradar."""
    from unittest.mock import AsyncMock

    from app.core.rate_limiter import RedisRateLimiter

    limiter = RedisRateLimiter("redis://127.0.0.1:1/0")
    limiter._redis.incr = AsyncMock(side_effect=RuntimeError("Event loop is closed"))

    resultados = [await limiter.is_allowed("login:9.9.9.9", 3, 60) for _ in range(5)]
    assert resultados == [True, True, True, False, False]



def test_rate_limit_stats_are_bounded_and_pseudonymous() -> None:
    stats = RateLimitStats(max_clients=2)
    stats.record_hit("192.0.2.1", "auth")
    stats.record_hit("192.0.2.2", "auth")
    stats.record_hit("192.0.2.3", "api")

    summary = stats.summary()
    assert summary["total_blocked"] == 3
    assert summary["by_bucket"] == {"auth": 2, "api": 1}
    assert len(stats._hits) == 2
    assert "192.0.2." not in str(summary["top_ips"])
    assert all(item["client_ref"].startswith("anon:") for item in summary["top_ips"])



@pytest.mark.asyncio
async def test_in_memory_rate_limiter_bounds_key_cardinality() -> None:
    limiter = InMemoryRateLimiter(max_keys=3)
    for index in range(10):
        await limiter.is_allowed(f"client:{index}", 1, 60)
    assert len(limiter._hits) == 3



@pytest.mark.asyncio
async def test_in_memory_limiter_overflow_does_not_evict_active_clients() -> None:
    limiter = InMemoryRateLimiter(max_keys=3)
    assert await limiter.is_allowed("active-a", 1, 60) is True
    assert await limiter.is_allowed("active-b", 1, 60) is True

    # Every unknown key shares the reserved overflow bucket once regular
    # capacity is full; churn cannot create a fresh allowance for active-a.
    assert await limiter.is_allowed("new-client-1", 1, 60) is True
    assert await limiter.is_allowed("new-client-2", 1, 60) is False
    assert await limiter.is_allowed("new-client-3", 1, 60) is False
    assert await limiter.is_allowed("active-a", 1, 60) is False
    assert len(limiter._hits) <= 3
    assert "active-a" in limiter._hits
    assert "active-b" in limiter._hits


@pytest.mark.asyncio
async def test_in_memory_limiter_reclaims_only_expired_client_buckets(monkeypatch) -> None:
    from app.core import rate_limiter

    now = 100.0
    monkeypatch.setattr(rate_limiter.time, "monotonic", lambda: now)
    limiter = InMemoryRateLimiter(max_keys=2)
    assert await limiter.is_allowed("old-client", 1, 10) is True

    now = 111.0
    assert await limiter.is_allowed("new-client", 1, 10) is True
    assert "old-client" not in limiter._hits
    assert "new-client" in limiter._hits
    assert len(limiter._hits) <= 2
