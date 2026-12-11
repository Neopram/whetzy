> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Pruebas y calidad

## 1. Qué hay (Verificado por recuento de ficheros en `7b145b8f`)

| Tipo | Cantidad | Dónde |
|---|---|---|
| Pruebas backend (ficheros `test_*.py`) | 233 | `backend/tests/` (+ `unit/`, `integration/`, `content/`) |
| Pruebas frontend unitarias (ficheros `*.test.ts(x)`) | 283 | `frontend/src/` |
| E2E Playwright | decenas de `*.spec.ts` | `frontend/e2e/` |
| Regresión visual | 288 capturas (pantallas × 390/1280 × ES/EN × oscuro/claro), solo nivel 2 | `frontend/e2e/visual.spec.ts` |
| Guardas del repositorio | `scripts/check_docs.py`, `check_question_bank.py`, `ledger.py check`, matriz de autorización (192 rutas), paridad i18n | `scripts/`, `backend/tests/authz_matrix.json` |

**Resultados observados por mí en ramas de esta sesión** (no son resultados de `master`): backend 2958–2963 pasadas (+1 fallo de «bomba de fecha» de precios, corregido en `…-fix-fecha-precios`), vitest 2131–2135 en 284 ficheros, `tsc`, `oxlint`, `ruff`, `mypy --strict` limpios sobre lo tocado. **No** ejecuté la suite entera de `master` en esta misión.

## 2. Diagrama 14 — Puerta local y flujo de PR

```mermaid
flowchart LR
    DEV["Rama claude/...<br/>commit"] --> HOOK{"git push: .githooks/pre-push<br/>nivel 1, ~20-30 s, bloquea"}
    HOOK -->|"ruff, gitleaks si hay,<br/>guardas de esquema, migraciones,<br/>banco de preguntas, Pyodide, check_docs"| PUSH["push a origin/rama"]
    HOOK -->|falla| STOP["no sube"]
    PUSH --> L2["scripts/ci_local.sh nivel 2<br/>al fondo: suite entera, slow, content,<br/>mypy strict, frontend, visual, e2e"]
    L2 --> EST[".ci-local/estado<br/>veredicto en el push siguiente"]
    PUSH --> PR["PR en borrador con evidencia"]
    PR --> GHA["GitHub Actions CI<br/>en la práctica: falla en segundos"]
    PR --> CFP["Cloudflare Pages: preview por rama"]
    PR --> S7["Verificador adversario §7<br/>de otro agente"]
    S7 --> OWN["Dueño revisa y fusiona a master"]
    OWN --> DEP["Railway y Cloudflare despliegan master"]
    DEP --> POST["node frontend/scripts/check-deployed.mjs"]
```

## 3. Estado del CI de GitHub (Contradictorio entre documentos; observación propia)

- `CLAUDE.md` dice que desde el 2026-10-01 ningún job recibe runner (`runner_id: 0`). El ledger (`H.13`, `H.17`) dice **CERRADA el 2026-10-22 (ADR-70): runners de vuelta desde el 2026-10-21**.
- **Observación propia (2026-11-02):** `list_workflow_runs` devuelve, para los 25 runs más recientes (números 1790–1819), `conclusion: failure` con duración de **3 a 32 segundos**, tanto en `pull_request` como en `push` a `master` y en el cron. Un `backend` real con pytest no cabe en 3 s. Conclusión: **el CI de GitHub no está aportando verificación hoy**, y el documento que dice «cerrada» está **Obsoleto**. La causa exacta (facturación, runner) **no está verificada** por mí; los jobs de #410 acaban en ~3 s (`run 41529925990`, 21:36:44→21:36:47).
- Consecuencia: la **puerta local** es la única verificación efectiva y no la ve nadie más que quien la corre. Ver riesgos.

## 4. Lectura de subsistema — CI y puerta local

## 3. CI y puerta local

**GitHub Actions** (`.github/workflows/ci.yml`). Disparadores: push a `master`, `pull_request`, `workflow_dispatch` y cron nocturno `0 4 * * *` (`:3-9`).
- `backend` (`:12-94`): deps con `ruff==0.16.8` y `mypy==2.3.1` (`:36`); `pip-audit` con excepciones listadas (`:45-55`); `scripts/check_question_bank.py` (`:61-63`); `ruff check app tests` (`:65-66`); `mypy app --strict` (`:68-69`); pytest con `--cov-fail-under=80` (`:71-78`); suite `slow` con 60 min (`:85-87`); subida de cobertura (`:89-94`). Usa SQLite en memoria (`:18`).
- `frontend` (`:96-152`): `npm audit --audit-level=high` (`:116`), `tsc -b`, `oxlint --deny-warnings`, `vitest`, `npm run build`, `check-prerender`, `check-bundle`, `check-no-third-party`, `check-exec-pyodide`, `check:i18n` (`:118-152`). Node 22 (`:107`).
- `e2e` (`:154-229`): servicio `postgres:16` (`:157-170`), migra y siembra (`:199-206`), Playwright (`:216-220`), sube informe si falla (`:222-229`).
- `android` (`:231-274`): Java 21, `assembleDebug` y APK de 14 días (`:251-274`).
- `.github/dependabot.yml`: pip y npm semanales sin majors, pyodide excluido (`:13-43`).

**Puerta local de dos niveles** (`.githooks/pre-push`, `scripts/ci_local.sh`):
- Nivel 1, bloquea (`.githooks/pre-push`): ruff con la versión de CI (`:129-139`); gitleaks solo si está instalado (`:140-145`); guardas de esquema y contrato con pytest (`:149-163`); migraciones: si se tocan, debe contener `origin/master` (`:168-176`); banco de preguntas (`:178-182`); Pyodide (`:187-195`); `check_docs.py` (`:197-201`). Si el árbol no es el commit, usa un worktree (`:94-110`).
- Nivel 2, no bloquea (`scripts/ci_local.sh`): suite completa sin `tests/content` (`:289-290`), `slow` (`:299-300`), contenido (`:302-303`), migración con datos (`:308-309`), mypy strict (`:322-323`), bandit si está (`:325-330`), frontend (`:332-383`), regresión visual solo con baselines de plataforma (`:377-383`) y e2e solo con `WHETZY_E2E_DATABASE_URL` (`:388-407`; si falta, queda en SALTADOS). Veredicto en `.ci-local/estado` (`:206`, `:482`). Límite por paso 2700 s (`:251`).
- Limpieza de procesos y puertos del e2e en `scripts/nivel2_procesos.sh` (solo Linux, `:24-28`; puertos `:145-181`).


## 5. Cobertura de la calidad por área (qué protege qué)

| Área | Guarda | ¿Mutada en rojo? |
|---|---|---|
| Autorización de rutas | `test_authz_matrix.py` + `authz_matrix.json` | La matriz se regenera/compara; no verifiqué la mutación |
| Auditoría de acciones admin | `test_admin_audit_coverage.py` (toda mutación admin audita o figura en `EXENTAS`) | No verificado |
| Reembolso de certificación | `test_certification_revocada.py` (rama #409) | **Sí** (3 mutaciones en rojo, documentadas en el PR) |
| Dinero en `Numeric` | `test_dinero_numeric.py` (rama #408) | **Sí** |
| Cifras para Free | `test_content_tracks_cifras.py`, `cifrasCatalogo.free.test.ts` (rama #410) | **Sí** |
| Accesibilidad de campos | `a11y.camposYCopy.test.ts` (rama #407) | **Sí** (3 mutaciones) |
| Seguridad de auth | ~25 ficheros de test (lista en Seguridad §9) | No verificado |

## 6. Huecos de calidad

1. **Sin verificación remota** (ver §3). 2. Visual no reproducible en contenedor: toda rama que cambia pantallas deja baselines por regenerar. 3. No se ejecutaron `pip-audit`/`npm audit`. 4. Los carriles de e2e dependen de `WHETZY_E2E_DATABASE_URL`; sin ella quedan «SALTADOS». 5. Cobertura: el CI exige 80 % (`--cov-fail-under=80`, `ci.yml:71-78`), pero ese job no corre; el porcentaje real no está medido en esta misión.


## Addendum — gates para D01–D15 — 2026-11-29

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` requiere pruebas por riesgo: replay/equivalencia de modelos, contratos de evidencia, aislamiento del simulador, rúbricas, credenciales, experimentación, seguridad, privacidad/export/delete, accesibilidad manual y restore operativo. Los tests sintéticos no validan aprendizaje real; los E2E no sustituyen revisión de contenido; axe no certifica por sí solo WCAG; un workflow sin steps no es PASS.

Se añadió a `scripts/check_docs.py` una comprobación de rutas duplicadas en `INVENTARIO_DOCS.md`; el workflow `.github/workflows/ci.yml` invoca este script. La comprobación está conectada al pipeline, pero no se debe declarar ejecutada hasta que GitHub Actions devuelva logs/steps reales. Las cifras de esta ficha son el snapshot del 2026-11-02; consultar GitHub para el estado actual de PR, HEAD y runs.


## Snapshot de CI de PR #489 — 2026-11-29

En el HEAD observado `23311341f9f2a094ff160e33d46ccd459332c438`, el run `46230887230` terminó con conclusión `failure`; los jobs Android, frontend, E2E y backend devolvieron `steps=null`. Por tanto, este run no demuestra que las suites se hayan ejecutado y no puede etiquetarse como PASS ni como fallo funcional del código. La siguiente aceptación requiere un run con pasos y logs reales sobre el SHA candidato. El branch comparison consultado fue 493 ahead / 0 behind; PR #489 permanecía draft y sin merge.


## Reintento de CI — 2026-11-29

Se solicitó un reintento de los cuatro jobs fallidos del run `46231006749` sobre el HEAD `333883287e0576c8755ba747e732b03ed1233d93`. El reintento volvió a concluir `failure`; los cuatro jobs (backend, frontend, Android y E2E) devolvieron una lista de pasos vacía (`steps=[]`). La descarga de logs del job backend devolvió `BlobNotFound`. Esto confirma que no hay evidencia de ejecución de las suites; no se puede atribuir a un test funcional ni declararlo PASS. Se necesita resolver el entorno de Actions/runner antes de aceptar el código.


## Último snapshot de validación — 2026-11-29 05:56 UTC

HEAD observado: `5210648a917a05a88872c7a7bc8a0cd246e3c5cf`; PR #489 abierta y draft, 513 commits ahead / 0 behind, 304 archivos (+21.229 / −2.065). Run `46231263592`: failure en frontend/backend/Android/E2E; los cuatro jobs devuelven `steps=null`. No hay evidencia de ejecución de tests. El cambio BKT descrito en §28 de WCE tiene tests escritos, no ejecutados. No aceptar ni fusionar hasta tener CI con pasos/logs reales y revisión del diff.


## Snapshot de CI posterior al cambio BKT — 2026-11-29 05:57 UTC

HEAD observado antes de este addendum: `06635dfeb775f08bf357bb75e5ed3d9d956e3d31`. PR #489 sigue OPEN/DRAFT/unmerged; 522 commits ahead / 0 behind; 308 archivos (+21.277 / −2.070). Run `46231347354` concluyó failure en Android, E2E, frontend y backend; todos los jobs tienen `steps=null`. Por tanto, los tests añadidos al BKT y los checks documentales no se han ejecutado. Se requiere resolver GitHub Actions/runner y obtener logs reales antes de aceptar.


## Continuidad de aceptación — estabilidad y gobernanza (2026-11-29)

Nuevos documentos obligatorios:
- docs/FINAL_EXECUTION_PROTOCOL.md
- docs/PRODUCT_INVARIANTS.md
- docs/UX_ACCEPTANCE_GATES.md
- docs/TECHNICAL_DEBT_REGISTER_2026-11-29.md

La PR #489 añade límites de timeout en el cliente frontend (30 s general, 45 s tutor, 60 s export) y trata el timeout de Quiz como resultado incierto, sin reintento automático ni cola offline. Existen pruebas escritas para fetch colgado, lectura de body colgada y refresh transitorio; no están ejecutadas.

## Regla CI

Un workflow configurado o un job que termina sin runner/steps no es un resultado de test. Todo reporte de aceptación debe declarar SHA, comando, sistema operativo/runtime, entorno, número de pruebas, pass/fail/skip/xfail, logs y artefactos. Las suites parciales no sustituyen a la matriz completa de release.

## Regla de scores

Reportar implementación, integración, pruebas, seguridad, operación y despliegue por separado. No crear un porcentaje global. El scorecard histórico no equivale a aceptación de producción.
