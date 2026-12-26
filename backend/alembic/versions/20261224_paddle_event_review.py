"""Track manual-review state for Paddle subscription webhook events.

Revision ID: 20261224_paddle_event_review
Revises: 20261116_skill_bkt_params
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261224_paddle_event_review"
down_revision = "20261116_skill_bkt_params"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "paddle_events",
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_paddle_events_user_id_users",
        "paddle_events",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_paddle_events_user_id", "paddle_events", ["user_id"])
    op.add_column(
        "paddle_events",
        sa.Column(
            "processing_status",
            sa.String(length=24),
            nullable=False,
            server_default=sa.text("'processed'"),
        ),
    )
    op.add_column(
        "paddle_events",
        sa.Column("review_reason", sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("paddle_events", "review_reason")
    op.drop_index("ix_paddle_events_user_id", table_name="paddle_events")
    op.drop_constraint("fk_paddle_events_user_id_users", "paddle_events", type_="foreignkey")
    op.drop_column("paddle_events", "user_id")
    op.drop_column("paddle_events", "processing_status")
