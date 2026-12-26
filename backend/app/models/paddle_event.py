"""Privacy-minimal Paddle webhook receipt, deduplication and ordering ledger.

Raw subscription identifiers are stored as HMAC references in new rows.
`event_id` remains as the provider's idempotency key. A nullable internal
`user_id` is used for safe ordering and Owner review; account deletion sets
it to NULL while retaining the provider event id to prevent replay.
Only `processed` events advance ordering. Manual-review/ignored events remain
visible to the Owner without changing subscription access.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class PaddleEvent(Base):
    __tablename__ = "paddle_events"

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="processed", server_default="processed"
    )
    review_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
