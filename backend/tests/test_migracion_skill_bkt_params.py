"""La migración `20261116_skill_bkt_params` crea la tabla de parámetros BKT
por skill y se deshace (BUILD-08, gap G1).

`BKTModel.set_params()` era código muerto: nadie lo llamaba, así que todas las
skills usaban los mismos cuatro constantes. La tabla los persiste y el motor
los lee.

Corre `upgrade`/`downgrade` sobre SQLite en memoria; la prueba contra Postgres
está en el PR.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa

from app.models.bkt import SkillBKTParams
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"
HEAD = "20261113_questions_is_active"
NEW_REVISION = "20261116_skill_bkt_params"
CURRENT_ADDED_TIP = "20261130_bkt_parameter_provenance"


def _migracion():
    spec = importlib.util.spec_from_file_location(
        "skill_bkt_params_mig", VERSIONS / "20261116_skill_bkt_params.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def _preparar(conn: sa.Connection) -> None:
    """La tabla de la que cuelga la FK: `skills`."""
    conn.execute(sa.text("CREATE TABLE skills (id VARCHAR(64) PRIMARY KEY)"))


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == NEW_REVISION
    assert mod.down_revision == HEAD


def test_la_revision_bkt_sigue_en_el_grafo_y_la_punta_anadida_resuelve() -> None:
    """No fijar aquí una cabeza única: las migraciones recientes siguen
    pendientes de una auditoría completa del grafo y de PostgreSQL."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    assert script.get_revision(NEW_REVISION) is not None
    latest = script.get_revision(CURRENT_ADDED_TIP)
    assert latest is not None
    assert latest.down_revision == "20261130_test_out_engine_ledger"


def test_upgrade_crea_la_tabla_con_las_columnas_del_modelo() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        _preparar(conn)
        _correr(conn, mod.upgrade)
        insp = sa.inspect(conn)
        assert "skill_bkt_params" in insp.get_table_names()

        cols = {c["name"]: c for c in insp.get_columns("skill_bkt_params")}
        # This historical revision creates only the original parameter
        # schema; provenance is added by 20261130_bkt_parameter_provenance.
        assert set(cols) == {
            "skill_id", "p_l0", "p_t", "p_g", "p_s",
            "p_dk_known", "p_dk_unknown", "source", "updated_at",
        }

        # La clave primaria es `skill_id`: una fila por skill, sin id propio.
        pk = insp.get_pk_constraint("skill_bkt_params")
        assert pk["constrained_columns"] == ["skill_id"]

        # La FK a `skills` borra en cascada: una fila no sobrevive a su skill.
        fks = insp.get_foreign_keys("skill_bkt_params")
        assert len(fks) == 1
        assert fks[0]["referred_table"] == "skills"
        assert fks[0]["referred_columns"] == ["id"]
        assert fks[0]["options"].get("ondelete") == "CASCADE"

        # Los tipos coinciden con los del modelo.
        modelo = SkillBKTParams.__table__
        for nombre, col in cols.items():
            esperado, real = modelo.columns[nombre].type, col["type"]
            if isinstance(esperado, sa.String):
                assert isinstance(real, sa.String) and real.length == esperado.length, nombre
            elif isinstance(esperado, sa.Float):
                assert isinstance(real, sa.Float), nombre
            elif isinstance(esperado, sa.DateTime):
                assert isinstance(real, sa.DateTime), nombre


def test_downgrade_borra_la_tabla_y_no_toca_las_demas() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        _preparar(conn)
        conn.execute(sa.text("CREATE TABLE otra (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("INSERT INTO otra VALUES (1)"))
        _correr(conn, mod.upgrade)
        _correr(conn, mod.downgrade)
        insp = sa.inspect(conn)
        assert "skill_bkt_params" not in insp.get_table_names()
        assert conn.execute(sa.text("SELECT id FROM otra")).scalar_one() == 1


def _migracion_provenance():
    spec = importlib.util.spec_from_file_location(
        "bkt_parameter_provenance_mig", VERSIONS / "20261130_bkt_parameter_provenance.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_provenance_migration_marks_legacy_rows_without_inventing_calibration() -> None:
    mod = _migracion_provenance()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text(
            "CREATE TABLE skill_bkt_params (skill_id VARCHAR(64) PRIMARY KEY, source VARCHAR(16) NOT NULL)"
        ))
        conn.execute(sa.text(
            "INSERT INTO skill_bkt_params (skill_id, source) VALUES "
            "('prior-skill', 'prior'), ('calibrated-skill', 'calibrated')"
        ))
        _correr(conn, mod.upgrade)
        rows = conn.execute(sa.text(
            "SELECT skill_id, parameter_version, provenance, calibration_sample_size, "
            "calibration_user_count, calibrated_at FROM skill_bkt_params ORDER BY skill_id"
        )).all()
        assert rows[0][1] == "bkt-calibrated-legacy-unverified"
        assert rows[1][1] == "bkt-prior-legacy-unverified"
        assert all(row[3] is None and row[4] is None and row[5] is None for row in rows)
        assert all("legacy_unverified" in row[2] for row in rows)
        _correr(conn, mod.downgrade)
        cols = {column["name"] for column in sa.inspect(conn).get_columns("skill_bkt_params")}
        assert cols == {"skill_id", "source"}


def test_provenance_downgrade_refuses_to_discard_new_evidence() -> None:
    mod = _migracion_provenance()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text(
            "CREATE TABLE skill_bkt_params (skill_id VARCHAR(64) PRIMARY KEY, source VARCHAR(16) NOT NULL)"
        ))
        conn.execute(sa.text(
            "INSERT INTO skill_bkt_params (skill_id, source) VALUES ('skill-a', 'prior')"
        ))
        _correr(conn, mod.upgrade)
        conn.execute(
            sa.text(
                "UPDATE skill_bkt_params SET parameter_version=:version, "
                "provenance=:provenance, calibration_sample_size=120, "
                "calibration_user_count=24, calibrated_at='2026-11-29T10:00:00' "
                "WHERE skill_id='skill-a'"
            ),
            {
                "version": "bkt-calibrated-v1",
                "provenance": '{"status":"verified","method":"offline-fit-v1"}',
            },
        )
        with pytest.raises(RuntimeError, match="refusing to discard it"):
            _correr(conn, mod.downgrade)
