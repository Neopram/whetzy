"""Freeze timed-exam delivery and grading inputs at attempt creation.

Revision ID: 20261130_exam_question_snapshots
Revises: 20261129_cert_purchase_revoked
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_exam_question_snapshots"
down_revision = "20261129_cert_purchase_revoked"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "mock_exam_attempts",
        sa.Column("question_snapshots", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    # Snapshot data is audit evidence. Refuse a downgrade that would erase it.
    bind = op.get_bind()
    count = bind.execute(
        sa.text("SELECT count(*) FROM mock_exam_attempts WHERE question_snapshots IS NOT NULL")
    ).scalar_one()
    if count:
        raise RuntimeError(
            f"{count} timed exam snapshot(s) exist; refusing to discard immutable exam evidence"
        )
    op.drop_column("mock_exam_attempts", "question_snapshots")
