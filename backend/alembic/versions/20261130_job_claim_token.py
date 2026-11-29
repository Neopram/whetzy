"""Add a nullable ownership token to background job claims.

Revision ID: 20261130_job_claim_token
Revises: 20261130_admin_action_log_context
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_job_claim_token"
down_revision = "20261130_admin_action_log_context"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nullable for compatibility with queued/terminal rows created by older
    # application versions. New claims populate a fresh UUID transactionally.
    op.add_column(
        "jobs",
        sa.Column("claim_token", sa.Uuid(as_uuid=True), nullable=True),
    )


def downgrade() -> None:
    bind = op.get_bind()
    claimed = bind.execute(
        sa.text("SELECT count(*) FROM jobs WHERE claim_token IS NOT NULL")
    ).scalar_one()
    if claimed:
        raise RuntimeError(
            f"{claimed} job claim token(s) still exist; refusing to discard claim ownership evidence"
        )
    op.drop_column("jobs", "claim_token")
