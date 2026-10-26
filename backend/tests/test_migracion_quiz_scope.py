"""La migración `20261026_quiz_scope` añade el alcance a `study_sessions` y se deshace.

Corre `upgrade`/`downgrade` sobre una `study_sessions` mínima (SQLite en memoria);
la prueba contra Postgres está en el PR (`alembic upgrade/downgrade -1/upgrade`).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location("quiz_scope_mig", VERSIONS / "20261026_quiz_scope.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == "20261026_quiz_scope"
    assert mod.down_revision == "20261022_perfil_publico"


def test_upgrade_deja_las_sesiones_existentes_sin_alcance_y_downgrade_conserva_filas() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE study_sessions (id INTEGER PRIMARY KEY, track_id VARCHAR(64))"))
        conn.execute(sa.text("INSERT INTO study_sessions (id, track_id) VALUES (1, 't'), (2, NULL)"))

        _correr(conn, mod.upgrade)
        rows = conn.execute(sa.text("SELECT module_id, domain_id FROM study_sessions ORDER BY id")).all()
        assert [tuple(r) for r in rows] == [(None, None), (None, None)]

        _correr(conn, mod.downgrade)
        cols = [c["name"] for c in sa.inspect(conn).get_columns("study_sessions")]
        assert "module_id" not in cols and "domain_id" not in cols
        assert conn.execute(sa.text("SELECT count(*) FROM study_sessions")).scalar_one() == 2
