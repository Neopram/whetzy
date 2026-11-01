"""La migración `20261101_llm_calls` crea el registro de llamadas a un LLM y se deshace (54.1).

Corre `upgrade`/`downgrade` sobre SQLite en memoria; la prueba contra Postgres está en el PR.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext

from app.models.llm_call import LLMCall

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _migracion():
    spec = importlib.util.spec_from_file_location("llm_calls_mig", VERSIONS / "20261101_llm_calls.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _correr(conn: sa.Connection, fn) -> None:
    with Operations.context(MigrationContext.configure(conn)):
        fn()


def test_la_cadena_de_revisiones() -> None:
    mod = _migracion()
    assert mod.revision == "20261101_llm_calls"
    assert mod.down_revision == "20261028_response_selection"


def test_upgrade_crea_la_tabla_con_las_columnas_del_modelo_y_sin_persona_ni_texto() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE _anchor (id INTEGER)"))  # una migración real corre sobre una base ya hecha
        # SQLite no tiene now(): la migración es de Postgres; se sustituye solo el default para la prueba
        _correr(conn, lambda: _upgrade_sqlite(mod))
        insp = sa.inspect(conn)
        cols = {c["name"]: c for c in insp.get_columns("llm_calls")}
        assert set(cols) == set(LLMCall.__table__.columns.keys())
        assert not {"user_id", "prompt", "response", "text", "content"} & set(cols)
        assert {c for c, v in cols.items() if v["nullable"]} == {
            "model", "error_kind", "http_status", "prompt_tokens", "completion_tokens", "total_tokens",
            "latency_ms", "cost_usd", "price_ref",
        }
        assert {i["name"] for i in insp.get_indexes("llm_calls")} == {
            "ix_llm_calls_created_at", "ix_llm_calls_provider_model_created",
        }
        # Lo mismo que el modelo: tipo, longitud y precisión de cada columna, y las columnas de cada índice.
        modelo = LLMCall.__table__
        for nombre, col in cols.items():
            esperado, real = modelo.columns[nombre].type, col["type"]
            if isinstance(esperado, sa.String):
                assert isinstance(real, sa.String) and real.length == esperado.length, nombre
            elif isinstance(esperado, sa.Numeric):
                assert isinstance(real, sa.Numeric) and (real.precision, real.scale) == (esperado.precision, esperado.scale), nombre
            elif isinstance(esperado, sa.Integer):
                assert isinstance(real, sa.Integer), nombre
            elif isinstance(esperado, sa.DateTime):
                assert isinstance(real, sa.DateTime), nombre
        por_nombre = {i["name"]: i["column_names"] for i in insp.get_indexes("llm_calls")}
        assert por_nombre["ix_llm_calls_created_at"] == ["created_at"]
        assert por_nombre["ix_llm_calls_provider_model_created"] == ["provider", "model", "created_at"]
        assert [i.name for i in modelo.indexes if i.name] and {i.name for i in modelo.indexes} == set(por_nombre)


def _upgrade_sqlite(mod) -> None:
    """`upgrade()` tal cual, salvo `now()` -> `CURRENT_TIMESTAMP`, que es lo único que SQLite no entiende."""
    import sqlalchemy as sa

    real_text = sa.text
    sa.text = lambda s, *a, **k: real_text("CURRENT_TIMESTAMP" if s == "now()" else s, *a, **k)  # type: ignore[assignment]
    try:
        mod.upgrade()
    finally:
        sa.text = real_text  # type: ignore[assignment]


def test_downgrade_borra_la_tabla_y_sus_indices_y_no_toca_las_demas() -> None:
    mod = _migracion()
    with sa.create_engine("sqlite://").begin() as conn:
        conn.execute(sa.text("CREATE TABLE otra (id INTEGER PRIMARY KEY)"))
        conn.execute(sa.text("INSERT INTO otra VALUES (1)"))
        _correr(conn, lambda: _upgrade_sqlite(mod))
        _correr(conn, mod.downgrade)
        insp = sa.inspect(conn)
        assert "llm_calls" not in insp.get_table_names()
        assert conn.execute(sa.text("SELECT id FROM otra")).scalar_one() == 1
