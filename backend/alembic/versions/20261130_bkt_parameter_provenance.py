"""Version and preserve provenance for per-skill BKT parameter sets.

Revision ID: 20261130_bkt_parameter_provenance
Revises: 20261130_test_out_engine_ledger
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_bkt_parameter_provenance"
down_revision = "20261130_test_out_engine_ledger"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "skill_bkt_params",
        sa.Column(
            "parameter_version", sa.String(length=40), nullable=False,
            server_default="bkt-prior-legacy-unverified",
        ),
    )
    op.add_column("skill_bkt_params", sa.Column("provenance", sa.JSON(), nullable=True))
    op.add_column(
        "skill_bkt_params", sa.Column("calibration_sample_size", sa.Integer(), nullable=True)
    )
    op.add_column(
        "skill_bkt_params", sa.Column("calibration_user_count", sa.Integer(), nullable=True)
    )
    op.add_column(
        "skill_bkt_params", sa.Column("calibrated_at", sa.DateTime(timezone=True), nullable=True)
    )
    bind = op.get_bind()
    bind.execute(sa.text(
        "UPDATE skill_bkt_params SET parameter_version = "
        "CASE WHEN source = 'calibrated' THEN 'bkt-calibrated-legacy-unverified' "
        "ELSE 'bkt-prior-legacy-unverified' END, "
        "provenance = '{\"status\":\"legacy_unverified\",\"reason\":\"no historical derivation inputs were stored\"}'"
    ))


def downgrade() -> None:
    bind = op.get_bind()
    legacy_marker = (
        '{"status":"legacy_unverified",'
        '"reason":"no historical derivation inputs were stored"}'
    )
    count = bind.execute(
        sa.text(
            "SELECT count(*) FROM skill_bkt_params WHERE "
            "calibration_sample_size IS NOT NULL OR calibration_user_count IS NOT NULL "
            "OR calibrated_at IS NOT NULL "
            "OR parameter_version NOT IN "
            "('bkt-prior-legacy-unverified', 'bkt-calibrated-legacy-unverified') "
            "OR provenance IS NULL OR CAST(provenance AS TEXT) <> :legacy_marker"
        ),
        {"legacy_marker": legacy_marker},
    ).scalar_one()
    if count:
        raise RuntimeError(
            f"{count} BKT provenance record(s) contain new evidence; refusing to discard it"
        )
    op.drop_column("skill_bkt_params", "calibrated_at")
    op.drop_column("skill_bkt_params", "calibration_user_count")
    op.drop_column("skill_bkt_params", "calibration_sample_size")
    op.drop_column("skill_bkt_params", "provenance")
    op.drop_column("skill_bkt_params", "parameter_version")
