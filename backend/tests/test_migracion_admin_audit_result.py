"""La migración `20261102_admin_audit_result` añade `result` y `request_id` al registro (54.2).

Sobre una `admin_action_log` mínima en SQLite: las filas anteriores quedan `ok` y sin
`request_id` (no se inventa lo que no se guardó) y la bajada quita las dos columnas.
La prueba contra Postgres está en el PR.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location("admin_audit_result_mig", VERSIONS / "20261102_admin_audit_result.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == "20261102_admin_audit_result"
    assert mod.down_revision == "20261101_whetzy2036_base"


def test_upgrade_deja_ok_las_filas_viejas_y_downgrade_quita_las_columnas() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE admin_action_log (id INTEGER PRIMARY KEY, action VARCHAR(32))"))
        conn.execute(sa.text("INSERT INTO admin_action_log (action) VALUES ('view'), ('suspend')"))
        _correr(conn, mod.upgrade)
        rows = conn.execute(sa.text("SELECT result, request_id FROM admin_action_log")).all()
        assert rows == [("ok", None), ("ok", None)]
        _correr(conn, mod.downgrade)
        cols = {c["name"] for c in sa.inspect(conn).get_columns("admin_action_log")}
        assert cols == {"id", "action"}
