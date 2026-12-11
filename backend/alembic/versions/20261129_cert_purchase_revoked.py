"""Retain refunded certification purchases as revoked audit records.

Revision ID: 20261129_cert_purchase_revoked
Revises: 20261129_credit_ledger_lot_idx
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261129_cert_purchase_revoked"
down_revision = "20261129_credit_ledger_lot_idx"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "certification_purchases",
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.drop_constraint(
        "uq_certification_purchases_user_track",
        "certification_purchases",
        type_="unique",
    )
    op.create_index(
        "uq_certification_purchases_user_track_active",
        "certification_purchases",
        ["user_id", "track_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    revoked = bind.execute(
        sa.text("SELECT count(*) FROM certification_purchases WHERE revoked_at IS NOT NULL")
    ).scalar_one()
    if revoked:
        raise RuntimeError(
            f"{revoked} revoked certification purchase(s) exist; downgrade would restore access "
            "to refunded users. Refusing destructive downgrade."
        )

    op.drop_index(
        "uq_certification_purchases_user_track_active",
        table_name="certification_purchases",
    )
    op.create_unique_constraint(
        "uq_certification_purchases_user_track",
        "certification_purchases",
        ["user_id", "track_id"],
    )
    op.drop_column("certification_purchases", "revoked_at")
