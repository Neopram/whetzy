"""Persist exact adaptive-engine transition inputs and outputs.

Revision ID: 20261130_engine_transition_snapshots
Revises: 20261130_session_delivery_snapshots
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_engine_transition_snapshots"
down_revision = "20261130_session_delivery_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "responses",
        sa.Column("engine_transition_snapshot", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    bind = op.get_bind()
    count = bind.execute(
        sa.text(
            "SELECT count(*) FROM responses "
            "WHERE engine_transition_snapshot IS NOT NULL"
        )
    ).scalar_one()
    if count:
        raise RuntimeError(
            f"{count} engine transition snapshot(s) exist; "
            "refusing to discard adaptive evidence"
        )
    op.drop_column("responses", "engine_transition_snapshot")
