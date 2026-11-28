"""Add optional skill-level mapping for glossary terms.

Revision ID: 20261128_glossary_skill_id
Revises: 20261128_shared_controls
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "20261128_glossary_skill_id"
down_revision = "20261128_shared_controls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "glossary_terms",
        sa.Column("skill_id", sa.String(length=64), nullable=True),
    )
    op.create_foreign_key(
        "fk_glossary_terms_skill_id_skills",
        "glossary_terms",
        "skills",
        ["skill_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_glossary_terms_skill_id",
        "glossary_terms",
        ["skill_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_glossary_terms_skill_id", table_name="glossary_terms")
    op.drop_constraint(
        "fk_glossary_terms_skill_id_skills",
        "glossary_terms",
        type_="foreignkey",
    )
    op.drop_column("glossary_terms", "skill_id")
