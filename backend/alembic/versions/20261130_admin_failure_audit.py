"""Persist failed admin request evidence independently of action transactions.

Revision ID: 20261130_admin_failure_audit
Revises: 20261130_provider_event_log
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_admin_failure_audit"
down_revision = "20261130_provider_event_log"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "admin_action_failures",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("method", sa.String(length=16), nullable=False),
        sa.Column("route", sa.String(length=255), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("error_type", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_admin_action_failures_request_id", "admin_action_failures", ["request_id"])
    op.create_index("ix_admin_action_failures_created_at", "admin_action_failures", ["created_at"])


def downgrade() -> None:
    existing = op.get_bind().execute(
        sa.text("SELECT 1 FROM admin_action_failures LIMIT 1")
    ).first()
    if existing is not None:
        raise RuntimeError(
            "Refusing to drop admin_action_failures while failure evidence exists"
        )
    op.drop_index("ix_admin_action_failures_created_at", table_name="admin_action_failures")
    op.drop_index("ix_admin_action_failures_request_id", table_name="admin_action_failures")
    op.drop_table("admin_action_failures")
