"""Persist quiz/placement delivery events and protect response history.

Revision ID: 20261130_session_delivery_snapshots
Revises: 20261130_exam_question_snapshots
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261130_session_delivery_snapshots"
down_revision = "20261130_exam_question_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "study_sessions",
        sa.Column("current_question_snapshot", sa.JSON(), nullable=True),
    )
    op.add_column(
        "responses",
        sa.Column("question_snapshot", sa.JSON(), nullable=True),
    )
    op.add_column(
        "responses",
        sa.Column("result_snapshot", sa.JSON(), nullable=True),
    )
    # A Response is an evidence event. Physical content deletion must not
    # cascade-delete the event; content retirement remains the supported path.
    with op.batch_alter_table("responses") as batch:
        batch.drop_constraint("responses_question_id_fkey", type_="foreignkey")
        batch.create_foreign_key(
            "responses_question_id_fkey",
            "questions",
            ["question_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    bind = op.get_bind()
    snapshots = bind.execute(
        sa.text(
            "SELECT count(*) FROM responses "
            "WHERE question_snapshot IS NOT NULL OR result_snapshot IS NOT NULL"
        )
    ).scalar_one()
    pending = bind.execute(
        sa.text("SELECT count(*) FROM study_sessions WHERE current_question_snapshot IS NOT NULL")
    ).scalar_one()
    if snapshots or pending:
        raise RuntimeError(
            f"{snapshots} response snapshot(s) and {pending} pending session snapshot(s) exist; "
            "refusing to discard immutable delivery evidence"
        )
    with op.batch_alter_table("responses") as batch:
        batch.drop_constraint("responses_question_id_fkey", type_="foreignkey")
        batch.create_foreign_key(
            "responses_question_id_fkey",
            "questions",
            ["question_id"],
            ["id"],
            ondelete="CASCADE",
        )
    op.drop_column("responses", "result_snapshot")
    op.drop_column("responses", "question_snapshot")
    op.drop_column("study_sessions", "current_question_snapshot")
