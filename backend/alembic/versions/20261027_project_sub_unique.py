"""project_submissions: una fila por alumno y proyecto (índice único).

`POST /projects/{slug}/start` miraba si existía la entrega y luego insertaba:
dos peticiones a la vez (el efecto de ProjectRunner corre dos veces en
StrictMode; dos pestañas) pasaban las dos la comprobación y dejaban dos filas.
Desde ahí `GET progress` y `submit-step` devolvían 500 (`scalar_one_or_none`
con dos filas). Medido el 2026-10-27 contra Postgres: 95 de 100 pares de
`start` simultáneos acababan con dos filas; en el e2e de aprender.spec.ts,
1 de cada 20.

Antes del índice se borran los duplicados que ya existan. No se pierde trabajo:
con dos filas, cada `submit-step` de ese par fallaba antes de guardar, así que
todas siguen como las dejó `start`. Aun así se queda la más avanzada.

Revision ID: 20261027_project_sub_unique
Revises: 20261026_report_resolved
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261027_project_sub_unique"
down_revision = "20261026_report_resolved"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            DELETE FROM project_submissions WHERE id IN (
                SELECT id FROM (
                    SELECT id, ROW_NUMBER() OVER (
                        PARTITION BY user_id, project_id
                        ORDER BY completed DESC, current_step DESC, started_at, id
                    ) AS rn
                    FROM project_submissions
                ) ranked
                WHERE rn > 1
            )
            """
        )
    )
    # batch: en Postgres es un ALTER normal; en SQLite (tests) recrea la tabla.
    with op.batch_alter_table("project_submissions") as batch:
        batch.create_unique_constraint(
            "uq_project_submissions_user_project", ["user_id", "project_id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("project_submissions") as batch:
        batch.drop_constraint("uq_project_submissions_user_project", type_="unique")
