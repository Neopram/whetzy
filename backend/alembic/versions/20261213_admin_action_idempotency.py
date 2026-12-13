"""Bind privileged account actions to one authenticated Owner session and key.

Revision ID: 20261213_admin_action_idempotency
Revises: 20261211_exam_progress
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261213_admin_action_idempotency"
down_revision = "20261211_exam_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_action_log",
        sa.Column("actor_session_id", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.add_column(
        "admin_action_log",
        sa.Column("idempotency_key", sa.Uuid(as_uuid=True), nullable=True),
    )
    op.add_column(
        "admin_action_log",
        sa.Column("request_fingerprint", sa.String(length=64), nullable=True),
    )
    op.create_foreign_key(
        "fk_admin_action_log_actor_session_id_user_sessions",
        "admin_action_log",
        "user_sessions",
        ["actor_session_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "ix_admin_action_log_actor_session_id",
        "admin_action_log",
        ["actor_session_id"],
    )
    # Multiple historical/non-mutating rows may have no key. A non-NULL key
    # is globally unique so concurrent duplicate requests serialize at INSERT.
    op.create_index(
        "uq_admin_action_log_idempotency_key",
        "admin_action_log",
        ["idempotency_key"],
        unique=True,
        postgresql_where=sa.text("idempotency_key IS NOT NULL"),
        sqlite_where=sa.text("idempotency_key IS NOT NULL"),
    )


def downgrade() -> None:
    bind = op.get_bind()
    existing = bind.execute(
        sa.text(
            "SELECT 1 FROM admin_action_log "
            "WHERE idempotency_key IS NOT NULL OR request_fingerprint IS NOT NULL "
            "LIMIT 1"
        )
    ).first()
    if existing is not None:
        raise RuntimeError(
            "Refusing to remove admin action idempotency evidence while keyed actions exist"
        )

    op.drop_index("uq_admin_action_log_idempotency_key", table_name="admin_action_log")
    op.drop_index("ix_admin_action_log_actor_session_id", table_name="admin_action_log")
    op.drop_constraint(
        "fk_admin_action_log_actor_session_id_user_sessions",
        "admin_action_log",
        type_="foreignkey",
    )
    op.drop_column("admin_action_log", "request_fingerprint")
    op.drop_column("admin_action_log", "idempotency_key")
    op.drop_column("admin_action_log", "actor_session_id")
