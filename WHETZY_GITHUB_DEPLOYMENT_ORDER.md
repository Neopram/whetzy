> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Orden de integración en GitHub

**Este documento no fusiona ni despliega nada.** Es un plan para el dueño (ADR-45: solo él fusiona `master`). Estado base: `origin/master` = `7b145b8f`. Todas las ramas de abajo están **1 commit por detrás** de `master` (el commit de imagen subido por el dueño); ninguna conflictúa por contenido salvo lo indicado.

## 1. Clasificación del trabajo (cuatro categorías pedidas)

| Categoría | Qué es | Dónde |
|---|---|---|
| **Integrado en `master`** | 250 de las 297 ramas remotas no tienen commits fuera de `master` por ancestría; los PR #392…#406 los fusionó el dueño | Inventario §2 |
| **Solo en rama** (trabajo vigente, sin integrar) | Las 8 ramas de esta sesión (tabla §2); `claude/haiku-piloto-2026-11-01` (resultado 6/10, decisión pendiente) | Inventario §3.1 |
| **Documentado, no implementado** | Partes de ADR-98; Ajustes fases 2–3; Hoy: barras por módulo y estadísticas 3D; Plan C de contenido (20.170 líneas, adjunto fuera del repo); pre-deploy de Railway | [`WHETZY_DECISIONS_AND_PENDING_WORK.md`](WHETZY_DECISIONS_AND_PENDING_WORK.md) |
| **Necesita reconstrucción / obsoleto** | `s1-marketplace-public-catalog` (889 commits por detrás; PR #183 cerrado, ADR-97); `serie-44-*`/`45-*` (sustituidas por el Command Center); ramas `railway/*` | Inventario Apéndice A |

## 2. Las 8 ramas de esta sesión (prefijo `claude/youthful-allen-i8k7zb-`)

| Orden | Rama | Cabeza | Ficheros | Migraciones | PR | Depende de | Riesgo si se altera el orden |
|---|---|---|---|---|---|---|---|
| 1 | `fix-fecha-precios` | `6ffd721c` | 1 (`backend/tests/unit/test_llm_prices.py`) | 0 | sin PR | — | Sin él, **toda suite entera falla en 1 test** (bomba de fecha), lo que enmascara regresiones reales |
| 2 | `a11y-copy` | `f265f5e7` | 6 | 0 | [#407](https://github.com/Neopram/whetzy/pull/407) | — | Ninguno funcional. Conflictúa en `CHANGELOG.md` y `i18n/*/common.json` con #410 |
| 3 | `db-integridad` | `3e11caaf` | 11 | 2 | [#408](https://github.com/Neopram/whetzy/pull/408) | — | Es la base de #409; si se fusiona después, la cadena de Alembic queda con dos cabezas |
| 4 | `reembolso-revocado` | `a3ef7a59` | 15 (incluye #408) | 3 (1 propia) | [#409](https://github.com/Neopram/whetzy/pull/409) | **#408** (su `down_revision` es `20261102_credit_ledger_lot_idx`) | Fusionarla antes que #408 arrastra las dos migraciones de #408 sin su PR; cambiar su base a `master` tras #408 |
| 5 | `cifras-free` | `c75fca7c` | 15 | 0 | [#410](https://github.com/Neopram/whetzy/pull/410) | Idealmente después de #407 (mismos `common.json`) | Cambio de contrato (`total_questions` nullable): durante los ~1–2 min entre despliegue de backend y frontend un cliente antiguo puede ver `null` solo en Free. Regenerar capturas visuales |
| 6 | `hoy-estado` | `130a298f` | 16 | 0 | sin PR | Tras #410 (ambas tocan `services/api.ts` y `common.json`) | Conflicto textual; baselines `hoy-misiones` por regenerar |
| 7 | `salida-tiendas` | `c9b4a74c` | 7 | 0 | sin PR | — (independiente) | Ninguno para la web; imprescindible antes de enviar a tiendas (`scripts/release_check.py`, versión Android/iOS 1.0.0) |
| 8 | `admin-hmac` | `9733e3fc` | 27 | 0 | sin PR | **Acción previa del dueño**: identificar quién llama hoy con `X-Admin-Key` y migrarlo a `scripts/admin_request.py` | **Romperá en producción a cualquier script que siga usando la clave en claro** (401 en 10 rutas). Por eso va el último y con aviso |

Ficheros comunes a casi todas: `docs/CHANGELOG.md` (conflicto textual seguro: conservar ambas entradas), y para las dos con migraciones `CLAUDE.md`, `docs/AUTONOMOUS_STATE.md`, `docs/RUNBOOK.md` (cabeza y recuento de migraciones: 78 tras #408, 79 tras #409). `admin-hmac` añade ADR nº 99 de esa rama en `docs/DECISIONS.md`.

```mermaid
flowchart TD
    M0["master 7b145b8f"] --> F["1 fix-fecha-precios"]
    F --> A["2 a11y-copy #407"]
    F --> DB["3 db-integridad #408<br/>2 migraciones"]
    DB --> RB["4 reembolso-revocado #409<br/>1 migración, base cambia a master"]
    A --> CF["5 cifras-free #410<br/>contrato API + capturas"]
    CF --> HE["6 hoy-estado<br/>sin PR, capturas"]
    M0 --> ST["7 salida-tiendas<br/>independiente"]
    RB --> HM
    HE --> HM["8 admin-hmac<br/>requiere migrar llamadores"]
```

## 3. Antes de cada integración (puertas)

1. **Antes de la primera con migración (#408):** copia de la base de producción verificada (el estado de los backups de Railway es **no verificado**, ver Riesgos P-4) y confirmar `ENVIRONMENT=production` (P-2).
2. En la rama: `git merge origin/master` (si hace falta; ya sin conflictos), nivel 1 verde (`.githooks/pre-push`), **nivel 2 completo** (`scripts/ci_local.sh`; compruébese con `ps -eo etime,args | grep -E "^ *[0-9:-]+ bash scripts/ci_local"` y `.ci-local/estado`), y **verificador adversario §7** de un agente distinto (`docs/PROTOCOLO_VERIFICACION.md`).
3. Si cambia el aspecto: regenerar capturas en el entorno de referencia (#407, #410, `hoy-estado`).
4. Migraciones: `alembic upgrade head` y `downgrade -1` en una base desechable; **#409 se niega a bajar con compras revocadas** (intencional).
5. El CI de GitHub **no sirve de puerta hoy** (Riesgo P-1): no esperar un verde remoto.

## 4. Tras cada integración (verificaciones)

| Integración | Comprobar |
|---|---|
| Cualquiera | `node scripts/check-deployed.mjs` desde `frontend/` en PASS; `GET /health` del backend (no el de `whetzy.com`, que sirve el SPA) |
| #408 | Cabeza `20261102_credit_ledger_lot_idx`; `\d credit_ledger` muestra `ix_credit_ledger_lot_id`; `certification_purchases.price_usd` es `numeric(10,2)`; ver logs de arranque (la migración se niega si cambiaría un importe) |
| #409 | Cabeza `20261102_cert_purchase_revoked`; un reembolso de prueba en **sandbox** deja la fila con `revoked_at` (no probar con dinero real) |
| #410 | Como usuario Free y anónimo, `GET /api/v1/content/tracks` devuelve `total_questions: null`; con plan de pago, el número |
| #407 | Campos de hueco con nombre accesible; foco visible en el buscador de términos |
| `admin-hmac` | Un script firmado con `scripts/admin_request.py` recibe 200; el mismo con `X-Admin-Key` recibe 401; logs sin la clave |
| `salida-tiendas` | `python scripts/release_check.py` en verde (no sustituye a la revisión de las tiendas) |

## 5. Intervenciones manuales (no automatizables)

- Dueño: fijar `ENVIRONMENT=production`; revisar llamadores de `X-Admin-Key`; decidir sobre #410 (tamaño del examen en la API); configurar pre-deploy; regenerar baselines o autorizarlo.
- No existe ninguna rama que deba fusionarse **sin** revisión: todas son borradores o sin PR.

## 6. Cómo recuperar o reabrir (PR #407–#410 se cerrarán sin fusionar en esta misión)

Las ramas **no se borran** y los commits se conservan. Para retomar cada una: `git fetch origin <rama>`; `git switch -c <rama> origin/<rama>`; reabrir el PR desde GitHub (*Reopen*) o crear uno nuevo `head=<rama>` `base=master` (para #409 `base=claude/youthful-allen-i8k7zb-db-integridad` hasta que #408 entre). Los cuerpos de los PR (con la evidencia detallada) quedan en las URLs de GitHub y resumidos en [`WHETZY_SESSION_AND_BRANCH_INVENTORY.md`](WHETZY_SESSION_AND_BRANCH_INVENTORY.md#5-pr-abiertos-y-su-cierre).

## 7. Si se altera el orden

| Alteración | Consecuencia |
|---|---|
| #409 antes que #408 | Dos cabezas de Alembic o migración con `down_revision` ausente → el arranque falla (`alembic upgrade head`) |
| `admin-hmac` antes de migrar los llamadores | 401 en `content/*`, `analytics/*`, `push/streak-reminder` |
| #410 sin regenerar capturas | La regresión visual (nivel 2) queda roja en Evidencia/Rutas/Marketplace |
| Todo a la vez en un solo merge | Conflictos de `CHANGELOG.md`/`common.json` y despliegue con 3 migraciones simultáneas: no recomendado |


## Addendum — estado de integración actualizado al 2026-11-29

Las PR #407–#410 se cerraron administrativamente sin merge. Sus mejoras rescatadas no se deben integrar reabriendo aquellas ramas una por una: se portaron selectivamente a la rama única de transformación #489. En particular, #408/#409 están reencadenadas sobre la cabeza de #489:

`20261128_glossary_skill_id` → `20261129_cert_price_numeric` → `20261129_credit_ledger_lot_idx` → `20261129_cert_purchase_revoked`.

La carpeta contiene 84 migraciones en esta rama. Esta es una cadena de código planificada, no una prueba de Alembic ejecutado. La verificación de una sola cabeza, upgrade de base vacía, upgrade desde esquema previo, downgrade/re-upgrade, protección de datos existentes y ensayo de refund/replay queda para el cierre global. **No se debe desplegar ni fusionar una rama #408/#409 antigua en paralelo**: crearía una cadena histórica divergente. El vehículo de integración es #489, todavía draft.


## Capability catalog release constraint — 2026-11-29

The D01–D15 catalog in `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` does not authorize deployment or relax existing gates. Any capability touching migrations, student data, model behavior, credentials, billing, security or external integrations requires its own test evidence, rollback path and approval. Do not merge or deploy because documentation is complete or GitHub reports mergeable=true. Require actual CI steps/logs, runtime validation and Owner release approval.
