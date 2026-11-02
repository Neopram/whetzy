"""Índice parcial en credit_ledger.lot_id (auditoría 2026-11, H5).

`services/economy.py` agrupa por `lot_id` (`WHERE lot_id IS NOT NULL GROUP BY lot_id`) sobre toda la tabla del
libro de créditos, que solo crece. El índice es **parcial** (solo las filas con lote) y se crea con
`CREATE INDEX CONCURRENTLY`, que no bloquea las escrituras; por eso va en un bloque de autocommit (Postgres no
permite CONCURRENTLY dentro de una transacción). No toca ninguna fila. `downgrade` lo borra también sin bloqueo.

Revision ID: 20261102_credit_ledger_lot_idx
Revises: 20261102_cert_price_numeric
"""
from __future__ import annotations

from alembic import op

revision = "20261102_credit_ledger_lot_idx"
down_revision = "20261102_cert_price_numeric"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_credit_ledger_lot_id "
            "ON credit_ledger (lot_id) WHERE lot_id IS NOT NULL"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ix_credit_ledger_lot_id")
