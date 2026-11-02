"""certification_purchases.revoked_at: un reembolso revoca la compra, no la borra (auditoría 2026-11, H6).

Antes, `revoke_purchase_by_external_ref` borraba la fila: se perdía el rastro del pago revertido. Ahora la
compra se **conserva** con `revoked_at` y deja de dar acceso. Para poder comprar de nuevo después de una
revocación, la restricción única `(user_id, track_id)` pasa a ser un índice único **parcial**
(`WHERE revoked_at IS NULL`): solo puede haber una compra *vigente* por alumno y track, y cualquier número
de revocadas.

Datos existentes: las filas actuales quedan con `revoked_at = NULL` (vigentes) y la nueva restricción las
admite (ya eran únicas). **No se modifica ni se borra ninguna fila.**

`downgrade` se **niega** si hay compras revocadas: bajar las convertiría en derechos vigentes de nuevo
(devolvería el acceso a quien fue reembolsado). Tampoco restaura la restricción total si el alumno recompró.

Revision ID: 20261102_cert_purchase_revoked
Revises: 20261102_credit_ledger_lot_idx
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261102_cert_purchase_revoked"
down_revision = "20261102_credit_ledger_lot_idx"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("certification_purchases", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))
    op.drop_constraint("uq_certification_purchases_user_track", "certification_purchases", type_="unique")
    op.create_index(
        "uq_certification_purchases_user_track_active",
        "certification_purchases",
        ["user_id", "track_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    revocadas = bind.execute(
        sa.text("SELECT count(*) FROM certification_purchases WHERE revoked_at IS NOT NULL")
    ).scalar_one()
    if revocadas:
        raise RuntimeError(
            f"hay {revocadas} compra(s) revocada(s): bajar esta migración las volvería a dejar vigentes "
            "(devolvería el acceso a quien fue reembolsado). No se hace."
        )
    op.drop_index("uq_certification_purchases_user_track_active", table_name="certification_purchases")
    op.create_unique_constraint(
        "uq_certification_purchases_user_track", "certification_purchases", ["user_id", "track_id"]
    )
    op.drop_column("certification_purchases", "revoked_at")
