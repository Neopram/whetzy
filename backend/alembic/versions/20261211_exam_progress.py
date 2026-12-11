"""Persist timed-exam answers and current position for reload recovery.

Revision ID: 20261211_exam_progress
Revises: 20261130_admin_failure_audit
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261211_exam_progress"
down_revision = "20261130_admin_failure_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "mock_exam_attempts",
        sa.Column("saved_answers", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )
    op.add_column(
        "mock_exam_attempts",
        sa.Column("current_index", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "mock_exam_attempts",
        sa.Column("progress_version", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    row = bind.execute(
        sa.text(
            "SELECT count(*) FROM mock_exam_attempts "
            "WHERE saved_answers <> '{}' OR current_index <> 0 OR progress_version <> 0"
        )
    ).scalar_one()
    if row:
        raise RuntimeError(
            f"{row} timed exam attempt(s) contain saved progress; refusing to discard learner work"
        )
    op.drop_column("mock_exam_attempts", "progress_version")
    op.drop_column("mock_exam_attempts", "current_index")
    op.drop_column("mock_exam_attempts", "saved_answers")
