# Integración de PR en uno solo (sin Claude)

Herramientas que automatizan lo que costó horas a mano el 2026-11-06/08: juntar varios PR en uno,
resolver los choques mecánicos, recalcular las cifras del catálogo y pasar todas las puertas.
Solo biblioteca estándar de Python y `git`; no necesita red ni claves.

## Receta completa

```bash
git fetch origin
# 1. Qué pasaría (no toca nada)
python scripts/integracion/integrar.py plan origin/claude/web-track26 origin/claude/python-track20

# 2. Integrar en una rama nueva, en un worktree aparte (NO hace push)
python scripts/integracion/integrar.py run --nombre claude/integracion-5 --worktree ../wint5 \
    --json ../integracion-5.json origin/claude/web-track26 origin/claude/python-track20

# 3. Verificar. Antes, una vez: (cd ../wint5/frontend && npm ci) y un Postgres local (CLAUDE.md, «DB local»)
cd ../wint5
export INTEGRAR_PG_URL=postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium
python scripts/integracion/integrar.py puertas --completa --json ../puertas-5.json

# 4. Si el veredicto es VERDE (código 0): push por el hook y PR en borrador
git config core.hooksPath .githooks && git push -u origin claude/integracion-5
```

Códigos de salida de `run`: **0** integrado; **3** parada (un conflicto que no se resuelve solo, una
divergencia real o contenido que falta). Tras una parada la rama queda en el último merge bueno y el
árbol limpio; el mensaje dice qué fichero decidir.

Códigos de `puertas`: **0** verde · **1** rojo · **2** incompleto. Una puerta saltada (por ejemplo, sin
`npm ci`) **no es verde**: da 2.

**El cargador contra Postgres es obligatorio.** La suite entera corre sobre SQLite, que acepta `"order": "21"`
en una columna entera; asyncpg no. El 2026-11-08 eso tumbó el despliegue de #460 con todas las demás puertas en
verde. La puerta crea una base nueva (`integrar_cargador`) en el Postgres de `INTEGRAR_PG_URL`, corre
`alembic upgrade head` y `content_loader`, (Postgres ≥ 13; **borra** una base local llamada `integrar_cargador` si existe) y **no se ejecuta** (queda saltada) si el host no es `localhost`, `127.0.0.1` o `::1`:
nunca apunta a producción. Sin la variable queda saltada, y el veredicto es INCOMPLETO.

## Qué resuelve solo y qué no

| Fichero | Tratamiento |
|---|---|
| `docs/CHANGELOG.md`, `STATUS.md`, `DECISIONS.md`, `AUTONOMOUS_STATE.md` | unión (ours + theirs) |
| `catalog.ts`, `CATALOGO_MAESTRO.md`, `ARCHITECTURE.md` | se queda ours; las cifras se recalculan al final con `project_snapshot.py` |
| `backend/tests/content/*.json` (objetos) | unión por clave a tres bandas; **para** si dos ramas cambian la misma clave |
| `content/sources/index.json` | unión por `url`, conserva el texto de cada bloque |
| cualquier otro (código, tests, SQL, i18n) | **para**; lo decide una persona |

Además, tras cada merge: ninguna marca de conflicto sin resolver, y todo fichero de `content/` que la rama
tiene y la base no, existe en el resultado (caza el caso «fusionada, revertida y vuelta a fusionar», que
deja el contenido borrado en silencio).

## Qué NO hace (a propósito)

- No hace push, no fusiona a `master`, no usa `--no-verify`.
- No ejecuta la **regresión visual** (necesita el Chromium con el que se hicieron las capturas de referencia)
  ni el **e2e** (necesita una base de datos de pruebas). El informe lo declara como no ejecutable.
- No escribe preguntas ni lecciones. Eso necesita un modelo y una clave de API; el método está en
  `docs/PLAN_CONTENIDO.md` §3 y sigue pasando por sesiones de Claude (`Workflow`).
- No decide qué PR entra: el orden y la lista los pones tú.

## Ficheros

| Fichero | Para qué |
|---|---|
| `integrar.py` | orquestador: `plan`, `run`, `figuras`, `puertas` |
| `resolvers.py` | reescritores puros (marcas, JSON, fuentes, filas del ledger) |
| `figuras.py` | cifras ancladas línea por línea; cada patrón debe casar exactamente una vez |
| `puertas.py` | catálogo de puertas y veredicto |

Tests: `backend/tests/unit/test_integracion.py` (40, incluido un repo git de juguete con cada tipo de
conflicto) y `backend/tests/content/test_ids_unicos_glosario.py`.
