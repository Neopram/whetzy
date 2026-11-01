"""llm_calls: el registro de las llamadas a un LLM (54.1, ADR-95).

Proveedor, modelo, tokens de entrada y salida, latencia, error y coste. **Sin `user_id` y sin el texto
del prompt ni de la respuesta** (ADR-95 #8). Los tokens y el coste son NULL cuando no se conocen; el
coste solo se rellena con un precio verificable (fuente y fecha). Tabla nueva: no toca ninguna fila de las
que ya hay, y `downgrade` la borra entera.

Revision ID: 20261101_llm_calls
Revises: 20261028_response_selection
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261101_llm_calls"
down_revision = "20261028_response_selection"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "llm_calls",
        sa.Column("id", sa.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("provider", sa.String(length=48), nullable=False),
        sa.Column("model", sa.String(length=120), nullable=True),
        sa.Column("outcome", sa.String(length=24), nullable=False),
        sa.Column("error_kind", sa.String(length=24), nullable=True),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("prompt_tokens", sa.Integer(), nullable=True),
        sa.Column("completion_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("cost_usd", sa.Numeric(precision=12, scale=8), nullable=True),
        sa.Column("price_ref", sa.String(length=300), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_llm_calls_created_at", "llm_calls", ["created_at"])
    op.create_index("ix_llm_calls_provider_model_created", "llm_calls", ["provider", "model", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_llm_calls_provider_model_created", table_name="llm_calls")
    op.drop_index("ix_llm_calls_created_at", table_name="llm_calls")
    op.drop_table("llm_calls")
