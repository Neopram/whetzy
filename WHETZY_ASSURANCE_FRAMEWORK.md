> **ALCANCE CORREGIDO POR EL DUEÑO: solo análisis y documentación. De este documento se usan las reglas de evidencia (§2–§5) como método de análisis. Las secciones de integración en el Command Center, almacenamiento de evidencias y fases (§7–§8) son material de referencia: NO están autorizadas, NO están en curso y NO se implementarán sin un encargo nuevo.** Antes decía: «propuesta de diseño — no implementada ni adoptada». Generado el 2026-11-02 sobre `origin/master` = `7b145b8f`. Solo documentación: no se modificó código funcional, infraestructura, producción, precios, permisos ni migraciones. Inventario y contraste: [`WHETZY_ASSURANCE_DIMENSIONS_121_160.md`](WHETZY_ASSURANCE_DIMENSIONS_121_160.md). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md).

# WHETZY — Marco de aseguramiento técnico y operativo (diseño)

## 1. Problema que resuelve

El cuadro de 120 dimensiones (`WHETZY_SCORECARD.md`) es una **opinión**: sus porcentajes los puse a mano y varios se inferían de lectura de código. No sirve como fuente de verdad. Este diseño convierte cada puntuación en algo **demostrable, repetible y comparable en el tiempo**, calculado desde evidencias registradas.

## 2. Reglas obligatorias (aplican a todas las dimensiones)

| Regla | Texto | Cómo se hace cumplir |
|---|---|---|
| **R-1** | **No hay porcentaje sin evidencia.** Sin evidencia válida el resultado es `unknown`, nunca 0 % ni 50 % | El validador rechaza una dimensión con un número sin evidencia asociada; el cálculo devuelve `unknown` |
| **R-2** | **No hay estado operativo sin comprobar el entorno.** Un test local no demuestra producción | Los criterios [O] solo aceptan evidencia con `environment: production` (o `staging` si se declara equivalente) |
| **R-3** | **No hay mejora acreditada sin comparación histórica.** Mejora = una evidencia nueva demuestra un criterio que antes fallaba o era `unknown` | Cada evidencia nueva referencia a la que sustituye; el cambio de estado se calcula por diferencia, nunca se escribe |
| D-1 | Ningún porcentaje manual es fuente de verdad | El esquema no tiene un campo «porcentaje»; solo criterios, evidencias y derivados |
| D-2 | Las dimensiones transversales (124, 158) no se puntúan aparte: se derivan de otras | Se declara `derived_from` en la definición |
| D-3 | Implementación, verificación, operación y confianza se separan | Cada criterio lleva su capa (I/V/O); un test unitario no puede satisfacer una capa O |
| D-4 | «Existe código» no completa una dimensión | La dimensión se completa cuando todos sus criterios obligatorios tienen evidencia válida y vigente |
| D-5 | Cada dimensión debe poder evaluarla otra IA | Procedimiento ejecutable, prerrequisitos y huella del entorno obligatorios |
| D-6 | Sin media global de preparación | El panel muestra requisitos críticos, riesgos y criterios; no una cifra única |

## 3. Modelo de datos

Tres tipos de registro, todos en ficheros versionados (ver §7). Cada cambio queda en el historial de git (autor, fecha, motivo en el mensaje del commit) además del campo `history` de cada registro.

### 3.1 Dimensión

```jsonc
{
  "id": 122,
  "name": "Gestión de incidentes",
  "block": "M",
  "origin": "proposal",              // original | proposal
  "disposition": "NEW_PROPOSED",     // NEW_PROPOSED | COVERED_EXTENDS(n) | MERGED_INTO(n) | NOT_APPLICABLE_YET | ADOPTED
  "decision_supported": "…",         // ADR-95 #5: qué decisión concreta ayuda a tomar
  "depends_on": [88],
  "blocked_by": ["ADR-95#3"],
  "derived_from": [],
  "review_trigger": null,            // obligatorio si NOT_APPLICABLE_YET
  "criteria": ["122.1", "122.2"],
  "history": [{"date": "2026-11-02", "change": "propuesta", "reason": "…", "by": "…"}]
}
```

### 3.2 Criterio de aceptación

```jsonc
{
  "id": "122.2",
  "dimension": 122,
  "layer": "V",                      // I | V | O
  "mandatory": true,
  "statement": "Los incidentes del periodo tienen hora de detección, resolución y causa",
  "procedure": "por definir (fase 1)",   // comando exacto cuando exista
  "expected": "0 incidentes sin causa",
  "required_environment": "production",
  "freshness_days": 30,
  "invalidated_by_paths": ["backend/app/…"]   // evidencia caduca si esos ficheros cambian
}
```

### 3.3 Evidencia

```jsonc
{
  "id": "EV-0001",
  "criterion": "121.1",
  "type": "primary",                 // primary | secondary
  "procedure": "curl -s -m 15 -w '%{http_code}' https://api.whetzy.com/health/ready",
  "prerequisites": ["curl", "salida HTTPS permitida"],
  "expected": "HTTP 200 y cuerpo {\"status\":\"ready\"}",
  "observed": "HTTP 200, {\"status\":\"ready\"}, 0.49 s",
  "result": "pass",                  // pass | fail | error | not_run
  "environment": "production",       // local | ci | staging | production
  "date": "2026-11-02T23:16:04Z",
  "repo_commit": "418c9d6a",         // checkout desde el que se ejecutó
  "system_version": "desplegado: unknown",
  "verifier": {"kind": "ai", "id": "claude-coordinadora", "independent_of_implementer": false},
  "verifier_env": "python 3.12 venv, linux",
  "residual_risk": "…",
  "supersedes": null,
  "history": []
}
```

## 4. Los cinco indicadores (derivados, nunca escritos a mano)

| Indicador | Cómo se calcula | Salida |
|---|---|---|
| **Implementación** | Criterios de capa I obligatorios con evidencia `pass` vigente, sobre el total de criterios I obligatorios | `n/N` o `unknown` |
| **Verificación** | Ídem para la capa V | `n/N` o `unknown` |
| **Operación** | Ídem para la capa O, aceptando solo `environment: production` | `n/N` o `unknown` |
| **Confianza** | Grado de la peor evidencia que sostiene un criterio cumplido: **A** automatizada y reproducible por otra IA, independiente del implementador; **B** guion ejecutado por un humano; **C** observación; **D** informe sin reproducir | `A`–`D` |
| **Riesgo residual** | Máximo de severidad de los riesgos abiertos enlazados a la dimensión (registro de riesgos: `WHETZY_OPEN_RISKS.md`) | `none`–`high` |

**Estado de una dimensión** (calculado): `UNKNOWN` (sin evidencia vigente) · `FAILING` (algún criterio obligatorio con evidencia `fail`) · `PARTIAL` · `MET` (todos los obligatorios con `pass` vigente) · `BLOCKED` (depende de algo `FAILING`/`UNKNOWN` que bloquea) · `NOT_APPLICABLE_YET`. `MET` no implica «operativa en producción»: eso lo dice el indicador Operación.

**Vigencia.** Una evidencia caduca cuando (a) pasa su `freshness_days`, o (b) cambia algún fichero de `invalidated_by_paths` desde `repo_commit` (comprobable con `git diff --name-only <commit>..HEAD`). Caducada = `UNKNOWN`, no `pass`.

**Mejora (R-3).** `improved(dimension, t0, t1)` es verdadero solo si existe un criterio que en `t0` era `FAILING/UNKNOWN` y en `t1` es `pass` con evidencia nueva que lo `supersedes`.

## 5. Reproducibilidad (lección de esta misión)

Cada procedimiento declara su entorno. Ejemplo real: `scripts/check_docs.py` dio un resultado distinto con `python3` del sistema (3.11, sin dependencias) y con el entorno del proyecto (3.12). Por eso cada evidencia guarda `verifier_env` y el procedimiento incluye el intérprete exacto. Una comprobación que depende de un secreto, de producción o de gasto de cuota (p. ej. Groq) se marca `requires_authorization` y no se ejecuta sin el dueño.

## 6. Owner Dependency Index (derivado de 126–130)

Solo se publica un indicador cuando existe **fuente de datos**; hoy ninguna de las seis tiene una (R-1).

| Medida | Fuente necesaria | Existe hoy |
|---|---|---|
| Operaciones con intervención manual | Registro de operaciones (a crear en fase 1) | No |
| Incidentes detectados automáticamente | Registro de incidentes (122) + alertas (#88 = N) | No |
| Incidentes resueltos automáticamente | Ídem | No |
| Aprobaciones pendientes | Registro de aprobaciones | No (parcial: `admin_action_log` para acciones admin) |
| Recuperaciones manuales | Registro de incidentes | No |
| Tiempo del dueño en tareas rutinarias | Declaración periódica del dueño (dato autodeclarado, confianza D) | No |

Hasta que existan, el índice se muestra como `unknown`. No se estima.

## 7. Integración en el Command Center #363 (viabilidad)

**Veredicto: viable sin crear un segundo Command Center**, con tres salvedades que son decisiones del dueño. Verificado en el repo (lectura):

- `frontend/src/components/command/registry.ts` define `WORKSPACES` con `status: 'live' | 'planned'` («Solo se abre lo que existe»): un espacio `assurance` puede declararse `planned` sin pantalla.
- Hay precedente de módulo de **solo lectura** con su router y sin escritura en producción: `admin_academic.py` (Slice 5, `docs/COMMAND_CENTER.md` §6 bis).
- ADR-95 #1 (sin escritura en producción), #2 y #5 (no se construye panel sin fuente verificable; criterio: qué decisión ayuda a tomar y con qué dato) **encajan** con este diseño y lo condicionan.

**Diseño recomendado (A):**
1. **Fuente de verdad en el repo**, no en la base de datos: `assurance/dimensions/*.json`, `assurance/criteria/*.json`, `assurance/evidence/*.json`. Ventajas: historial de git, revisión por PR (ADR-45), reproducible, sin migración.
2. **Un script `scripts/assurance.py`** (como `ledger.py`): `validate` (esquema y reglas R-1…D-6), `compute` (indicadores), `diff t0 t1` (mejoras), `replay <criterio>` (reejecuta procedimientos locales). No acepta porcentajes.
3. **Instantánea generada** `assurance/snapshot.json` por `compute`, confirmada en el repo.
4. **Lectura en el Command Center:** un `GET /api/v1/admin/assurance/snapshot` de solo lectura con `require_owner_2fa`, y el espacio `assurance` pasa de `planned` a `live`. **Salvedad técnica:** el `Dockerfile` solo copia `backend/app`, `backend/alembic`, `backend/scripts` y `content`; la instantánea debe vivir en una de esas rutas (p. ej. `backend/app/assurance/snapshot.json`) o el `Dockerfile` cambiar (infraestructura: decisión del dueño). La ruta nueva exige entrada en `backend/tests/authz_matrix.json` y pasa por `test_admin_audit_coverage.py` (es GET, sin mutación).

**Descartadas:**
- (B) Tablas en BD con endpoints de escritura: choca con ADR-95 #1, exige migración y permitiría puntuar sin PR.
- (C) Un panel externo: sería el segundo Command Center.

## 8. Plan por fases (ninguna iniciada; cada una requiere aprobación)

| Fase | Contenido | Toca código/infra | Necesita decisión del dueño |
|---|---|---|---|
| 0 | Este diseño y el contraste 121–160 | No | Aprobar o corregir |
| 1 | Esquemas, `scripts/assurance.py`, criterios de las 129 dimensiones, tests de las reglas (con mutaciones en rojo) | Sí (scripts y datos) | ADR nuevo que adopte el marco y la regla D-1 |
| 2 | Instantánea + endpoint de solo lectura + espacio `assurance` | Sí (backend/frontend) | Ubicación de la instantánea (¿tocar `Dockerfile`?) |
| 3 | Verificaciones periódicas: reejecución local/CI y comprobaciones de producción de solo lectura | Sí | Autorización de cada comprobación en producción |
| 4 | Orígenes de datos del Owner Dependency Index | Sí | Qué se registra y retención (privacidad) |

## 9. Estado de lo existente bajo las nuevas reglas

- `WHETZY_SCORECARD.md` (120 dimensiones con porcentajes manuales) pasa a **histórico/opinión, no fuente de verdad**. Se conserva intacto (numeración e historial). Cuando la fase 1 produzca evidencia por criterio, su columna de porcentaje se sustituye por el estado calculado.
- Tres evidencias de muestra (§10) se generaron en esta misión para validar el formato; **no** bastan para mover ningún estado.

## 10. Evidencias de muestra (ejecutadas realmente el 2026-11-02)

| ID | Criterio (propuesto) | Procedimiento | Esperado | Obtenido | Resultado | Entorno | Commit del checkout |
|---|---|---|---|---|---|---|---|
| EV-0001 | 121.1 (liveness y readiness responden) | `curl -s -m 15 -w '%{http_code}' https://api.whetzy.com/health/live` y `…/health/ready` | HTTP 200 con `{"status":"ok"}` y `{"status":"ready"}` | 200 `{"status":"ok"}` (0,44 s); 200 `{"status":"ready"}` (0,49 s) | `pass` | production (GET de solo lectura) | `418c9d6a`; versión desplegada: **unknown** |
| EV-0002 | #32 Migraciones: una sola cabeza | `cd backend && PYTHONPATH=. alembic heads` (venv 3.12) | exactamente 1 cabeza | `20261101_llm_calls (head)` | `pass` | local | `418c9d6a` |
| EV-0003 | #38 (provisional): no hay volcados de BD versionados | `git ls-files \| grep -c "backup.*\.sql"` | 0 | 2 (`backend/backup.sql`, `backend/backup_local.sql`, ambos 0 bytes) | `fail` | local | `418c9d6a` |

**Lo que EV-0001 NO demuestra:** que el sistema detecte una base de datos caída (haría falta inyectar un fallo, que no se hizo) ni que la experiencia del usuario sea rápida. Es el ejemplo de por qué un «200» no basta para el criterio [O] de degradación.

## 11. Decisiones que necesita del dueño

1. ¿Se aprueba el marco y la regla D-1 (sin porcentajes manuales)? Requiere un ADR nuevo.
2. ¿Se acepta la lista de 9 dimensiones nuevas y las 6 diferidas, o se reabre alguna?
3. Ubicación de la instantánea para producción (tocar o no el `Dockerfile`).
4. Para 145: ¿se permite guardar versiones/ids (no texto) en `llm_calls`? Afecta ADR-95 #8.
5. Fuente de precios de LLM (desbloquea 133) y fuente de detección de incidentes (desbloquea 122/128).

## 12. Historial de este documento

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-02 | Creación | Encargo de ampliación a 160 dimensiones con evidencia reproducible |


## Addendum — alcance D01–D15 — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` es un índice de capacidades para auditar, no una adopción del framework ni autorización para crear almacenamiento de evidencias, dimensiones, dashboards o fases nuevas. El alcance de solo análisis/documentación indicado por el Owner para este framework permanece vigente hasta una aprobación separada. No duplicar el ledger ni persistir evidencias de assurance sin ADR y autorización.
