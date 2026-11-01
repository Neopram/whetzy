"""admin_action_log.result y request_id (54.2).

Cada acción del panel deja ahora su resultado (`ok`, `denied`, `error`) y el identificador de
la petición, para poder cruzar una fila con un fallo. Las filas anteriores quedan `ok` y sin
`request_id` (no se inventa lo que no se guardó).

Revision ID: 20261102_admin_audit_result
Revises: 20261101_whetzy2036_base
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261102_admin_audit_result"
down_revision = "20261101_whetzy2036_base"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_action_log",
        sa.Column("result", sa.String(length=16), server_default="ok", nullable=False),
    )
    op.add_column("admin_action_log", sa.Column("request_id", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("admin_action_log", "request_id")
    op.drop_column("admin_action_log", "result")
