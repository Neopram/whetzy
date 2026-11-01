"""La migración `20261031_user_suspended_at` separa suspendida de borrado pendiente (54.1).

Corre sobre `users` y `gdpr_requests` mínimas en SQLite con las cuatro situaciones que
existen en producción por lectura del código (activa, suspendida por el panel, borrado
pendiente y purgada). La prueba contra Postgres está en el PR; **no se contrastó con los
datos de producción**.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location(
        "user_suspended_at_mig", VERSIONS / "20261031_user_suspended_at.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == "20261031_user_suspended_at"
    assert mod.down_revision == "20261028_response_selection"


def test_upgrade_rellena_solo_las_suspensiones_y_downgrade_quita_la_columna() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE users (id VARCHAR(8) PRIMARY KEY, is_active BOOLEAN)"))
        conn.execute(sa.text(
            "CREATE TABLE gdpr_requests (id VARCHAR(8) PRIMARY KEY, user_id VARCHAR(8),"
            " request_type VARCHAR(20), status VARCHAR(20))"
        ))
        conn.execute(sa.text(
            "INSERT INTO users VALUES ('act', 1), ('susp', 0), ('pend', 0), ('purg', 0), ('exp', 0), ('canc', 0)"
        ))
        conn.execute(sa.text(
            "INSERT INTO gdpr_requests VALUES"
            " ('g1', 'pend', 'deletion', 'pending'),"
            " ('g2', 'purg', 'deletion', 'completed'),"
            " ('g3', 'exp', 'export', 'completed'),"
            " ('g4', 'canc', 'deletion', 'cancelled')"  # un export no es un borrado: sigue siendo suspendida
        ))

        _correr(conn, mod.upgrade)
        rows = dict(conn.execute(sa.text("SELECT id, suspended_at IS NOT NULL FROM users")).all())
        assert rows == {"act": 0, "susp": 1, "pend": 0, "purg": 0, "exp": 1, "canc": 1}

        _correr(conn, mod.downgrade)
        cols = [c["name"] for c in sa.inspect(conn).get_columns("users")]
        assert "suspended_at" not in cols
