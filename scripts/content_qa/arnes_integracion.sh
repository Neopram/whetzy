#!/usr/bin/env bash
# Arnés de integración de contenido: lo que la integración 3 (2026-11-08) encontró a mano
# y `pytest tests/content` con Python 3.13 y SQLite no veía.
#
#   - 12 lecciones con `"order": "21"` (texto). SQLite lo acepta y asyncpg no: el despliegue
#     de #460 falló hasta el hotfix #471.
#   - Un ejercicio con el formato `#` de `Fraction`, que solo existe en Python 3.13 (#464).
#   - Claves de opción múltiple casi periódicas (la correcta coincidía con la de 5 puestos antes
#     en el 82 % de los casos, azar ≈ 25 %).
#
# Uso (desde cualquier directorio del checkout):
#     bash scripts/content_qa/arnes_integracion.sh                  # todo, contra origin/master
#     bash scripts/content_qa/arnes_integracion.sh --base HEAD~3    # claves de lo cambiado desde ahí
#     bash scripts/content_qa/arnes_integracion.sh --solo datos,claves
#     bash scripts/content_qa/arnes_integracion.sh --sin pyodide
#     bash scripts/content_qa/arnes_integracion.sh --parar-pg        # al terminar, para el PostgreSQL
#
# Pasos (en este orden; cada uno informa y el arnés sigue, sale 1 si falla alguno):
#   entorno   venv Python 3.12 (uv) con backend/requirements.txt sin pywebpush/http-ece, pytest,
#             pytest-asyncio y ruff==0.16.8, FUERA del proyecto ($XDG_CACHE_HOME/whetzy)
#   bd        PostgreSQL 16 desechable (se reutiliza si ya corre), BD limpia, `alembic upgrade
#             head`, `python -m app.services.content_loader`: falla si `skipped` > 0 o si los
#             recuentos no coinciden con los ficheros
#   datos     ids únicos de pregunta, lección y glosario entre tracks; columnas enteras = enteros JSON
#   tests     `backend/tests/content` entero con Python 3.12 (el de CI)
#   pyodide   `frontend/scripts/check-exec-pyodide.mjs` (npm ci --ignore-scripts si falta node_modules)
#   guardas   catalog_coverage --check, check_question_bank, question_diversity, ledger check,
#             check_docs y test_playground_contextual
#   claves    sobre los ficheros de preguntas cambiados respecto a --base: posiciones, coincidencia
#             por retardo k=1..12 (aviso si > 0,33 con n ≥ 40) y correcta única más larga/más corta
#             en ES y EN (aviso si > 25 % + 3σ). Los avisos hacen salir con 1; con
#             WHETZY_ARNES_CLAVES=aviso solo se imprimen.
#
# Variables: WHETZY_PG_DIR (por defecto /var/tmp/whetzy-pg), WHETZY_PG_SOCK (/var/tmp),
# WHETZY_PG_PORT (5433), WHETZY_ARNES_VENV (por defecto $XDG_CACHE_HOME/whetzy/venv312-arnes).
#
# El PostgreSQL vive FUERA de /tmp/claude-0 y del repo: algo resetea los permisos de /tmp/claude-0
# a 700 y el servidor muere con «could not stat data directory ... Permission denied».
# Nada de esto toca producción: la BD es local (neurium/neurium_dev, puerto 5433, solo localhost),
# no hay secretos y no se instala nada en el proyecto ni en el Python del sistema.
set -uo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/whetzy"
VENV="${WHETZY_ARNES_VENV:-$CACHE/venv312-arnes}"
PGDIR="${WHETZY_PG_DIR:-/var/tmp/whetzy-pg}"
PGSOCK="${WHETZY_PG_SOCK:-/var/tmp}"
PGPORT="${WHETZY_PG_PORT:-5433}"
BASE="origin/master"
SOLO=""
SIN=""
PARAR_PG=0
PASOS_TODOS="entorno bd datos tests pyodide guardas claves"
CHECKS="$RAIZ/scripts/content_qa/arnes_integracion_checks.py"

while [ $# -gt 0 ]; do
  case "$1" in
    --base) BASE="$2"; shift 2 ;;
    --solo) SOLO="$2"; shift 2 ;;
    --sin) SIN="$2"; shift 2 ;;
    --parar-pg) PARAR_PG=1; shift ;;
    -h|--help) sed -n '2,41p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "opción desconocida: $1 (usa -h)" >&2; exit 2 ;;
  esac
done

export PYTHONDONTWRITEBYTECODE=1
cd "$RAIZ" || exit 2
mkdir -p "$CACHE"

PY="$VENV/bin/python"
declare -a RESUMEN=()
FALLOS=0

quiere() {  # ¿hay que correr el paso $1?
  local p="$1"
  if [ -n "$SOLO" ]; then case ",$SOLO," in *",$p,"*) ;; *) return 1 ;; esac; fi
  if [ -n "$SIN" ]; then case ",$SIN," in *",$p,"*) return 1 ;; esac; fi
  return 0
}

# Paso: nombre + función. La función devuelve 0 si pasa.
correr() {
  local nombre="$1"; shift
  quiere "$nombre" || { RESUMEN+=("saltado  $nombre"); return; }
  printf '\n\033[1m== %s ==\033[0m\n' "$nombre"
  local t0=$SECONDS
  if "$@"; then
    RESUMEN+=("OK       $nombre ($((SECONDS - t0)) s)")
  else
    RESUMEN+=("ROJO     $nombre ($((SECONDS - t0)) s)")
    FALLOS=$((FALLOS + 1))
  fi
}

# ---------------------------------------------------------------------------------------------
paso_entorno() {
  local req="$CACHE/requirements-312.txt"
  grep -v -i -E '^(pywebpush|http-ece)' backend/requirements.txt > "$req"
  local huella
  huella="$(sha256sum "$req" | cut -c1-16)-ruff0.16.8"
  if [ -x "$PY" ] && [ "$("$PY" -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)" = "3.12" ] \
     && [ "$(cat "$VENV/.arnes-huella" 2>/dev/null)" = "$huella" ]; then
    echo "venv 3.12 al día: $VENV"
    return 0
  fi
  echo "creando venv 3.12 en $VENV"
  rm -rf "$VENV"
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 "$VENV" >/dev/null || return 1
    VIRTUAL_ENV="$VENV" uv pip install -q -r "$req" pytest pytest-asyncio "ruff==0.16.8" || return 1
  elif command -v python3.12 >/dev/null 2>&1; then
    python3.12 -m venv "$VENV" || return 1
    "$PY" -m pip install -q -r "$req" pytest pytest-asyncio "ruff==0.16.8" || return 1
  else
    echo "ni uv ni python3.12: instala uno (pip install uv)" >&2
    return 1
  fi
  echo "$huella" > "$VENV/.arnes-huella"
  "$PY" --version
}

# ---------------------------------------------------------------------------------------------
buscar_pgbin() {
  local d best=""
  for d in /usr/lib/postgresql/*/bin; do [ -x "$d/initdb" ] && best="$d"; done
  if [ -z "$best" ] && command -v initdb >/dev/null 2>&1; then best="$(dirname "$(command -v initdb)")"; fi
  echo "$best"
}

como_postgres() {  # ejecuta "$@" como el usuario postgres (si somos root) o como nosotros
  if [ "$(id -u)" = "0" ] && id postgres >/dev/null 2>&1; then
    su postgres -s /bin/bash -c "$*"
  else
    bash -c "$*"
  fi
}

levantar_pg() {
  local bin; bin="$(buscar_pgbin)"
  [ -n "$bin" ] || { echo "no encuentro initdb (PostgreSQL 16)" >&2; return 1; }
  PGBIN="$bin"
  if "$PGBIN/pg_isready" -h "$PGSOCK" -p "$PGPORT" -q; then
    echo "PostgreSQL ya corre en $PGSOCK:$PGPORT (se reutiliza)"
    return 0
  fi
  mkdir -p "$PGDIR"
  if [ "$(id -u)" = "0" ] && id postgres >/dev/null 2>&1; then chown postgres:postgres "$PGDIR"; fi
  chmod 700 "$PGDIR"
  if [ ! -f "$PGDIR/PG_VERSION" ]; then
    echo "initdb en $PGDIR"
    como_postgres "$PGBIN/initdb -D '$PGDIR' -A trust >/dev/null" || return 1
  fi
  echo "arrancando PostgreSQL en $PGSOCK:$PGPORT"
  como_postgres "$PGBIN/pg_ctl -D '$PGDIR' -o '-p $PGPORT -k $PGSOCK' -l '$PGDIR/log.txt' -w start >/dev/null" || {
    tail -5 "$PGDIR/log.txt" >&2 2>/dev/null; return 1; }
}

psqlp() { "$PGBIN/psql" -h "$PGSOCK" -p "$PGPORT" -U postgres -v ON_ERROR_STOP=1 -q "$@"; }

paso_bd() {
  [ -x "$PY" ] || { echo "falta el venv: corre antes el paso entorno" >&2; return 1; }
  levantar_pg || return 1
  psqlp -d postgres <<'SQL' || return 1
DO $$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'neurium') THEN
    CREATE ROLE neurium LOGIN SUPERUSER PASSWORD 'neurium_dev';
  END IF;
END $$;
DROP DATABASE IF EXISTS neurium WITH (FORCE);
CREATE DATABASE neurium OWNER neurium;
SQL
  export DATABASE_URL="postgresql+asyncpg://neurium:neurium_dev@localhost:$PGPORT/neurium"
  local salida
  (cd backend && PATH="$VENV/bin:$PATH" alembic upgrade head >/dev/null) || { echo "alembic upgrade head falló" >&2; return 1; }
  salida="$(cd backend && PYTHONPATH=. "$PY" -m app.services.content_loader 2>&1)" || { echo "$salida" | cut -c1-300 | tail -12 >&2; return 1; }
  echo "$salida" | tail -3
  local cargado esperado
  cargado="$(echo "$salida" | sed -n 's/^Content loaded: //p' | tail -1)"
  [ -n "$cargado" ] || { echo "el cargador no imprimió «Content loaded: …»" >&2; return 1; }
  esperado="$("$PY" "$CHECKS" contar)"
  "$PY" - "$cargado" "$esperado" <<'PY'
import ast, json, sys
cargado = ast.literal_eval(sys.argv[1])
esperado = json.loads(sys.argv[2])
mal = []
if cargado.get("skipped", 0) > 0:
    mal.append(f"el cargador saltó {cargado['skipped']} elementos (skills, tracks o términos desconocidos)")
for k in ("tracks", "questions", "glossary", "lessons"):
    if cargado.get(k) != esperado[k]:
        mal.append(f"{k}: cargadas {cargado.get(k)} y los ficheros tienen {esperado[k]}")
for m in mal:
    print("BD     " + m, file=sys.stderr)
print("cargador ok: 0 saltadas y recuentos iguales a los ficheros" if not mal else "")
sys.exit(1 if mal else 0)
PY
}

paso_datos() {
  [ -x "$PY" ] || { echo "falta el venv: corre antes el paso entorno" >&2; return 1; }
  "$PY" "$CHECKS" datos
}

paso_tests() {
  [ -x "$PY" ] || { echo "falta el venv: corre antes el paso entorno" >&2; return 1; }
  (cd backend && PYTHONPATH=. "$PY" -m pytest tests/content -q -p no:cacheprovider)
}

paso_pyodide() {
  (
    cd frontend || exit 1
    if [ ! -d node_modules ]; then
      echo "npm ci --ignore-scripts (falta node_modules)"
      npm ci --ignore-scripts >/dev/null 2>&1 || { echo "npm ci falló" >&2; exit 1; }
    fi
    node scripts/check-exec-pyodide.mjs
  )
}

paso_guardas() {
  [ -x "$PY" ] || { echo "falta el venv: corre antes el paso entorno" >&2; return 1; }
  local rc=0 g
  for g in "scripts/catalog_coverage.py --check" "scripts/check_question_bank.py" \
           "scripts/question_diversity.py" "scripts/ledger.py check" "scripts/check_docs.py"; do
    echo "-- $g"
    # shellcheck disable=SC2086
    PYTHONPATH=backend "$PY" $g || { echo "ROJO: $g" >&2; rc=1; }
  done
  echo "-- test_playground_contextual"
  (cd backend && PYTHONPATH=. "$PY" -m pytest tests/integration/test_playground_contextual.py -q -p no:cacheprovider) || rc=1
  return $rc
}

paso_claves() {
  [ -x "$PY" ] || { echo "falta el venv: corre antes el paso entorno" >&2; return 1; }
  git rev-parse --verify -q "$BASE" >/dev/null || { echo "no existe la base $BASE (git fetch origin master)" >&2; return 1; }
  local lista
  lista="$( { git diff --name-only --diff-filter=ACMR "$BASE" -- content/questions
              git ls-files --others --exclude-standard content/questions; } | sort -u | grep '\.json$' || true)"
  if [ -z "$lista" ]; then
    echo "claves: ningún fichero de preguntas cambiado respecto a $BASE"
    return 0
  fi
  echo "ficheros de preguntas cambiados respecto a $BASE: $(echo "$lista" | wc -l)"
  local extra=()
  [ "${WHETZY_ARNES_CLAVES:-}" = "aviso" ] && extra=(--solo-aviso)
  # shellcheck disable=SC2086
  "$PY" "$CHECKS" claves "${extra[@]}" $lista
}

for p in $PASOS_TODOS; do correr "$p" "paso_$p"; done

if [ "$PARAR_PG" = "1" ] && [ -n "${PGBIN:-}" ]; then
  como_postgres "$PGBIN/pg_ctl -D '$PGDIR' -m fast stop >/dev/null" && echo "PostgreSQL parado"
fi

printf '\n\033[1m== resumen ==\033[0m\n'
printf '%s\n' "${RESUMEN[@]}"
if [ "$FALLOS" -gt 0 ]; then
  printf '\033[31mARNÉS EN ROJO: %d paso(s)\033[0m\n' "$FALLOS"
  exit 1
fi
printf '\033[32mARNÉS EN VERDE\033[0m\n'
