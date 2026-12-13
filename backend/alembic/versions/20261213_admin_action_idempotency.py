"""Bind privileged account actions to one authenticated Owner session and key.

Revision ID: 20261213_admin_action_idempotency
Revises: 20261211_exam_progress
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261213_admin_action_idem"
down_revision = "20261211_exam_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Batch mode keeps this migration usable on SQLite installations as well
    # as PostgreSQL; SQLite cannot add a foreign-key constraint in-place.
    with op.batch_alter_table("admin_action_log") as batch:
        batch.add_column(
            sa.Column("actor_session_id", sa.Uuid(as_uuid=True), nullable=True),
        )
        batch.add_column(
            sa.Column("idempotency_key", sa.Uuid(as_uuid=True), nullable=True),
        )
        batch.add_column(
            sa.Column("request_fingerprint", sa.String(length=64), nullable=True),
        )
        batch.create_foreign_key(
            "fk_admin_action_log_actor_session_id_user_sessions",
            "user_sessions",
            ["actor_session_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_index(
            "ix_admin_action_log_actor_session_id",
            ["actor_session_id"],
        )
        # Multiple historical/non-mutating rows may have no key. A non-NULL
        # key is globally unique so concurrent duplicate requests serialize.
        batch.create_index(
            "uq_admin_action_log_idempotency_key",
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
            "OR actor_session_id IS NOT NULL "
            "LIMIT 1"
        )
    ).first()
    if existing is not None:
        raise RuntimeError(
            "Refusing to remove admin action idempotency evidence while keyed actions exist"
        )

    with op.batch_alter_table("admin_action_log") as batch:
        batch.drop_index("uq_admin_action_log_idempotency_key")
        batch.drop_index("ix_admin_action_log_actor_session_id")
        batch.drop_constraint(
            "fk_admin_action_log_actor_session_id_user_sessions",
            type_="foreignkey",
        )
        batch.drop_column("request_fingerprint")
        batch.drop_column("idempotency_key")
        batch.drop_column("actor_session_id")
