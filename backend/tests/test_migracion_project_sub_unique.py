"""La migración `20261027_project_sub_unique` deja una entrega por alumno y proyecto.

Dos `POST /projects/{slug}/start` a la vez dejaban dos filas y desde ahí
`submit-step` daba 500. La migración borra los duplicados (se queda la fila más
avanzada) y pone el índice único. Corre sobre una `project_submissions` mínima
en SQLite; la prueba contra Postgres está en el PR.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location(
        "project_sub_unique_mig", VERSIONS / "20261027_project_sub_unique.py"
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
    assert mod.revision == "20261027_project_sub_unique"
    assert mod.down_revision == "20261026_report_resolved"


def test_upgrade_quita_duplicados_y_cierra_la_puerta() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text(
            "CREATE TABLE project_submissions (id VARCHAR(8) PRIMARY KEY, project_id VARCHAR(8),"
            " user_id VARCHAR(8), current_step INTEGER, completed BOOLEAN, started_at VARCHAR(20))"
        ))
        conn.execute(sa.text(
            "INSERT INTO project_submissions VALUES"
            " ('a1', 'p1', 'u1', 1, 0, '2026-10-27 10:00'),"
            " ('a2', 'p1', 'u1', 2, 0, '2026-10-27 10:00'),"  # la más avanzada de u1/p1
            " ('a3', 'p1', 'u1', 1, 0, '2026-10-27 09:00'),"
            " ('b1', 'p1', 'u2', 1, 0, '2026-10-27 10:00'),"
            " ('c1', 'p2', 'u1', 1, 0, '2026-10-27 10:00')"
        ))

        _correr(conn, mod.upgrade)
        ids = conn.execute(sa.text("SELECT id FROM project_submissions ORDER BY id")).scalars().all()
        assert ids == ["a2", "b1", "c1"]
        with pytest.raises(sa.exc.IntegrityError):
            conn.execute(sa.text(
                "INSERT INTO project_submissions VALUES ('a4', 'p1', 'u1', 1, 0, '2026-10-27 11:00')"
            ))

        _correr(conn, mod.downgrade)
        conn.execute(sa.text(
            "INSERT INTO project_submissions VALUES ('a4', 'p1', 'u1', 1, 0, '2026-10-27 11:00')"
        ))
        assert conn.execute(sa.text("SELECT count(*) FROM project_submissions")).scalar_one() == 4
