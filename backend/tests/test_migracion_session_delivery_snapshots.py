"""Upgrade/downgrade contract for quiz/placement delivery and replay snapshots."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
PATH = VERSIONS / "20261130_session_delivery_snapshots.py"


def _migration():
    spec = importlib.util.spec_from_file_location("session_delivery_snapshots_mig", PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()



def _engine_with_foreign_keys():
    engine = sa.create_engine("sqlite://")

    @sa.event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def _base(conn: sa.Connection) -> None:
    conn.execute(sa.text("CREATE TABLE questions (id VARCHAR(64) PRIMARY KEY)"))
    conn.execute(sa.text("CREATE TABLE study_sessions (id INTEGER PRIMARY KEY)"))
    conn.execute(sa.text(
        "CREATE TABLE responses ("
        "id INTEGER PRIMARY KEY, session_id INTEGER NOT NULL, question_id VARCHAR(64) NOT NULL, "
        "CONSTRAINT responses_question_id_fkey FOREIGN KEY(question_id) "
        "REFERENCES questions(id) ON DELETE CASCADE)"
    ))
    conn.execute(sa.text("INSERT INTO questions VALUES ('q1')"))
    conn.execute(sa.text("INSERT INTO study_sessions VALUES (1)"))
    conn.execute(sa.text("INSERT INTO responses (id, session_id, question_id) VALUES (1, 1, 'q1')"))


def test_revision_extends_exam_snapshot_migration():
    migration = _migration()
    assert migration.revision == "20261130_session_delivery_snap"
    assert migration.down_revision == "20261130_exam_question_snapshots"


def test_upgrade_preserves_rows_and_restricts_physical_question_deletion():
    migration = _migration()
    with _engine_with_foreign_keys().begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        assert {"current_question_snapshot"} <= {
            col["name"] for col in sa.inspect(conn).get_columns("study_sessions")
        }
        assert {"question_snapshot", "result_snapshot"} <= {
            col["name"] for col in sa.inspect(conn).get_columns("responses")
        }
        fk = next(
            fk for fk in sa.inspect(conn).get_foreign_keys("responses")
            if fk["constrained_columns"] == ["question_id"]
        )
        assert fk["options"].get("ondelete") == "RESTRICT"
        assert conn.execute(sa.text("SELECT count(*) FROM responses")).scalar_one() == 1
        with pytest.raises(sa.exc.IntegrityError):
            conn.execute(sa.text("DELETE FROM questions WHERE id='q1'"))


def test_downgrade_refuses_to_discard_session_or_response_snapshots():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        conn.execute(
            sa.text("UPDATE responses SET question_snapshot = :payload WHERE id=1"),
            {"payload": '{"snapshot_version":1}'},
        )
        with pytest.raises(RuntimeError):
            _run(conn, migration.downgrade)
        assert conn.execute(sa.text("SELECT count(*) FROM responses")).scalar_one() == 1


def test_empty_snapshot_downgrade_restores_legacy_fk_and_columns():
    migration = _migration()
    with sa.create_engine("sqlite://").begin() as conn:
        _base(conn)
        _run(conn, migration.upgrade)
        _run(conn, migration.downgrade)
        response_columns = {col["name"] for col in sa.inspect(conn).get_columns("responses")}
        session_columns = {col["name"] for col in sa.inspect(conn).get_columns("study_sessions")}
        assert not {"question_snapshot", "result_snapshot"} & response_columns
        assert "current_question_snapshot" not in session_columns
        fk = next(
            fk for fk in sa.inspect(conn).get_foreign_keys("responses")
            if fk["constrained_columns"] == ["question_id"]
        )
        assert fk["options"].get("ondelete") == "CASCADE"
