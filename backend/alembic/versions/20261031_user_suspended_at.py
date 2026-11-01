"""users.suspended_at: la suspensión deja de confundirse con un borrado pendiente (54.1).

Hasta ahora «suspendida» y «borrado en gracia» eran la misma cosa, `is_active = false`,
y cada una podía levantar la otra. Con `suspended_at` son dos marcas independientes.

Relleno: una cuenta inactiva sin solicitud de borrado vigente (pendiente o cumplida; una
`cancelled` ya no cuenta, pues cancelar reactivaba la cuenta) es una suspensión que ya existía
(las inactivas por borrado, pendiente o purgado, tienen su `gdpr_requests`).

Revision ID: 20261031_user_suspended_at
Revises: 20261028_response_selection
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261031_user_suspended_at"
down_revision = "20261028_response_selection"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True))
    op.execute(
        """
        UPDATE users SET suspended_at = CURRENT_TIMESTAMP
        WHERE is_active = false
          AND NOT EXISTS (
              SELECT 1 FROM gdpr_requests g
              WHERE g.user_id = users.id AND g.request_type = 'deletion'
              AND g.status <> 'cancelled'
          )
        """
    )


def downgrade() -> None:
    op.drop_column("users", "suspended_at")
