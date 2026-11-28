"""Puertas de verificación de una integración: lo que el hook no corre y la integración sí necesita.

Dos reglas aprendidas el 2026-11-06/08:
1. **Una puerta saltada no es verde.** El hook se salta Pyodide si no hay node_modules, y así entró un
   PR con 8 ejercicios imposibles; el nivel 2 se saltó el frontend por lo mismo. Aquí «saltada» es un
   estado propio y el veredicto global pasa a INCOMPLETO (código de salida 2), nunca a VERDE.
2. **Hay fallos que solo aparecen al juntar PR** (ids de glosario repetidos entre dos tracks, claves de
   respuesta idénticas). Por eso las puertas rápidas incluyen los tests del cargador del corpus real y
   no solo `tests/content`.

La regresión visual NO está aquí a propósito: necesita el Chromium con el que se hicieron las capturas
de referencia. Se declara como no ejecutable en el informe, no se finge.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from resolvers import hay_marcas

OK, FALLA, SALTADA, TIMEOUT = "ok", "falla", "saltada", "timeout"


@dataclass
class Puerta:
    nombre: str
    argv: list[str] | None = None
    cwd: str = "."
    env: dict[str, str] = field(default_factory=dict)
    timeout: int = 1800
    requiere: Callable[[Path], str | None] | None = None  # devuelve el motivo si NO se puede ejecutar
    interna: Callable[[Path], tuple[bool, str]] | None = None  # alternativa a argv: (ok, detalle)
    nivel: str = "rapida"


@dataclass
class Resultado:
    nombre: str
    estado: str
    segundos: float
    detalle: str = ""


def _sin_node_modules(root: Path) -> str | None:
    if not (root / "frontend" / "node_modules" / "pyodide").is_dir():
        return "falta frontend/node_modules (npm ci en frontend/); una puerta saltada NO cuenta como verde"
    return None


def _node_command(command: str, *args: str) -> list[str]:
    executable = f"{command}.cmd" if os.name == "nt" else command
    return [executable, *args]


def _ruff_de_ci(root: Path) -> str | None:
    fijada = re.search(r"ruff==([\d.]+)", (root / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    if not fijada:
        return "ci.yml no fija ruff==X"
    try:
        local = subprocess.run(["ruff", "--version"], capture_output=True, text=True, check=True).stdout.split()[1]
    except (OSError, subprocess.CalledProcessError):
        return "ruff no está instalado"
    return None if local == fijada.group(1) else f"ruff local {local} ≠ CI {fijada.group(1)} (pip install ruff=={fijada.group(1)})"


def _alembic_una_cabeza(root: Path) -> tuple[bool, str]:
    s = subprocess.run(
        ["alembic", "heads"], cwd=root / "backend", capture_output=True, text=True, check=False
    )
    cabezas = [l for l in s.stdout.splitlines() if "(head)" in l]
    return len(cabezas) == 1, f"{len(cabezas)} cabezas: {' | '.join(cabezas)[:200]}"


_PG_ENV = "INTEGRAR_PG_URL"
_PG_HOSTS_LOCALES = {"localhost", "127.0.0.1", "::1"}
_PG_BASE = "integrar_cargador"


def _nombre_db_desechable() -> str:
    """Nombre único y SQL-safe: jamás se reutiliza ni se borra una DB local del usuario."""
    return f"{_PG_BASE}_{os.getpid()}_{uuid.uuid4().hex[:12]}"


def _url_pg_local(url: str | None) -> tuple[str | None, str | None]:
    """(url de la base desechable, motivo para no ejecutar). Solo Postgres local: nunca producción."""
    if not url:
        return None, (f"sin {_PG_ENV} (p. ej. postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium); "
                      "una puerta saltada NO cuenta como verde")
    if "?" in url or "#" in url:
        return None, f"{_PG_ENV} no admite parámetros (?host=…) ni fragmentos"
    m = re.match(r"^postgresql(\+asyncpg)?://(?P<cred>[^@/]*@)?(?P<host>\[[^\]]+\]|[^:/]+)(?P<port>:\d+)?/(?P<db>[^?]+)", url)
    if not m:
        return None, f"{_PG_ENV} no es una URL postgresql://…/base"
    host = m["host"].strip("[]")
    if host not in _PG_HOSTS_LOCALES:
        return None, f"{_PG_ENV} apunta a {host!r}: esta puerta solo corre contra un Postgres local y desechable"
    return f"postgresql+asyncpg://{m['cred'] or ''}{m['host']}{m['port'] or ''}/{_PG_BASE}", None


def _sin_pg_local(_root: Path) -> str | None:
    return _url_pg_local(os.environ.get(_PG_ENV))[1]


def _cargador_postgres(py: str) -> Callable[[Path], tuple[bool, str]]:
    """El cargador de producción contra Postgres en una base nueva.

    La suite entera corre sobre SQLite, que guarda `"21"` en una columna INTEGER sin quejarse; asyncpg no.
    El 2026-11-08 eso tumbó el despliegue de #460 con las 18 puertas restantes en verde.
    """
    def correr(root: Path) -> tuple[bool, str]:
        url, motivo = _url_pg_local(os.environ.get(_PG_ENV))
        if motivo or url is None:
            return False, motivo or "sin URL"
        admin = os.environ[_PG_ENV].replace("postgresql+asyncpg://", "postgresql://", 1)
        db_name = _nombre_db_desechable()
        # Cada ejecución usa un nombre único: nunca borra una base de desarrollo preexistente.
        url = re.sub(r"/[^/]+$", f"/{db_name}", url)
        crear = (
            "import asyncio, asyncpg, re, sys\n"
            "async def m():\n"
            "    name = sys.argv[2]\n"
            "    if not re.fullmatch(r'integrar_cargador_[0-9]+_[a-f0-9]{12}', name):\n"
            "        raise ValueError('unsafe disposable database name')\n"
            "    c = await asyncpg.connect(sys.argv[1])\n"
            "    await c.execute(f'CREATE DATABASE \"{name}\"')\n"
            "    await c.close()\n"
            "asyncio.run(m())\n"
        )
        limpiar = (
            "import asyncio, asyncpg, re, sys\n"
            "async def m():\n"
            "    name = sys.argv[2]\n"
            "    if not re.fullmatch(r'integrar_cargador_[0-9]+_[a-f0-9]{12}', name):\n"
            "        raise ValueError('unsafe disposable database name')\n"
            "    c = await asyncpg.connect(sys.argv[1])\n"
            "    await c.execute(f'DROP DATABASE IF EXISTS \"{name}\" WITH (FORCE)')\n"
            "    await c.close()\n"
            "asyncio.run(m())\n"
        )
        env = {**os.environ, "PYTHONPATH": ".", "DATABASE_URL": url}
        pasos = [([py, "-c", crear, admin, db_name], "crear la base"),
                 ([py, "-m", "alembic", "upgrade", "head"], "alembic upgrade head"),
                 ([py, "-m", "app.services.content_loader"], "content_loader")]
        fallo = None
        resumen_final = ""
        try:
            for argv, nombre in pasos:
                try:
                    s = subprocess.run(
                        argv, cwd=root / "backend", env=env, capture_output=True, text=True,
                        timeout=1800, check=False,
                    )
                except subprocess.TimeoutExpired:
                    fallo = f"{nombre} excedió el límite de 1800 segundos"
                    break
                if s.returncode != 0:
                    lineas = [l.strip() for l in (s.stdout + s.stderr).splitlines() if l.strip()]
                    errores = [l for l in lineas if re.search(r"(Error|Exception)\b", l)]
                    fallo = f"{nombre} falló: {(errores or lineas or ['sin salida'])[-1][:300]}"
                    break
            if fallo is None:
                resumen = [l for l in s.stdout.splitlines() if l.startswith("Content loaded")]
                cargadas = re.search(r"'questions': (\d+)", resumen[-1]) if resumen else None
                if not cargadas or int(cargadas[1]) == 0:
                    fallo = "content_loader terminó sin cargar preguntas (0 o sin línea «Content loaded»)"
                else:
                    resumen_final = resumen[-1]
        finally:
            try:
                cleanup = subprocess.run(
                    [py, "-c", limpiar, admin, db_name], cwd=root / "backend",
                    capture_output=True, text=True, timeout=60, check=False,
                )
            except (subprocess.TimeoutExpired, OSError) as exc:
                return False, f"no se pudo limpiar la base desechable {db_name}: {exc}"
            if cleanup.returncode != 0:
                detalle = (cleanup.stderr or cleanup.stdout or "sin salida").strip().splitlines()[-1]
                return False, f"no se pudo limpiar la base desechable {db_name}: {detalle[:250]}"
        if fallo:
            return False, fallo
        return True, resumen_final
    return correr


_TEXTOS = ("docs", "content/blog", "content/curriculum", "content/economy", "content/exams", "content/glossary",
           "content/personas", "content/sources", "content/questions", "backend/app", "frontend/src", "scripts", ".githooks")


def _sin_marcas(root: Path) -> tuple[bool, str]:
    """Ninguna línea tracked empieza por una marca de conflicto (docs/archive y lecciones, que las citan, fuera)."""
    ficheros = subprocess.run(["git", "ls-files", "--", *_TEXTOS], cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
    mal = []
    for f in ficheros:
        if not f or f.startswith("docs/archive/") or f.endswith((".png", ".webp", ".jpg", ".ico", ".woff2")):
            continue
        try:
            if hay_marcas((root / f).read_text(encoding="utf-8", errors="replace")):
                mal.append(f)
        except OSError:
            continue
    return not mal, f"marcas de conflicto en: {mal[:6]}" if mal else "ninguna"


def catalogo(py: str) -> list[Puerta]:
    pytest = [py, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    backend = {"PYTHONPATH": "."}
    return [
        Puerta("sin marcas de conflicto", interna=_sin_marcas),
        Puerta("una sola cabeza de Alembic", interna=_alembic_una_cabeza),
        Puerta("check_docs", [py, "scripts/check_docs.py"], env={"PYTHONPATH": "backend"}, timeout=900),
        Puerta("banco de preguntas", [py, "scripts/check_question_bank.py"], env={"PYTHONPATH": "backend"}),
        Puerta("ruff (la de CI)", ["ruff", "check", "app", "tests"], cwd="backend", requiere=_ruff_de_ci),
        Puerta("tests/content", [*pytest, "tests/content"], cwd="backend", env=backend, timeout=1800),
        Puerta(
            "cargador del corpus real y tests que dependen de las cifras",
            [*pytest, "tests/integration/test_content_loader.py", "tests/integration/test_content_tracks.py",
             "tests/integration/test_playground_contextual.py", "tests/unit/test_estado.py", "tests/test_release_check.py"],
            cwd="backend", env=backend, timeout=1800,
        ),
        Puerta("cargador real contra Postgres (lo que corre producción al arrancar)", interna=_cargador_postgres(py),
               requiere=_sin_pg_local),
        Puerta("ejercicios resolubles en Pyodide", ["node", "scripts/check-exec-pyodide.mjs"], cwd="frontend", requiere=_sin_node_modules, timeout=1800),
        # --- completas (lo que corre el nivel 2 y tarda) ---
        Puerta("backend: suite entera (sin contenido)", [*pytest, "tests", "--ignore=tests/content"], cwd="backend", env=backend, timeout=3600, nivel="completa"),
        Puerta("backend: suite lenta", [*pytest, "tests", "-m", "slow"], cwd="backend", env=backend, timeout=3600, nivel="completa"),
        Puerta("backend: mypy --strict", [py, "-m", "mypy", "app", "--strict", "--ignore-missing-imports"], cwd="backend", env=backend, timeout=1800, nivel="completa"),
        Puerta("frontend: tipos", _node_command("npx", "tsc", "-b"), cwd="frontend", requiere=_sin_node_modules, nivel="completa"),
        Puerta("frontend: oxlint", _node_command("npx", "oxlint", "--deny-warnings"), cwd="frontend", requiere=_sin_node_modules, nivel="completa"),
        Puerta("frontend: vitest", _node_command("npm", "run", "-s", "test"), cwd="frontend", requiere=_sin_node_modules, timeout=1800, nivel="completa"),
        Puerta("frontend: paridad i18n", _node_command("npm", "run", "-s", "check:i18n"), cwd="frontend", requiere=_sin_node_modules, nivel="completa"),
        Puerta("frontend: build (prerender incluido)", _node_command("npm", "run", "-s", "build"), cwd="frontend", requiere=_sin_node_modules, timeout=1800, nivel="completa"),
        Puerta("frontend: check-prerender", ["node", "scripts/check-prerender.mjs"], cwd="frontend", requiere=_sin_node_modules, nivel="completa"),
        Puerta("frontend: check-dev-only", ["node", "scripts/check-dev-only.mjs"], cwd="frontend", requiere=_sin_node_modules, nivel="completa"),
    ]


def correr(root: Path, puertas: list[Puerta], en_vivo: Callable[[Resultado], None] | None = None) -> list[Resultado]:
    resultados = []
    for p in puertas:
        t0 = time.time()
        motivo = p.requiere(root) if p.requiere else None
        if motivo:
            r = Resultado(p.nombre, SALTADA, 0.0, motivo)
        elif p.interna:
            try:
                ok, detalle = p.interna(root)
                r = Resultado(p.nombre, OK if ok else FALLA, time.time() - t0, detalle)
            except subprocess.TimeoutExpired:
                r = Resultado(p.nombre, TIMEOUT, time.time() - t0, "un paso no terminó a tiempo")
        else:
            assert p.argv is not None
            try:
                s = subprocess.run(
                    p.argv, cwd=root / p.cwd, capture_output=True, text=True, timeout=p.timeout,
                    env={**os.environ, **p.env}, check=False,
                )
                cola = "\n".join((s.stdout + s.stderr).strip().splitlines()[-6:])
                r = Resultado(p.nombre, OK if s.returncode == 0 else FALLA, time.time() - t0, "" if s.returncode == 0 else cola)
            except subprocess.TimeoutExpired:
                r = Resultado(p.nombre, TIMEOUT, time.time() - t0, f"no terminó en {p.timeout}s")
            except OSError as e:
                r = Resultado(p.nombre, SALTADA, time.time() - t0, f"no se pudo lanzar: {e}")
        resultados.append(r)
        if en_vivo:
            en_vivo(r)
    return resultados


def veredicto(resultados: list[Resultado]) -> tuple[str, int]:
    """(texto, código de salida): 0 verde, 1 hay fallos, 2 incompleto (hay puertas saltadas)."""
    if any(r.estado in (FALLA, TIMEOUT) for r in resultados):
        return "ROJO", 1
    if any(r.estado == SALTADA for r in resultados):
        return "INCOMPLETO (hay puertas saltadas: no es verde)", 2
    return "VERDE", 0


def a_json(resultados: list[Resultado]) -> list[dict]:
    return [asdict(r) for r in resultados]
