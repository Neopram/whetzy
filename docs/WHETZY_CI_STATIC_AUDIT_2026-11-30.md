# Whetzy — auditoría estática del pipeline CI
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA auditado:** `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e`  
**Fuente:** `.github/workflows/ci.yml` (único workflow localizado en el árbol de la rama).

## Resultado ejecutivo

El pipeline declara cuatro carriles independientes (backend, frontend, e2e, android) y cubre comprobaciones sustanciales: migraciones PostgreSQL fresh/rollback/re-upgrade, contratos docs/ledger/licencias, auditoría de dependencias, lint/typecheck, tests, cobertura, build, prerender, bundle, i18n, Playwright y compilación Android. La definición estática parece completa como matriz de validación, pero no se puede certificar operatividad mientras los jobs permanezcan queued y sin steps/runner observables.

**No se ha ejecutado ni modificado el workflow.** No se ha realizado dispatch, rerun ni retry.

## Disparadores y estructura

- `push` en `master`, `pull_request`, `workflow_dispatch` y schedule diario a las 04:00 UTC.
- Los cuatro jobs usan `ubuntu-latest`; no se observan self-hosted runners ni matriz de shards.
- La rama auditada produjo run exact-SHA `46480126672` para SHA `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e`, evento `pull_request`, estado QUEUED. Los cuatro jobs (backend/frontend/e2e/android) estaban queued; no había steps ni tiempos de inicio observables en la respuesta consultada.

## Cobertura declarada por job

### Backend
- PostgreSQL 16 desechable.
- Alembic upgrade fresh; downgrade a `20261116_skill_bkt_params`; upgrade a head.
- `check_docs.py`, `ledger.py check`, `check_source_licenses.py`.
- `pip-audit` con excepciones CVE/PYSEC explícitas y justificadas en comentarios.
- Banco de preguntas, cobertura por skill, Ruff, mypy, pytest con cobertura mínima 80 %, suite slow separada (hasta 60 min).
- Cobertura como artefacto.

### Frontend
- Node 22, `npm ci`, `npm audit --audit-level=high`, TypeScript, oxlint, Vitest con coverage, build.
- Verificación prerender, bundle size, ausencia de orígenes externos, Pyodide e i18n ES/EN.

### E2E
- PostgreSQL 16 desechable, migraciones y seed de contenido/gamificación.
- npm ci, Playwright Chromium y `npm run test:e2e`.
- Reporte Playwright y resultados subidos en caso de fallo.

### Android
- Node 22 y Java 21.
- npm ci, build web, Capacitor sync, `./gradlew assembleDebug`.
- APK debug sin firmar como artefacto; no es una release firmada.

## Hallazgos / límites

1. **Bloqueo de ejecución:** el run exact-SHA sigue queued. No se puede atribuir a un test, checkout, dependencia o runner concreto sin logs/steps. La ausencia de evidencia de ejecución no es PASS ni FAIL funcional.
2. **No hay dispatch diagnostic independiente confirmado:** el workflow permite `workflow_dispatch`, pero en esta sesión solo se dispone de lectura de runs/jobs y commits; no se ha enviado un dispatch.
3. **La cadena PostgreSQL es una prueba fuerte prevista**, pero solo se acredita cuando el job backend arranca y publica su resultado. El downgrade target fijo debe revisarse cuando se evalúe si todas las migraciones nuevas se deshacen/reaplican como se espera.
4. **Dependencias:** las excepciones de pip-audit son deuda explícita; no ampliar ni eliminar ignorados sin comprobar alcance, explotabilidad y fix upstream. npm audit bloquea HIGH/CRITICAL según el nivel configurado.
5. **Android:** el job valida compilación debug, no firma, Play Store, runtime en dispositivos ni aprobación de tiendas.
6. **Cross-browser:** el workflow instala Chromium solamente; no prueba WebKit ni Firefox. Para el gate P0 del playground se requiere ampliar a los tres motores en una ejecución dedicada o matriz separada, después de resolver el diseño.
7. **No se han inspeccionado secretos/configuración de Actions** (el endpoint sensible no está disponible en esta conexión). No afirmar que no existan secretos o permisos excesivos.

## Recomendaciones por orden

- R1: recuperar un run real exact-SHA y obtener logs de asignación/checkout; evitar reintentos ciegos.
- R2: ejecutar primero guards ligeros (`ledger.py check`, `check_docs.py`, licencias) y registrar SHA/comando/salida.
- R3: validar PostgreSQL fresh → downgrade → upgrade y conservar logs/versiones.
- R4: conservar artefactos de cobertura, Playwright y APK con retención y enlace al SHA.
- R5: incorporar Firefox/WebKit solo al gate de sandbox y cuando el runner vuelva a ejecutar.
- R6: auditar permissions, pinning de actions a SHA, secrets, cache keys y supply chain cuando la evidencia de configuración esté disponible.

## Estado

- Auditoría estática CI: PASS (alcance del archivo y jobs descritos).
- Operatividad CI: BLOCKED / UNVERIFIED.
- Tests: NOT RUN / no evidencia.
- Cambios funcionales o de workflow: ninguno.


## Addendum — reproducibilidad y supply chain

La auditoría complementaria `docs/WHETZY_DEPENDENCY_AND_CONFIG_AUDIT_2026-11-30.md` encontró 34 pins directos exactos Python sin lock transitivo, package-lock v3 con 389 paquetes y metadatos resolved/integrity/license presentes, y 13 usos de Actions fijados a tags mayores en vez de SHA inmutables. No se ejecutaron pip-audit/npm audit ni un scanner de secretos: los jobs no arrancan y GitHub Secrets no es visible desde esta conexión. No se cambiaron dependencias ni versiones de Actions.


## Addendum — regresión de restore

Se añadió `scripts/test_db_restore_error_handling.sh` (stubs, sin base de datos ni secretos) y se incorporó al job backend. Comprueba que `pg_restore` exit 2 se propaga y que psql no se ejecuta tras un fallo. La corrección y el test están escritos, no ejecutados. Run exact-SHA del commit que contiene la modificación: `46482381309`, QUEUED; cuatro jobs queued.
