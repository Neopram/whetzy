"""Upgrade/downgrade contract for immutable adaptive-engine transitions."""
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
    / "20261130_engine_transition_snapshots.py"
)


def _migration():
    spec = importlib.util.spec_from_file_location("engine_transition_snapshots_mig", PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _base(conn: sa.Connection) -> None:
    conn.execute(sa.text(
        "CREATE TABLE responses (id INTEGER PRIMARY KEY, question_id VARCHAR(64) NOT NULL)"
    ))
    conn.execute(sa.text("INSERT INTO responses VALUES (1, 'q1')"))


def test_revision_extends_session_delivery_snapshots():
    migration = _migration()
    assert migration.revision == "20261130_engine_transition_snapshots"
    assert migration.down_revision == "20261130_session_delivery_snapshots"


def test_upgrade_adds_nullable_transition_snapshot_and_preserves_history():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        columns = {col["name"]: col for col in sa.inspect(conn).get_columns("responses")}
        assert columns["engine_transition_snapshot"]["nullable"] is True
        assert conn.execute(sa.text("SELECT count(*) FROM responses")).scalar_one() == 1


def test_downgrade_refuses_to_discard_transition_evidence():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        conn.execute(
            sa.text(
                "UPDATE responses SET engine_transition_snapshot = :payload WHERE id=1"
            ),
            {"payload": '{"snapshot_version":1}'},
        )
        with pytest.raises(RuntimeError, match="refusing to discard adaptive evidence"):
            _run(conn, migration.downgrade)


def test_empty_downgrade_removes_transition_column():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        _run(conn, migration.downgrade)
        columns = {col["name"] for col in sa.inspect(conn).get_columns("responses")}
        assert "engine_transition_snapshot" not in columns
