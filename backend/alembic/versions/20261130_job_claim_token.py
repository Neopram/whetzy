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
    op.add_column("jobs", sa.Column("heartbeat_at", sa.TIMESTAMP(), nullable=True))
    op.add_column("jobs", sa.Column("lease_expires_at", sa.TIMESTAMP(), nullable=True))
    op.create_index(
        "ix_jobs_status_lease_expires_at", "jobs", ["status", "lease_expires_at"], unique=False
    )
    op.create_index(
        "ix_jobs_status_created_at_id", "jobs", ["status", "created_at", "id"], unique=False
    )


def downgrade() -> None:
    bind = op.get_bind()
    active_claims = bind.execute(
        sa.text(
            "SELECT count(*) FROM jobs WHERE claim_token IS NOT NULL "
            "OR heartbeat_at IS NOT NULL OR lease_expires_at IS NOT NULL"
        )
    ).scalar_one()
    if active_claims:
        raise RuntimeError(
            f"{active_claims} job row(s) retain claim/lease evidence; "
            "refusing to discard worker ownership state"
        )
    op.drop_index("ix_jobs_status_created_at_id", table_name="jobs")
    op.drop_index("ix_jobs_status_lease_expires_at", table_name="jobs")
    op.drop_column("jobs", "lease_expires_at")
    op.drop_column("jobs", "heartbeat_at")
    op.drop_column("jobs", "claim_token")
