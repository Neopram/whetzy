"""user_reports.resolved_at / resolved_by_id: los reportes tienen estado (App Store 1.2).

Apple pide «timely responses to concerns» a quien reporta contenido. Hasta ahora
un reporte era un registro que nadie leía; con esto el dueño lo ve en su bandeja
(`/admin/moderation/reports`) y lo marca resuelto. El motivo de la resolución va
en `admin_action_log`, como las demás acciones del back-office. Los reportes que
ya existen quedan abiertos: nadie los había revisado.

Revision ID: 20261026_report_resolved
Revises: 20261026_quiz_scope
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261026_report_resolved"
down_revision = "20261026_quiz_scope"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # batch: en Postgres es un ALTER normal; en SQLite (tests) recrea la tabla,
    # que es la única forma de añadirle una clave foránea.
    with op.batch_alter_table("user_reports") as batch:
        batch.add_column(sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("resolved_by_id", sa.Uuid(), nullable=True))
        batch.create_foreign_key(
            "fk_user_reports_resolved_by_id_users", "users", ["resolved_by_id"], ["id"], ondelete="SET NULL"
        )


def downgrade() -> None:
    with op.batch_alter_table("user_reports") as batch:
        batch.drop_constraint("fk_user_reports_resolved_by_id_users", type_="foreignkey")
        batch.drop_column("resolved_by_id")
        batch.drop_column("resolved_at")
