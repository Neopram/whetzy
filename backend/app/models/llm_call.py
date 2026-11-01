"""Una llamada a un LLM (54.1, ADR-95 #3 y #8): qué proveedor y modelo, cuántos tokens, cuánto tardó
y cómo acabó.

**Lo que no guarda, a propósito:** ni `user_id`, ni el texto del prompt, ni el de la respuesta. Es el
registro de la llamada, no de la persona (ADR-95 #8); el uso por usuario sigue en `tutor_usage`.

Los tokens y el coste son `NULL` cuando no se conocen. Nunca 0 ni estimados: un 0 sería un dato falso.
`cost_usd` solo se rellena si había un precio verificable (fuente y fecha) en `data/llm_prices.json`
en el momento de la llamada, y `price_ref` dice de dónde salió. Lo registrado no se recalcula después.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class LLMCall(Base):
    __tablename__ = "llm_calls"
    __table_args__ = (Index("ix_llm_calls_provider_model_created", "provider", "model", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    # Para qué se llamó: tutor | content_agent | content_qa | unknown.
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    provider: Mapped[str] = mapped_column(String(48), nullable=False)
    model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # ok | error | budget_exhausted
    outcome: Mapped[str] = mapped_column(String(24), nullable=False)
    # timeout | transport | http_429 | http_5xx | http_4xx | http_other | cancelled | other (NULL si ok)
    error_kind: Mapped[str | None] = mapped_column(String(24), nullable=True)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    prompt_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completion_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 8), nullable=True)
    price_ref: Mapped[str | None] = mapped_column(String(300), nullable=True)
