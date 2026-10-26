"""La migración `20261026_report_resolved` da estado a `user_reports` y se deshace.

Los reportes que ya existen quedan abiertos (`resolved_at` nulo): nadie los había
revisado, porque hasta ahora no había bandeja. Corre sobre una `user_reports`
mínima en SQLite; la prueba contra Postgres está en el PR.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location("report_resolved_mig", VERSIONS / "20261026_report_resolved.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == "20261026_report_resolved"
    assert mod.down_revision == "20261026_quiz_scope"


def test_upgrade_deja_los_reportes_abiertos_y_downgrade_conserva_filas() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE users (id CHAR(32) PRIMARY KEY)"))
        conn.execute(sa.text("CREATE TABLE user_reports (id INTEGER PRIMARY KEY, reason VARCHAR(32))"))
        conn.execute(sa.text("INSERT INTO user_reports (id, reason) VALUES (1, 'spam'), (2, 'other')"))

        _correr(conn, mod.upgrade)
        rows = conn.execute(sa.text("SELECT resolved_at, resolved_by_id FROM user_reports ORDER BY id")).all()
        assert [tuple(r) for r in rows] == [(None, None), (None, None)]

        _correr(conn, mod.downgrade)
        cols = [c["name"] for c in sa.inspect(conn).get_columns("user_reports")]
        assert "resolved_at" not in cols and "resolved_by_id" not in cols
        assert conn.execute(sa.text("SELECT count(*) FROM user_reports")).scalar_one() == 2
