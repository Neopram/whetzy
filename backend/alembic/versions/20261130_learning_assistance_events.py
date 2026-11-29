"""Record server-confirmed learning assistance events for BKT eligibility.

Revision ID: 20261130_learning_assistance_events
Revises: 20261130_bkt_parameter_provenance
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_learning_assistance_events"
down_revision = "20261130_bkt_parameter_provenance"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("study_sessions", sa.Column("assistance_audit_version", sa.Integer(), nullable=True))
    op.create_table(
        "learning_assistance_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=True),
        sa.Column("question_id", sa.String(length=64), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["study_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("kind IN ('tutor', 'hint', 'solution')", name="ck_learning_assistance_kind"),
    )
    op.create_index(
        "ix_learning_assistance_session_question",
        "learning_assistance_events",
        ["session_id", "question_id", "created_at"],
    )
    op.create_index(
        "ix_learning_assistance_user_question",
        "learning_assistance_events",
        ["user_id", "question_id", "created_at"],
    )


def downgrade() -> None:
    bind = op.get_bind()
    count = bind.execute(sa.text("SELECT count(*) FROM learning_assistance_events")).scalar_one()
    covered_sessions = bind.execute(sa.text("SELECT count(*) FROM study_sessions WHERE assistance_audit_version IS NOT NULL")).scalar_one()
    if count or covered_sessions:
        raise RuntimeError(
            f"{count} learning assistance event(s) and {covered_sessions} covered session(s) exist; refusing to discard calibration evidence"
        )
    op.drop_index("ix_learning_assistance_user_question", table_name="learning_assistance_events")
    op.drop_index("ix_learning_assistance_session_question", table_name="learning_assistance_events")
    op.drop_table("learning_assistance_events")
    op.drop_column("study_sessions", "assistance_audit_version")
