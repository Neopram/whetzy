"""Add PostgreSQL-backed HMAC nonce and LLM daily budget stores.

Revision ID: 20261128_shared_controls
Revises: 20261116_skill_bkt_params
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261128_shared_controls"
down_revision = "20261116_skill_bkt_params"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "admin_request_nonces",
        sa.Column("environment", sa.String(length=16), nullable=False),
        sa.Column("nonce_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "environment", "nonce_hash", name="pk_admin_request_nonces"
        ),
    )
    op.create_index(
        "ix_admin_request_nonces_expires_at",
        "admin_request_nonces",
        ["expires_at"],
        unique=False,
    )
    op.create_table(
        "llm_daily_budgets",
        sa.Column("environment", sa.String(length=16), nullable=False),
        sa.Column("utc_date", sa.Date(), nullable=False),
        sa.Column("calls", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "calls >= 0", name="ck_llm_daily_budgets_calls_nonnegative"
        ),
        sa.PrimaryKeyConstraint(
            "environment", "utc_date", name="pk_llm_daily_budgets"
        ),
    )

    op.create_table(
        "shared_rate_limit_buckets",
        sa.Column("environment", sa.String(length=16), nullable=False),
        sa.Column("bucket_hash", sa.String(length=64), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("hits", sa.Integer(), server_default="0", nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "hits >= 0", name="ck_shared_rate_limit_buckets_hits_nonnegative"
        ),
        sa.PrimaryKeyConstraint(
            "environment", "bucket_hash", "window_start",
            name="pk_shared_rate_limit_buckets"
        ),
    )
    op.create_index(
        "ix_shared_rate_limit_buckets_expires_at",
        "shared_rate_limit_buckets",
        ["expires_at"],
        unique=False,
    )



def downgrade() -> None:
    op.drop_index(
        "ix_shared_rate_limit_buckets_expires_at",
        table_name="shared_rate_limit_buckets",
    )
    op.drop_table("shared_rate_limit_buckets")
    op.drop_table("llm_daily_budgets")
    op.drop_index(
        "ix_admin_request_nonces_expires_at",
        table_name="admin_request_nonces",
    )
    op.drop_table("admin_request_nonces")
