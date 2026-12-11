"""Store certification purchase prices as exact cents.

Revision ID: 20261129_cert_price_numeric
Revises: 20261128_glossary_skill_id
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261129_cert_price_numeric"
down_revision = "20261128_glossary_skill_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    would_change = bind.execute(
        sa.text(
            "SELECT count(*) FROM certification_purchases "
            "WHERE abs(price_usd - round(price_usd::numeric, 2)::double precision) > 1e-9"
        )
    ).scalar_one()
    if would_change:
        raise RuntimeError(
            f"{would_change} certification purchase price(s) would change when rounded to cents; "
            "migration stopped without modifying historical prices. Inspect those rows first."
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
