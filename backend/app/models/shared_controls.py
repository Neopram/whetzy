"""Persistent cross-worker controls backed by the existing PostgreSQL database.

These rows are operational coordination state, not learner analytics. The
raw HMAC nonce is never stored; only its SHA-256 digest is persisted.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import BigInteger, CheckConstraint, Date, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AdminRequestNonce(Base):
    """One-time HMAC nonce claim shared across all API workers."""

    __tablename__ = "admin_request_nonces"
    __table_args__ = (Index("ix_admin_request_nonces_expires_at", "expires_at"),)

    environment: Mapped[str] = mapped_column(String(16), primary_key=True)
    nonce_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LLMDailyBudget(Base):
    """Atomic daily call budget shared across all API workers."""

    __tablename__ = "llm_daily_budgets"
    __table_args__ = (CheckConstraint("calls >= 0", name="ck_llm_daily_budgets_calls_nonnegative"),)

    environment: Mapped[str] = mapped_column(String(16), primary_key=True)
    utc_date: Mapped[date] = mapped_column(Date, primary_key=True)
    calls: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class RateLimitCounter(Base):
    """Fixed-window rate-limit counter; the client key is stored as a keyed digest."""

    __tablename__ = "rate_limit_counters"
    __table_args__ = (
        Index("ix_rate_limit_counters_window_start", "window_start"),
        CheckConstraint("hits >= 0", name="ck_rate_limit_counters_hits_nonnegative"),
    )

    bucket_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    hits: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
