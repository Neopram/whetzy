"""Add outcome and bounded request correlation to admin action history.

Revision ID: 20261130_admin_action_log_context
Revises: 20261130_learning_assistance_events
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_admin_action_log_context"
down_revision = "20261130_learning_assistance_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing immutable audit rows get an explicit success value. The row is
    # written in the same transaction as the successful admin mutation.
    op.add_column(
        "admin_action_log",
        sa.Column(
            "result",
            sa.String(length=16),
            server_default=sa.text("'success'"),
            nullable=False,
        ),
    )
    op.add_column(
        "admin_action_log",
        sa.Column("request_id", sa.String(length=64), nullable=True),
    )
    op.create_index(
        "ix_admin_action_log_request_id",
        "admin_action_log",
        ["request_id"],
        unique=False,
    )


def downgrade() -> None:
    bind = op.get_bind()
    correlated_or_non_success = bind.execute(
        sa.text(
            "SELECT count(*) FROM admin_action_log "
            "WHERE result <> 'success' OR request_id IS NOT NULL"
        )
    ).scalar_one()
    if correlated_or_non_success:
        raise RuntimeError(
            f"{correlated_or_non_success} admin audit row(s) contain outcome/correlation "
            "evidence; refusing to discard it during downgrade"
        )

    op.drop_index("ix_admin_action_log_request_id", table_name="admin_action_log")
    op.drop_column("admin_action_log", "request_id")
    op.drop_column("admin_action_log", "result")
