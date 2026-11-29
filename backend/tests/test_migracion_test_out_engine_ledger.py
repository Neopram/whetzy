"""Upgrade/downgrade contract for private test-out transition evidence."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

PATH = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "20261130_test_out_engine_ledger.py"
)


def _migration():
    spec = importlib.util.spec_from_file_location("test_out_engine_ledger_mig", PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_revision_extends_engine_transition_snapshots():
    migration = _migration()
    assert migration.revision == "20261130_test_out_engine_ledger"
    assert migration.down_revision == "20261130_engine_transition_snapshots"


def test_upgrade_adds_private_nullable_ledger_without_rewriting_attempts():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text(
            "CREATE TABLE mock_exam_attempts (id INTEGER PRIMARY KEY, report JSON)"
        ))
        conn.execute(sa.text("INSERT INTO mock_exam_attempts (id) VALUES (1)"))
        _run(conn, migration.upgrade)
        column = next(
            col for col in sa.inspect(conn).get_columns("mock_exam_attempts")
            if col["name"] == "engine_transition_ledger"
        )
        assert column["nullable"] is True
        assert conn.execute(sa.text("SELECT report FROM mock_exam_attempts WHERE id=1")).scalar_one() is None


def test_downgrade_refuses_to_discard_nonempty_ledger():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE mock_exam_attempts (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("INSERT INTO mock_exam_attempts VALUES (1)"))
        _run(conn, migration.upgrade)
        conn.execute(
            sa.text("UPDATE mock_exam_attempts SET engine_transition_ledger = :payload WHERE id=1"),
            {"payload": '[{"question_id":"q1"}]'},
        )
        with pytest.raises(RuntimeError, match="refusing to discard adaptive evidence"):
            _run(conn, migration.downgrade)


def test_empty_downgrade_removes_private_ledger_column():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE mock_exam_attempts (id INTEGER PRIMARY KEY)"))
        _run(conn, migration.upgrade)
        _run(conn, migration.downgrade)
        assert "engine_transition_ledger" not in {
            col["name"] for col in sa.inspect(conn).get_columns("mock_exam_attempts")
        }
