"""Persistent cross-worker controls backed by the existing PostgreSQL database.

These rows are operational coordination state, not learner analytics. Raw
HMAC nonces are never stored; only their SHA-256 digests are persisted.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class AdminRequestNonce(Base):
    """One-time HMAC nonce claim shared across all API workers."""

    __tablename__ = "admin_request_nonces"
    __table_args__ = (
        Index("ix_admin_request_nonces_expires_at", "expires_at"),
    )

    environment: Mapped[str] = mapped_column(String(16), primary_key=True)
    nonce_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class LLMDailyBudget(Base):
    """Atomic daily call budget shared across all API workers."""

    __tablename__ = "llm_daily_budgets"
    __table_args__ = (
        CheckConstraint("calls >= 0", name="ck_llm_daily_budgets_calls_nonnegative"),
    )

    environment: Mapped[str] = mapped_column(String(16), primary_key=True)
    utc_date: Mapped[date] = mapped_column(Date, primary_key=True)
    calls: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class SharedRateLimitBucket(Base):
    """Fixed-window sensitive-route counters shared across API workers."""

    __tablename__ = "shared_rate_limit_buckets"
    __table_args__ = (
        CheckConstraint("hits >= 0", name="ck_shared_rate_limit_buckets_hits_nonnegative"),
        Index("ix_shared_rate_limit_buckets_expires_at", "expires_at"),
    )

    environment: Mapped[str] = mapped_column(String(16), primary_key=True)
    bucket_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True
    )
    hits: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
