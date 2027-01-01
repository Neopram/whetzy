"""Caja de herramientas de integración (scripts/integracion): reescritores, cifras, puertas y orquestador.

Cada reescritor y cada regla de «parar» lleva su test en rojo: una guarda que no se ha visto fallar no se
sabe si vigila algo. Las mutaciones comprobadas al escribir esto están en el CHANGELOG.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts" / "integracion"))

import figuras
import integrar
import puertas
import resolvers as rs

# Las marcas se arman por partes: este fichero no debe tener líneas que empiecen por ellas.
A, S, C = "<" * 7, "=" * 7, ">" * 7


def conflicto(ours: str, theirs: str, base: str | None = None) -> str:
    medio = f"{'|' * 7} base\n{base}" if base is not None else ""
    return f"previo\n{A} HEAD\n{ours}{medio}{S}\n{theirs}{C} rama\nposterior\n"


# ------------------------------------------------------------------------------------ resolver_marcas
class TestMarcas:
    def test_union_conserva_ours_y_luego_theirs(self):
        t, n = rs.resolver_marcas(conflicto("uno\n", "dos\n"), "union")
        assert (t, n) == ("previo\nuno\ndos\nposterior\n", 1)

    def test_ours_y_theirs(self):
        assert rs.resolver_marcas(conflicto("uno\n", "dos\n"), "ours")[0] == "previo\nuno\nposterior\n"
        assert rs.resolver_marcas(conflicto("uno\n", "dos\n"), "theirs")[0] == "previo\ndos\nposterior\n"

    def test_acepta_diff3(self):
        t, _ = rs.resolver_marcas(conflicto("uno\n", "dos\n", base="viejo\n"), "union")
        assert t == "previo\nuno\ndos\nposterior\n"

    def test_varios_bloques(self):
        texto = conflicto("a\n", "b\n") + conflicto("c\n", "d\n")
        assert rs.resolver_marcas(texto, "union")[1] == 2

    def test_bloque_sin_cerrar_falla_en_voz_alta(self):
        with pytest.raises(rs.FormatoInesperado):
            rs.resolver_marcas(f"{A} HEAD\nuno\n{S}\ndos\n", "union")

    def test_lado_desconocido(self):
        with pytest.raises(ValueError):
            rs.resolver_marcas("x", "ambos")

    def test_hay_marcas_solo_detecta_lineas_de_marca(self):
        assert rs.hay_marcas(conflicto("a\n", "b\n"))
        assert not rs.hay_marcas(f"texto que cita {A}, {S} y {C} en medio de una línea\n")


# ------------------------------------------------------------------------------------ JSON de claves
def dump(d: dict) -> str:
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"


class TestJsonDict:
    def test_une_claves_nuevas_de_los_dos_lados(self):
        out = rs.fusionar_json_dict(dump({"a": 1}), dump({"a": 1, "b": 2}), dump({"a": 1, "c": 3}))
        assert json.loads(out) == {"a": 1, "b": 2, "c": 3}

    def test_misma_clave_con_valores_distintos_es_divergencia(self):
        with pytest.raises(rs.Divergencia):
            rs.fusionar_json_dict(dump({"a": 1}), dump({"a": 2}), dump({"a": 3}))

    def test_si_solo_uno_la_cambio_gana_el_que_cambio(self):
        out = rs.fusionar_json_dict(dump({"a": 1}), dump({"a": 1}), dump({"a": 9}))
        assert json.loads(out) == {"a": 9}
        out = rs.fusionar_json_dict(dump({"a": 1}), dump({"a": 9}), dump({"a": 1}))
        assert json.loads(out) == {"a": 9}

    def test_borrado_de_theirs_se_respeta_si_ours_no_la_toco(self):
        out = rs.fusionar_json_dict(dump({"a": 1, "b": 2}), dump({"a": 1, "b": 2}), dump({"a": 1}))
        assert json.loads(out) == {"a": 1}

    def test_borrado_de_theirs_choca_si_ours_la_modifico(self):
        with pytest.raises(rs.Divergencia):
            rs.fusionar_json_dict(dump({"a": 1, "b": 2}), dump({"a": 1, "b": 5}), dump({"a": 1}))

    def test_borrado_de_ours_no_se_deshace(self):
        out = rs.fusionar_json_dict(dump({"a": 1, "b": 2}), dump({"a": 1}), dump({"a": 1, "b": 2}))
        assert json.loads(out) == {"a": 1}

    def test_formato_no_canonico_no_se_reformatea_en_silencio(self):
        with pytest.raises(rs.FormatoInesperado):
            rs.fusionar_json_dict(dump({"a": 1}), '{"a":1}\n', dump({"a": 1}))

    def test_salida_es_canonica(self):
        out = rs.fusionar_json_dict(None, dump({"é": 1}), dump({"ñ": 2}))
        assert out == dump({"é": 1, "ñ": 2})


# ------------------------------------------------------------------------------------ índice de fuentes
def fuentes(*items: dict) -> str:
    return "[\n" + ",\n".join(
        "  {\n" + ",\n".join(f"    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in it.items()) + "\n  }"
        for it in items
    ) + "\n]\n"


F1 = {"url": "https://a.example/1", "name": "a", "aliases": ["https://a.example"]}
F2 = {"url": "https://b.example/2", "name": "b"}
F3 = {"url": "https://c.example/3", "name": "c"}


class TestFuentes:
    def test_une_por_url(self):
        out = rs.fusionar_fuentes(fuentes(F1), fuentes(F1, F2), fuentes(F1, F3))
        assert [e["url"] for e in json.loads(out)] == [F1["url"], F2["url"], F3["url"]]

    def test_conserva_el_texto_de_cada_bloque(self):
        # F1 lleva una lista en una sola línea: un json.dumps(indent=2) la reescribiría en varias.
        out = rs.fusionar_fuentes(fuentes(F1), fuentes(F1, F2), fuentes(F1, F3))
        assert '"aliases": ["https://a.example"]' in out

    def test_misma_fuente_distinta_en_los_dos_lados_es_divergencia(self):
        with pytest.raises(rs.Divergencia):
            rs.fusionar_fuentes(fuentes(F1), fuentes({**F1, "name": "x"}), fuentes({**F1, "name": "y"}))

    def test_la_misma_fuente_nueva_en_los_dos_lados_no_se_duplica(self):
        out = rs.fusionar_fuentes(fuentes(F1), fuentes(F1, F2), fuentes(F1, F2))
        assert len(json.loads(out)) == 2

    def test_forma_inesperada(self):
        with pytest.raises(rs.FormatoInesperado):
            rs.fusionar_fuentes(None, "[]", fuentes(F1))


class TestDeduplicarFilas:
    def test_deja_la_primera_de_cada_prefijo(self):
        txt = "| Contenido | 1\n| Alembic HEAD | a\n| Contenido | 2\n| otra | x\n| Contenido | 3"
        out, quitadas = rs.deduplicar_filas(txt, ("| Contenido |", "| Alembic HEAD |"))
        assert out == "| Contenido | 1\n| Alembic HEAD | a\n| otra | x" and quitadas == 2


# ------------------------------------------------------------------------------------ cifras
SNAP = {
    "questions": 14531,
    "skills": 963,
    "lessons": 963,
    "glossary_terms": 1405,
    "courses": 224,
    "tracks": 35,
    "migrations": 81,
    "alembic_head": "20261224_provider_event_ledger",
}


@pytest.fixture()
def arbol(tmp_path: Path) -> Path:
    for f in figuras._reglas(SNAP):
        dst = tmp_path / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((REPO / f).read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path


class TestCifras:
    def test_pone_todas_las_cifras(self, arbol: Path):
        figuras.aplicar(arbol, SNAP, escribir=True)
        cat = (arbol / "docs/CATALOGO_MAESTRO.md").read_text(encoding="utf-8")
        for esperado in ("| Skills | **963** |", "| Preguntas | **14.531** |", "| Glosario | **1.405** (",
                         "| Lecciones | **963 archivos JSON**", "existen 963 archivos JSON de lección",
                         "14.141 Q (snapshot de #476; recuento local pendiente)",
                         "963 skills · 14.141 preguntas", "| Glosario | 1.405 términos |"):
            assert esperado in cat, esperado
        assert "CATALOG_COURSES = 224;" in (arbol / "frontend/src/lib/catalog.ts").read_text(encoding="utf-8")
        assert "**14,531 questions / 35 tracks /\n963 skills / 963 lessons (963 lesson files; skill mapping pending) / 1,405 glossary terms**" in (arbol / "docs/ARCHITECTURE.md").read_text(encoding="utf-8")
        led = (arbol / "docs/AUTONOMOUS_STATE.md").read_text(encoding="utf-8")
        assert "**14.531 preguntas** / 35 tracks / 963 skills / **963 lecciones** (963 archivos de lección; asociación por skill pendiente) / **1.405 términos glosario**" in led
        assert "`20261224_provider_event_ledger` (81 migraciones en esta rama;" in led

    def test_es_idempotente_y_check_no_escribe(self, arbol: Path):
        # The fixture already reflects the live snapshot. Introduce one controlled
        # stale value so --check has a deterministic change to report.
        ruta = arbol / "frontend/src/lib/catalog.ts"
        original = ruta.read_text(encoding="utf-8")
        assert original.count("CATALOG_COURSES = 224;") == 1
        ruta.write_text(
            original.replace("CATALOG_COURSES = 224;", "CATALOG_COURSES = 223;"),
            encoding="utf-8",
        )
        assert figuras.aplicar(arbol, SNAP, escribir=False)
        antes = ruta.read_text(encoding="utf-8")
        assert figuras.aplicar(arbol, SNAP, escribir=False)
        assert ruta.read_text(encoding="utf-8") == antes  # --check never writes
        assert figuras.aplicar(arbol, SNAP, escribir=True)
        assert "CATALOG_COURSES = 224;" in ruta.read_text(encoding="utf-8")
        assert figuras.aplicar(arbol, SNAP, escribir=True) == {}

    def test_no_toca_numeros_ajenos_iguales_a_una_cifra(self, arbol: Path):
        # El sed global de la integración 2 cambiaba cualquier «834». Aquí un 834 suelto debe sobrevivir.
        ruta = arbol / "docs/CATALOGO_MAESTRO.md"
        ruta.write_text(ruta.read_text(encoding="utf-8") + f"\nCaso 834 sin relación con las cifras. Ver {1202} y 195.\n", encoding="utf-8")
        figuras.aplicar(arbol, SNAP, escribir=True)
        assert "Caso 834 sin relación con las cifras. Ver 1202 y 195." in ruta.read_text(encoding="utf-8")

    def test_una_linea_que_cambia_de_forma_falla_en_voz_alta(self, arbol: Path):
        ruta = arbol / "docs/CATALOGO_MAESTRO.md"
        ruta.write_text(ruta.read_text(encoding="utf-8").replace("| Skills | **", "| Skills totales | **"), encoding="utf-8")
        with pytest.raises(rs.FormatoInesperado):
            figuras.aplicar(arbol, SNAP, escribir=True)

    def test_total_whetzy_actualiza_cifras_y_conserva_anotacion_de_la_celda(self, arbol: Path):
        ruta = arbol / "docs/CATALOGO_MAESTRO.md"
        original = ruta.read_text(encoding="utf-8")
        fila_original = next(line for line in original.splitlines() if line.startswith("| **Whetzy** |"))
        assert "(snapshot de #476)" in fila_original

        figuras.aplicar(arbol, SNAP, escribir=True)

        updated = ruta.read_text(encoding="utf-8")
        fila_actualizada = next(line for line in updated.splitlines() if line.startswith("| **Whetzy** |"))
        assert "963 skills · 14.141 preguntas (snapshot de #476)" in fila_actualizada
        assert fila_actualizada.replace("`", "").endswith("| skill | catalog_coverage.py |")
        assert "(snapshot de #476)" in updated

    def test_quita_filas_duplicadas_del_ledger(self, arbol: Path):
        ruta = arbol / "docs/AUTONOMOUS_STATE.md"
        txt = ruta.read_text(encoding="utf-8")
        fila = next(l for l in txt.split("\n") if l.startswith("| Contenido |"))
        ruta.write_text(txt.replace(fila, fila + "\n" + fila.replace("preguntas", "preguntas", 1)), encoding="utf-8")
        figuras.aplicar(arbol, SNAP, escribir=True)
        assert sum(l.startswith("| Contenido |") for l in ruta.read_text(encoding="utf-8").split("\n")) == 1

    def test_el_repo_real_esta_al_dia_con_su_snapshot(self):
        """Mismo contrato que check_docs: las cifras de los cuatro ficheros son las que mide project_snapshot."""
        snap = figuras.leer_snapshot(REPO, sys.executable)
        assert figuras.aplicar(REPO, snap, escribir=False) == {}


# ------------------------------------------------------------------------------------ puertas
class TestPuertas:
    def _p(self, nombre, codigo=0, **kw):
        return puertas.Puerta(nombre, [sys.executable, "-c", f"raise SystemExit({codigo})"], **kw)

    def test_verde_rojo_e_incompleto(self, tmp_path: Path):
        verde = puertas.correr(tmp_path, [self._p("a")])
        assert puertas.veredicto(verde) == ("VERDE", 0)
        rojo = puertas.correr(tmp_path, [self._p("a"), self._p("b", 1)])
        assert puertas.veredicto(rojo) == ("ROJO", 1)

    def test_una_puerta_saltada_no_es_verde(self, tmp_path: Path):
        res = puertas.correr(tmp_path, [self._p("a"), self._p("b", requiere=lambda _r: "falta algo")])
        assert res[1].estado == puertas.SALTADA
        texto, codigo = puertas.veredicto(res)
        assert codigo == 2 and texto.startswith("INCOMPLETO")

    def test_un_fallo_gana_a_una_saltada(self, tmp_path: Path):
        res = puertas.correr(tmp_path, [self._p("a", 1), self._p("b", requiere=lambda _r: "x")])
        assert puertas.veredicto(res)[1] == 1

    def test_timeout_cuenta_como_rojo(self, tmp_path: Path):
        lenta = puertas.Puerta("lenta", [sys.executable, "-c", "import time; time.sleep(30)"], timeout=1)
        res = puertas.correr(tmp_path, [lenta])
        assert res[0].estado == puertas.TIMEOUT and puertas.veredicto(res)[1] == 1

    def test_puerta_interna(self, tmp_path: Path):
        res = puertas.correr(tmp_path, [puertas.Puerta("i", interna=lambda _r: (False, "mal"))])
        assert res[0].estado == puertas.FALLA and res[0].detalle == "mal"

    def test_sin_marcas_detecta_una_marca_real(self, tmp_path: Path):
        _git(tmp_path, "init", "-q")
        (tmp_path / "docs").mkdir()
        (tmp_path / "docs/x.md").write_text(conflicto("a\n", "b\n"), encoding="utf-8")
        _git(tmp_path, "add", "-A")
        ok, detalle = puertas._sin_marcas(tmp_path)
        assert not ok and "docs/x.md" in detalle
        (tmp_path / "docs/x.md").write_text("limpio\n", encoding="utf-8")
        assert puertas._sin_marcas(tmp_path)[0]

    def test_el_catalogo_tiene_las_puertas_que_se_escaparon_a_mano(self):
        nombres = " ".join(p.nombre for p in puertas.catalogo("python"))
        for imprescindible in ("Pyodide", "cargador del corpus real", "tests/content", "check_docs", "sin marcas",
                               "contra Postgres"):
            assert imprescindible in nombres
        por_nombre = {p.nombre: p.argv for p in puertas.catalogo("python")}
        sufijo = ".cmd" if sys.platform == "win32" else ""
        assert por_nombre["frontend: tipos"][0] == f"npx{sufijo}"
        assert por_nombre["frontend: vitest"][0] == f"npm{sufijo}"

    def test_cargador_postgres_solo_local_y_sin_url_queda_saltada(self, monkeypatch):
        monkeypatch.delenv(puertas._PG_ENV, raising=False)
        assert "NO cuenta como verde" in (puertas._sin_pg_local(Path(".")) or "")
        for remota in ("postgresql://u:p@db.railway.internal:5432/railway",
                       "postgresql+asyncpg://u:p@api.whetzy.com/x", "mysql://u@localhost/x"):
            url, motivo = puertas._url_pg_local(remota)
            assert url is None and motivo
        url, motivo = puertas._url_pg_local("postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium")
        assert motivo is None and url == "postgresql+asyncpg://neurium:neurium_dev@localhost:5433/integrar_cargador"
        for con_query in ("postgresql://localhost/x?host=evil.com", "postgresql://localhost/x#a"):
            assert puertas._url_pg_local(con_query)[0] is None
        assert puertas._url_pg_local("postgresql://127.0.0.1/x")[0] == "postgresql+asyncpg://127.0.0.1/integrar_cargador"

    def test_cargador_postgres_saltada_en_el_veredicto(self, tmp_path: Path, monkeypatch):
        monkeypatch.delenv(puertas._PG_ENV, raising=False)
        pg = [p for p in puertas.catalogo(sys.executable) if "Postgres" in p.nombre]
        res = puertas.correr(tmp_path, pg)
        assert res[0].estado == puertas.SALTADA and puertas.veredicto(res)[1] == 2


# ------------------------------------------------------------------------------------ orquestador (repo git de juguete)
def _git(cwd: Path, *a: str) -> str:
    return subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false", *a],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout


def _w(root: Path, rel: str, txt: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(txt, encoding="utf-8")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    # The integration orchestrator invokes git commit itself; persist an
    # identity in the temporary repo rather than relying on runner-global config.
    subprocess.run(["git", "config", "--local", "user.name", "test"], cwd=r, check=True)
    subprocess.run(["git", "config", "--local", "user.email", "test@example.com"], cwd=r, check=True)
    _w(r, "docs/CHANGELOG.md", "# Changelog\n\n---\n## base\n")
    _w(r, "backend/tests/content/exec_reference_solutions.json", dump({"a": {"k": 1}}))
    _w(r, "content/sources/index.json", fuentes(F1))
    _w(r, "src/codigo.py", "x = 1\n")
    _w(r, "content/questions/t/m0.json", "[]\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    return r


def _rama(r: Path, nombre: str, **ficheros: str) -> None:
    _git(r, "checkout", "-q", "-b", nombre, "main")
    for rel, txt in ficheros.items():
        _w(r, rel.replace("__", "/"), txt)
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", nombre)
    _git(r, "checkout", "-q", "main")


def _run(r: Path, nombre: str, *ramas: str) -> int:
    return integrar.main(["--repo", str(r), "run", "--nombre", nombre, "--base", "main", "--sin-cifras", *ramas])


CHG = "docs__CHANGELOG.md"
JS = "backend__tests__content__exec_reference_solutions.json"


class TestOrquestador:
    def test_resuelve_solo_changelog_json_y_fuentes_y_trae_el_contenido(self, repo: Path):
        _rama(repo, "a", **{CHG: "# Changelog\n\n---\n## de A\n## base\n",
                            JS: dump({"a": {"k": 1}, "b": {"k": 2}}), "content__sources__index.json": fuentes(F1, F2),
                            "content__questions__t__m1.json": "[1]\n"})
        _rama(repo, "b", **{CHG: "# Changelog\n\n---\n## de B\n## base\n",
                            JS: dump({"a": {"k": 1}, "c": {"k": 3}}), "content__sources__index.json": fuentes(F1, F3),
                            "content__questions__t__m2.json": "[2]\n"})
        assert _run(repo, "int", "a", "b") == 0
        chg = (repo / "docs/CHANGELOG.md").read_text(encoding="utf-8")
        assert "de A" in chg and "de B" in chg and not rs.hay_marcas(chg)
        assert set(json.loads((repo / JS.replace("__", "/")).read_text(encoding="utf-8"))) == {"a", "b", "c"}
        assert len(json.loads((repo / "content/sources/index.json").read_text(encoding="utf-8"))) == 3
        assert (repo / "content/questions/t/m1.json").exists() and (repo / "content/questions/t/m2.json").exists()
        assert _git(repo, "status", "--porcelain").strip() == ""

    def test_un_conflicto_de_codigo_para_y_deja_la_rama_en_el_ultimo_merge_bueno(self, repo: Path):
        _rama(repo, "a", **{"src__codigo.py": "x = 2\n"})
        _rama(repo, "b", **{"src__codigo.py": "x = 3\n"})
        assert _run(repo, "int", "a", "b") == 3
        assert not (repo / ".git" / "MERGE_HEAD").exists()
        assert (repo / "src/codigo.py").read_text(encoding="utf-8") == "x = 2\n"
        assert _git(repo, "status", "--porcelain").strip() == ""

    def test_dos_ramas_que_cambian_la_misma_clave_json_paran(self, repo: Path):
        _rama(repo, "a", **{JS: dump({"a": {"k": 7}})})
        _rama(repo, "b", **{JS: dump({"a": {"k": 8}})})
        assert _run(repo, "int", "a", "b") == 3

    def test_rama_fusionada_y_revertida_antes_no_pierde_contenido_en_silencio(self, repo: Path):
        # Reproduce lo de track26/track27: merge, revert del merge, y luego se re-fusiona la rama con un commit nuevo.
        _rama(repo, "a", **{"content__questions__t__m1.json": "[1]\n"})
        _git(repo, "checkout", "-q", "-b", "previa", "main")
        _git(repo, "merge", "--no-ff", "-q", "-m", "Integra a", "a")
        _git(repo, "revert", "-m", "1", "--no-edit", "HEAD")
        _git(repo, "checkout", "-q", "main")
        _git(repo, "merge", "-q", "--ff-only", "previa")
        _git(repo, "checkout", "-q", "a")
        _w(repo, "docs/otra.md", "nuevo\n")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-q", "-m", "a: arreglo posterior")
        _git(repo, "checkout", "-q", "main")
        assert not (repo / "content/questions/t/m1.json").exists()
        assert _run(repo, "int", "a") == 3

    def test_plan_avisa_de_conflictos_manuales(self, repo: Path, capsys):
        _rama(repo, "a", **{"src__codigo.py": "x = 2\n"})
        _rama(repo, "b", **{"src__codigo.py": "x = 3\n"})
        assert integrar.main(["--repo", str(repo), "plan", "--base", "a", "b"]) == 1
        assert "src/codigo.py" in capsys.readouterr().out

    def test_clase_de_ficheros(self):
        assert integrar.clase("docs/CHANGELOG.md") == "union"
        assert integrar.clase("frontend/src/lib/catalog.ts") == "cifras"
        assert integrar.clase("content/sources/index.json") == "fuentes"
        assert integrar.clase("backend/tests/content/sql_exec_reference_fills.json") == "json"
        assert integrar.clase("backend/app/core/security.py") == "manual"


def test_puerta_interna_con_timeout_es_rojo_y_no_tumba_el_ejecutor(tmp_path: Path):
    def cuelga(_r: Path) -> tuple[bool, str]:
        raise subprocess.TimeoutExpired("x", 1)
    res = puertas.correr(tmp_path, [puertas.Puerta("c", interna=cuelga)])
    assert res[0].estado == puertas.TIMEOUT and puertas.veredicto(res)[1] == 1
