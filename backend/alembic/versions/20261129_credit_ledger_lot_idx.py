"""Add a partial concurrent index for credit-ledger lot aggregation.

Revision ID: 20261129_credit_ledger_lot_idx
Revises: 20261129_cert_price_numeric
"""
from __future__ import annotations

from alembic import op

revision = "20261129_credit_ledger_lot_idx"
down_revision = "20261129_cert_price_numeric"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL forbids CREATE INDEX CONCURRENTLY inside a transaction.
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_credit_ledger_lot_id "
            "ON credit_ledger (lot_id) WHERE lot_id IS NOT NULL"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ix_credit_ledger_lot_id")
