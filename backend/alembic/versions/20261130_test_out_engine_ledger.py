"""Persist private engine transition ledger for non-Response test-outs.

Revision ID: 20261130_test_out_engine_ledger
Revises: 20261130_engine_transition_snapshots
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_test_out_engine_ledger"
down_revision = "20261130_engine_transition_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "mock_exam_attempts",
        sa.Column("engine_transition_ledger", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    bind = op.get_bind()
    count = bind.execute(
        sa.text(
            "SELECT count(*) FROM mock_exam_attempts "
            "WHERE engine_transition_ledger IS NOT NULL"
        )
    ).scalar_one()
    if count:
        raise RuntimeError(
            f"{count} test-out engine ledger(s) exist; "
            "refusing to discard adaptive evidence"
        )
    op.drop_column("mock_exam_attempts", "engine_transition_ledger")
