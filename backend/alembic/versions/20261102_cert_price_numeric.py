"""certification_purchases.price_usd: de Float a Numeric(10, 2) (auditoría 2026-11, H4).

El dinero no va en coma flotante. La conversión redondea a 2 decimales y **se niega a continuar** si algún
importe existente cambiaría al redondearse (no se altera ningún importe histórico: ante la duda, falla).
`downgrade` vuelve a `double precision` sin pérdida (los valores a 2 decimales son representables a la
precisión de un Float).

Revision ID: 20261102_cert_price_numeric
Revises: 20261101_llm_calls
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261102_cert_price_numeric"
down_revision = "20261101_llm_calls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    cambiarian = bind.execute(
        sa.text(
            "SELECT count(*) FROM certification_purchases "
            "WHERE abs(price_usd - round(price_usd::numeric, 2)::double precision) > 1e-9"
        )
    ).scalar_one()
    if cambiarian:
        raise RuntimeError(
            f"{cambiarian} importe(s) de certification_purchases cambiarían al redondear a 2 decimales; "
            "no se altera ningún importe histórico. Revisa esas filas antes de migrar."
        )
    op.alter_column(
        "certification_purchases",
        "price_usd",
        existing_type=sa.Float(),
        type_=sa.Numeric(10, 2),
        existing_nullable=False,
        postgresql_using="round(price_usd::numeric, 2)",
    )


def downgrade() -> None:
    op.alter_column(
        "certification_purchases",
        "price_usd",
        existing_type=sa.Numeric(10, 2),
        type_=sa.Float(),
        existing_nullable=False,
        postgresql_using="price_usd::double precision",
    )
