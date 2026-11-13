"""questions.is_active: retirar una pregunta sin borrarla (S.12/ADR-49).

El banco de preguntas solo crecía: ``content_loader`` hacía upsert de lo que
seguía en los JSON, pero una pregunta retirada del catálogo permanecía
seleccionable en práctica y repaso. Con esta columna el cargador la retira con
``is_active = false`` y ``_select_question()`` la filtra, igual que ya se hace
con ``tracks.is_active``. No se borra ninguna fila: los intentos, las
respuestas y el Elo histórico se conservan.

``server_default`` true: todas las preguntas que existen hoy siguen en el
catalogo, así que ninguna cambia de estado al aplicar la migración.

Revision ID: 20261113_questions_is_active
Revises: 20261106_refresh_rotation
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261113_questions_is_active"
down_revision = "20261106_refresh_rotation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "questions",
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("questions", "is_active")