"""Upgrade/downgrade contract for timed exam question snapshots."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
PATH = VERSIONS / "20261130_exam_question_snapshots.py"


def _migration():
    spec = importlib.util.spec_from_file_location("exam_question_snapshots_mig", PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_revision_extends_the_observed_certification_chain():
    migration = _migration()
    assert migration.revision == "20261130_exam_question_snapshots"
    assert migration.down_revision == "20261129_cert_purchase_revoked"


def test_upgrade_preserves_existing_attempts_and_downgrade_refuses_snapshot_loss():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE mock_exam_attempts (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("INSERT INTO mock_exam_attempts VALUES (1)"))
        _run(conn, migration.upgrade)
        assert "question_snapshots" in {
            col["name"] for col in sa.inspect(conn).get_columns("mock_exam_attempts")
        }
        assert conn.execute(sa.text("SELECT id FROM mock_exam_attempts")).scalar_one() == 1
        conn.execute(
            sa.text("UPDATE mock_exam_attempts SET question_snapshots = :payload WHERE id=1"),
            {"payload": '{"version":1}'},
        )
        with pytest.raises(RuntimeError):
            _run(conn, migration.downgrade)
        assert conn.execute(sa.text("SELECT question_snapshots FROM mock_exam_attempts")).scalar_one() is not None
