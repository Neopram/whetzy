"""Create an idempotency and ordering ledger for external billing provider events.

Revision ID: 20261130_provider_event_log
Revises: 20261130_job_claim_token
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_provider_event_log"
down_revision = "20261130_job_claim_token"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "billing_provider_events",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(length=16), nullable=False),
        sa.Column("event_id", sa.String(length=100), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "event_id", name="uq_billing_provider_event"),
    )
    op.create_index(
        "ix_billing_provider_events_user_time",
        "billing_provider_events",
        ["provider", "user_id", "occurred_at"],
    )


def downgrade() -> None:
    # Provider event identities are the only durable evidence for deduplicated
    # billing conflicts. Never discard them implicitly during a schema rollback.
    existing = op.get_bind().execute(
        sa.text("SELECT 1 FROM billing_provider_events LIMIT 1")
    ).first()
    if existing is not None:
        raise RuntimeError(
            "Refusing to drop billing_provider_events while provider review evidence exists"
        )
    op.drop_index("ix_billing_provider_events_user_time", table_name="billing_provider_events")
    op.drop_table("billing_provider_events")
