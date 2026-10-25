"""study_sessions.module_id / domain_id: el alcance de «Practicar» viaja con la sesión.

`/quiz/start` acepta `module_id` y `domain_id` (Hoy por dominios, 2026-10-26), pero
la sesión solo guardaba `track_id` y `skill_id`: `/quiz/answer` volvía a elegir
candidatos sin el módulo o el dominio y, desde la segunda pregunta, salía de
cualquier módulo desbloqueado. Dos columnas nullable, sin FK (como `track_id` y
`skill_id` de la misma tabla): las sesiones existentes quedan sin alcance, que es
lo que tenían.

Revision ID: 20261026_quiz_scope
Revises: 20261022_perfil_publico
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261026_quiz_scope"
down_revision = "20261022_perfil_publico"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("study_sessions", sa.Column("module_id", sa.String(length=64), nullable=True))
    op.add_column("study_sessions", sa.Column("domain_id", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("study_sessions", "domain_id")
    op.drop_column("study_sessions", "module_id")
