"""Shared security, cost and rate-limit controls stored transactionally in PostgreSQL.

Redis is an optional adapter for explicitly configured local development.
Deployed anti-replay, tutor budget and HTTP rate limiting all use this store.
"""
from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.db import AsyncSessionLocal
from app.models.shared_controls import AdminRequestNonce, LLMDailyBudget, RateLimitCounter


def _insert_for_dialect(session: Any, table: Any) -> Any:
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        return postgresql_insert(table)
    if dialect == "sqlite":
        return sqlite_insert(table)
    raise RuntimeError(f"Unsupported shared-control database dialect: {dialect}")


class SharedControlStore:
    """Atomic state shared by multiple application processes and replicas."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession] = AsyncSessionLocal) -> None:
        self._session_factory = session_factory

    async def claim_admin_nonce(
        self,
        environment: str,
        nonce: str,
        *,
        ttl_seconds: int = 600,
        now: datetime | None = None,
    ) -> bool:
        """Atomically claim a nonce once across workers; remove expired claims first."""
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        if not environment or len(environment) > 16:
            raise ValueError("environment must contain 1–16 characters")
        if not isinstance(nonce, str) or not 16 <= len(nonce) <= 128:
            raise ValueError("nonce must contain 16–128 characters")

        instant = now or datetime.now(UTC)
        expires_at = instant + timedelta(seconds=ttl_seconds)
        nonce_hash = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        table = AdminRequestNonce.__table__

        async with self._session_factory() as session:
            async with session.begin():
                # This indexed cleanup is scoped to the short replay window. It
                # bounds table growth without a second scheduler or service.
                await session.execute(
                    delete(table).where(table.c.expires_at <= instant)
                )
                statement = (
                    _insert_for_dialect(session, table)
                    .values(
                        environment=environment,
                        nonce_hash=nonce_hash,
                        created_at=instant,
                        expires_at=expires_at,
                    )
                    .on_conflict_do_nothing(
                        index_elements=[table.c.environment, table.c.nonce_hash]
                    )
                    .returning(table.c.nonce_hash)
                )
                claimed = (await session.execute(statement)).scalar_one_or_none()
                return claimed is not None

    async def take_daily_llm_budget(
        self,
        environment: str,
        utc_date: date,
        limit: int,
        *,
        now: datetime | None = None,
    ) -> bool:
        """Consume one daily call atomically, never incrementing beyond the cap."""
        if limit < 0:
            raise ValueError("limit must be non-negative")
        if limit == 0:
            return True
        if not environment or len(environment) > 16:
            raise ValueError("environment must contain 1–16 characters")

        instant = now or datetime.now(UTC)
        table = LLMDailyBudget.__table__
        async with self._session_factory() as session:
            statement = (
                _insert_for_dialect(session, table)
                .values(
                    environment=environment,
                    utc_date=utc_date,
                    calls=1,
                    updated_at=instant,
                )
                .on_conflict_do_update(
                    index_elements=[table.c.environment, table.c.utc_date],
                    set_={
                        "calls": table.c.calls + 1,
                        "updated_at": instant,
                    },
                    where=table.c.calls < limit,
                )
                .returning(table.c.calls)
            )
            async with session.begin():
                consumed = (await session.execute(statement)).scalar_one_or_none()
                return consumed is not None


    async def consume_rate_limit_bucket(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        *,
        cleanup: bool = False,
        now: datetime | None = None,
    ) -> bool:
        """Atomically consume one fixed-window request slot across app workers."""
        if limit < 1:
            return False
        if window_seconds < 1:
            raise ValueError("window_seconds must be positive")

        instant = now or datetime.now(UTC)
        window_start = int(instant.timestamp()) // window_seconds * window_seconds
        # The source key contains client IP and a route class. Store only a
        # keyed digest so a database dump cannot be used to enumerate IPs.
        secret = settings.SECRET_KEY.encode("utf-8")
        material = f"{settings.ENVIRONMENT}:{window_seconds}:{key}".encode("utf-8")
        bucket_hash = hmac.new(secret, material, hashlib.sha256).hexdigest()
        table = RateLimitCounter.__table__

        async with self._session_factory() as session:
            async with session.begin():
                if cleanup:
                    await session.execute(
                        delete(table).where(
                            table.c.window_start < window_start - (2 * window_seconds)
                        )
                    )
                statement = (
                    _insert_for_dialect(session, table)
                    .values(
                        bucket_hash=bucket_hash,
                        window_start=window_start,
                        hits=1,
                        updated_at=instant,
                    )
                    .on_conflict_do_update(
                        index_elements=[table.c.bucket_hash, table.c.window_start],
                        set_={
                            "hits": table.c.hits + 1,
                            "updated_at": instant,
                        },
                        where=table.c.hits < limit,
                    )
                    .returning(table.c.hits)
                )
                consumed = (await session.execute(statement)).scalar_one_or_none()
                return consumed is not None


shared_control_store = SharedControlStore()


async def claim_admin_nonce(environment: str, nonce: str, *, ttl_seconds: int = 600) -> bool:
    return await shared_control_store.claim_admin_nonce(environment, nonce, ttl_seconds=ttl_seconds)


async def take_daily_llm_budget(environment: str, utc_date: date, limit: int) -> bool:
    return await shared_control_store.take_daily_llm_budget(environment, utc_date, limit)


async def consume_rate_limit_bucket(
    key: str, limit: int, window_seconds: int, *, cleanup: bool = False
) -> bool:
    return await shared_control_store.consume_rate_limit_bucket(
        key, limit, window_seconds, cleanup=cleanup
    )
