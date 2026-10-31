"""responses.selection_policy y fsrs_r_before; study_sessions.current_selection (51.5).

Lo que hará falta para evaluar el motor fuera de línea el día que haya datos
(H.10): por qué se sirvió cada pregunta y la R de FSRS de su skill justo antes
de responderla. Columnas nuevas y nulas: las filas de antes quedan en NULL.

Revision ID: 20261028_response_selection
Revises: 20261027_project_sub_unique
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261028_response_selection"
down_revision = "20261027_project_sub_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("study_sessions", sa.Column("current_selection", sa.String(length=48), nullable=True))
    op.add_column("responses", sa.Column("selection_policy", sa.String(length=48), nullable=True))
    op.add_column("responses", sa.Column("fsrs_r_before", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("responses", "fsrs_r_before")
    op.drop_column("responses", "selection_policy")
    op.drop_column("study_sessions", "current_selection")
