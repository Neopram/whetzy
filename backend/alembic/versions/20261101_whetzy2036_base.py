"""Base WHETZY 2036 (P0 + P1): ciclo de vida de la cuenta y cuentas internas.

Una sola migración para toda la tanda (una migración por PR, SESIONES §5).

P0-D, métricas: `users.is_internal` (cuentas de pruebas o del equipo, fuera de
las métricas de negocio). Falso para todas al migrar.

P0-A, ciclo de vida: `users.suspended_at` y `suspended_reason`. Hasta ahora la
suspensión y el borrado pendiente compartían `is_active=False`; ahora la
suspensión tiene su propia columna e `is_active` es el resultado
(`services/account_lifecycle.py`). Las cuentas ya inactivas sin ninguna
solicitud de borrado eran suspensiones: se marcan como tales para que el
cambio no las reactive ni las confunda con un borrado.

Revision ID: 20261101_whetzy2036_base
Revises: 20261028_response_selection
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261101_whetzy2036_base"
down_revision = "20261028_response_selection"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("is_internal", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.add_column("users", sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("suspended_reason", sa.String(length=500), nullable=True))
    op.execute(
        """
        UPDATE users SET suspended_at = CURRENT_TIMESTAMP
        WHERE is_active = false
          AND NOT EXISTS (
            SELECT 1 FROM gdpr_requests g
            WHERE g.user_id = users.id AND g.request_type = 'deletion'
              AND g.status IN ('pending', 'completed')
          )
        """
    )


def downgrade() -> None:
    op.drop_column("users", "suspended_reason")
    op.drop_column("users", "suspended_at")
    op.drop_column("users", "is_internal")
