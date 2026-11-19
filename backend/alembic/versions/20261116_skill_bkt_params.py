"""skill_bkt_params: persistir los parametros BKT por skill (BUILD-08, G1).

``BKTModel.set_params()`` existia desde que se escribio el motor adaptativo y
nadie lo llamaba jamas: todas las skills usaban los mismos valores por
defecto, de modo que la parametrizacion por skill era codigo muerto. Esta
tabla guarda los parametros para que el motor los lea de la base de datos en
lugar de una constante en el codigo.

``app/services/engine/bkt_params.py`` la rellena:

- ``source="prior"``: derivado de las preguntas de la propia skill. ``p_g`` y
  ``p_s`` son propiedades del item, y la base ya guarda parametros de item
  calibrados (``questions.guessing``, ``questions.discrimination``), asi que
  el prior sale de datos reales y no de una suposicion. ``p_t`` y ``p_l0`` son
  propiedades del alumno, sin equivalente a nivel de item: se quedan en los
  valores documentados hasta que haya respuestas suficientes para ajustarlos.
- ``source="calibrated"``: ajustado con las respuestas observadas, cuando ya
  haya suficientes (``CALIBRATION_MIN_RESPONSES`` / ``CALIBRATION_MIN_USERS``).

No borra filas de skills retiradas: sus parametros son inocuos y conservan el
historial de los valores de dominio ya guardados en ``user_skill_states``.

Revision ID: 20261116_skill_bkt_params
Revises: 20261113_questions_is_active
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261116_skill_bkt_params"
down_revision = "20261113_questions_is_active"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "skill_bkt_params",
        sa.Column("skill_id", sa.String(length=64), nullable=False),
        sa.Column("p_l0", sa.Float(), nullable=False, server_default="0.1"),
        sa.Column("p_t", sa.Float(), nullable=False, server_default="0.2"),
        sa.Column("p_g", sa.Float(), nullable=False, server_default="0.25"),
        sa.Column("p_s", sa.Float(), nullable=False, server_default="0.1"),
        sa.Column("p_dk_known", sa.Float(), nullable=False, server_default="0.05"),
        sa.Column("p_dk_unknown", sa.Float(), nullable=False, server_default="0.8"),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="prior"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("skill_id"),
    )


def downgrade() -> None:
    op.drop_table("skill_bkt_params")
