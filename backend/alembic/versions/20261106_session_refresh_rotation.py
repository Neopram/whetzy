"""user_sessions: la cadena de refresh de cada sesión (S-3).

`refresh_jti` es el identificador del refresh vigente, `prev_refresh_jti` el anterior y `refreshed_at`
cuándo se rotó. Las tres son anulables: las sesiones anteriores a este cambio las tienen vacías y su
primer refresh entra en la cadena. `downgrade` las borra; no toca ninguna fila.

Revision ID: 20261106_refresh_rotation
Revises: 20261101_llm_calls
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261106_refresh_rotation"
down_revision = "20261101_llm_calls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("user_sessions", sa.Column("refresh_jti", sa.String(length=32), nullable=True))
    op.add_column("user_sessions", sa.Column("prev_refresh_jti", sa.String(length=32), nullable=True))
    op.add_column("user_sessions", sa.Column("refreshed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("user_sessions", "refreshed_at")
    op.drop_column("user_sessions", "prev_refresh_jti")
    op.drop_column("user_sessions", "refresh_jti")
