"""Admin panel models: GDPR requests and the admin action log (44.1)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.db import Base

# `CreditLedger`, `Referral` y `PromoCode` vivian aqui con un esquema propio y
# el mismo `__tablename__` que los de `models/economy.py`, lo que rompia el
# arranque de SQLAlchemy. El que manda es el de economy (lotes FIFO, clave de
# idempotencia, caducidad); aqui solo quedan las tablas que son de admin.



class GDPRRequest(Base):
    __tablename__ = "gdpr_requests"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    export_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


def _current_request_id() -> str | None:
    """Capture the validated HTTP correlation id; none outside a request."""
    from app.core.logging import get_request_id

    value = get_request_id()
    return value if value != "-" else None


class AdminActionLog(Base):
    """Registro de administración (44.1, `docs/PLAN_BACKOFFICE.md` B6).

    Una fila por cada vez que el dueño abre la ficha de alguien (`view`) o actúa
    sobre su cuenta (44.2). Solo se añade: ninguna ruta la edita ni la borra. Si
    se purga el actor o el afectado, la acción mínima queda sin identidades, payload
    ni metadatos de red/correlación.
    """

    __tablename__ = "admin_action_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # A row is written in the same transaction as the committed admin action.
    result: Mapped[str] = mapped_column(
        String(16), nullable=False, default="success", server_default="success"
    )
    # Captured automatically at INSERT from the validated RequestIDMiddleware context.
    request_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, default=_current_request_id, index=True
    )
    # Reserved account mutations are bound to one live Owner session and one
    # idempotency key. Historical rows and non-mutating "view" entries remain NULL.
    actor_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("user_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    request_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # Obligatorio en las acciones (44.2); `view` no lo lleva.
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )


Index(
    "uq_admin_action_log_idempotency_key",
    AdminActionLog.idempotency_key,
    unique=True,
    postgresql_where=text("idempotency_key IS NOT NULL"),
    sqlite_where=text("idempotency_key IS NOT NULL"),
)


class AdminActionFailure(Base):
    """Independent record of failed admin requests; never shares the action transaction."""

    __tablename__ = "admin_action_failures"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    route: Mapped[str] = mapped_column(String(255), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    error_type: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
