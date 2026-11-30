> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Traspaso a la siguiente IA

Si solo lees un documento después del manual, lee este. Reglas del proyecto en [`CLAUDE.md`](CLAUDE.md) (obligatorio) y [`docs/PROTOCOLO_VERIFICACION.md`](docs/PROTOCOLO_VERIFICACION.md).

## 1. Qué hacer primero (en este orden)

1. **Comprobar el estado real**, no el de estos documentos: `git fetch origin`; `git log --oneline -5 origin/master`; `python scripts/ledger.py next`. Estos documentos describen `7b145b8f` (2026-11-02).
2. **No fusiones ni despliegues.** `master` lo fusiona solo el dueño (ADR-45); no uses `--no-verify`; trabaja en una rama y abre PR en borrador.
3. Pregunta al dueño (o confirma en el ledger) estos tres bloqueos antes de tocar nada sensible: `ENVIRONMENT=production` (H1), llamadores de `X-Admin-Key` (H2), decisión del Plan C de contenido.
4. Retoma las 8 ramas en el orden de [`WHETZY_GITHUB_DEPLOYMENT_ORDER.md`](WHETZY_GITHUB_DEPLOYMENT_ORDER.md): primero pasar el **nivel 2 y el §7** en cada una; después, el dueño decide.
5. Abre PR para las ramas que no lo tienen (`admin-hmac`, `hoy-estado`, `salida-tiendas`, `fix-fecha-precios`) con la plantilla de evidencia de #407–#410.
6. Ataca el backlog de seguridad por severidad ([`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md)): S-6, S-3, S-5, S-4; luego carreras de pagos Pg-1, Pg-4, Pg-7 (reproduce antes de arreglar).

## 2. Qué no repetir

- **No repitas la auditoría de arquitectura/seguridad/pagos/académico**: están en los 16 documentos. Repite solo lo marcado **No verificado**.
- **No reabras decisiones** del dueño: ADR-45, 49, 50, 54, 58, 70, 86, 94–98 y las de [`WHETZY_DECISIONS_AND_PENDING_WORK.md`](WHETZY_DECISIONS_AND_PENDING_WORK.md) §2. No cambies precios, límites ni prestaciones de planes sin autorización.
- **No leas `docs/AUTONOMOUS_STATE.md` entero** (~29.500 tokens): `python scripts/ledger.py next|show <ID>|blocked|stats`.

## 3. Trampas del entorno (medidas)

| Trampa | Qué hacer |
|---|---|
| El hook solo está activo si `git config core.hooksPath .githooks` | Ejecutarlo en un clon nuevo |
| `scripts/check_docs.py` necesita el venv y `PYTHONPATH=backend` | `cd backend && PYTHONPATH=. ../.venv/bin/python ../scripts/check_docs.py` (o la ruta de tu venv) |
| Cachés de mypy/pytest dentro del proyecto con OneDrive/CFA | Fuera del proyecto (`MYPY_CACHE_DIR`, `-o cache_dir=`) |
| Escribir ficheros del proyecto desde Python en Windows falla («Bad file descriptor») | Escribe al scratchpad y `cp` |
| La regresión visual no se reproduce en contenedor | No regeneres baselines allí; usa el entorno de referencia |
| Restaurar tras una mutación con `git checkout <fichero>` revierte **todo** el fichero | Copia de seguridad con `cp` antes de mutar |
| Comprobar si corre el nivel 2 con `pgrep -f` se auto-detecta | `ps -eo etime,args \| grep -E "^ *[0-9:-]+ bash scripts/ci_local"` |
| `alembic check` imprime mucho | Filtra la salida |
| CI de GitHub en rojo en segundos | Es el estado base (P-1); no lo «arregles» re-ejecutando; no uses commits vacíos |
| Migraciones | Una cabeza; `alembic revision`; actualizar cabeza y recuento en `CLAUDE.md`, ledger y RUNBOOK |

## 4. Mapa mínimo para orientarse

| Quiero… | Voy a |
|---|---|
| Entender la arquitectura | [`WHETZY_ARCHITECTURE.md`](WHETZY_ARCHITECTURE.md) |
| Encontrar un endpoint o servicio | [`WHETZY_BACKEND_MAP.md`](WHETZY_BACKEND_MAP.md) |
| Encontrar una pantalla o componente | [`WHETZY_FRONTEND_MAP.md`](WHETZY_FRONTEND_MAP.md) |
| Tocar el esquema | [`WHETZY_DATABASE_AND_MIGRATIONS.md`](WHETZY_DATABASE_AND_MIGRATIONS.md) |
| Cambiar auth, roles, claves | [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md) |
| Cambiar planes, créditos, reembolsos, tutor | [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md) |
| Cambiar práctica, simulacros, certificados | [`WHETZY_ACADEMIC_ENGINE.md`](WHETZY_ACADEMIC_ENGINE.md) |
| Tocar tareas periódicas, correo, push | [`WHETZY_AUTOMATIONS_AND_JOBS.md`](WHETZY_AUTOMATIONS_AND_JOBS.md) |
| Integrar un proveedor o webhook | [`WHETZY_API_AND_INTEGRATIONS.md`](WHETZY_API_AND_INTEGRATIONS.md) |
| Subir cambios | [`WHETZY_TESTING_AND_QUALITY.md`](WHETZY_TESTING_AND_QUALITY.md), [`WHETZY_DEPLOYMENT_AND_RECOVERY.md`](WHETZY_DEPLOYMENT_AND_RECOVERY.md) |
| Limpiar duplicados | [`WHETZY_DUPLICATION_AND_DEAD_CODE.md`](WHETZY_DUPLICATION_AND_DEAD_CODE.md) (nada se borra sin PR y sin búsqueda de importaciones dinámicas) |
| Saber qué rama es qué | [`WHETZY_SESSION_AND_BRANCH_INVENTORY.md`](WHETZY_SESSION_AND_BRANCH_INVENTORY.md) |

## 5. Estado de las sesiones al cierre

Ver el *Registro de cierre* al final del [Inventario](WHETZY_SESSION_AND_BRANCH_INVENTORY.md). Resumen: esta sesión coordinadora cierra los PR #407–#410 sin fusionar y las sesiones accesibles en reposo se archivan tras documentar su trabajo; la sesión «Contenido con Haiku 5.5» queda con una **decisión del dueño pendiente** (documentada en Riesgos C-1).

## 6. Cómo trabajar sin repetir errores de esta misión

- Etiqueta cada afirmación (Verificado / Parcialmente / No verificado / Obsoleto / Contradictorio) y distingue IMPLEMENTED, TESTED, MERGED, VERIFIED IN PRODUCTION.
- Las lecturas de agentes de Haiku sirven para inventario; **verifica por muestreo** antes de citarlas (en esta misión 5/5 afirmaciones de seguridad contrastadas coincidieron, pero un grep mío dio un falso positivo y otro análisis estático dio falsos «muertos»).
- Una guarda que no has roto a propósito no sabes si vigila algo: mútala, mírala en rojo, restaura con copia.

## 7. Continuar el análisis de dimensiones (v2)

Alcance corregido por el dueño: **solo análisis y documentación**; no se construyen herramientas de medición.

1. Lee [`WHETZY_SCORECARD.md`](WHETZY_SCORECARD.md) §1 (método) y §2 (recuento): 129 evaluables, 160 IDs reservados, 124 derivada, 158 amplía #42.
2. Para mejorar una fila no uses porcentajes: ejecuta una comprobación de **lectura**, anota procedimiento exacto, entorno, fecha, commit, resultado esperado y obtenido, verificador y limitaciones, y cambia la capa correspondiente (Implementación, Verificación u Operación) de `unknown` a su valor con etiqueta V/L/G/N.
3. Orden sugerido (P0 del [diagnóstico](WHETZY_EXECUTIVE_DIAGNOSIS.md)): suite completa de `master` en entorno controlado → `pip-audit`/`npm audit` → reproducir los riesgos de pagos → formalizar las tres observaciones (CI, `/metrics`, proveedores OAuth).
4. Una evidencia de local o CI **no** sube la capa Operación; solo una observación de producción (de solo lectura y autorizada) lo hace.
5. Si encuentras una afirmación contradictoria, añade una fila a [`WHETZY_HISTORICAL_DISCREPANCIES.md`](WHETZY_HISTORICAL_DISCREPANCIES.md); no borres filas.
6. No implementes dashboard, endpoints, modelos, migraciones ni automatizaciones, no cierres ni fusiones PR, y no crees ADR para aprobar una implementación futura.
7. Usa el intérprete correcto para `check_docs.py`: el entorno del proyecto con Python 3.12 y `PYTHONPATH=backend` (con el Python 3.11 del sistema falla el chequeo de OpenAPI).


## Handoff update — 2026-11-29

Before continuing implementation, read `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` with the transformation plan, gap register, WCE architecture, `AUTONOMOUS_STATE.md` and `DECISIONS.md`. The catalog adds D01–D15 as audit domains, not as confirmed missing features. Reconcile each domain with actual modules and existing ledger rows before creating IDs, migrations or services. Preserve branch/PR workflow; no merge or deploy before executable CI and release gates.


## 8. Continuidad vigente — corte 2026-11-29 (supersede notas del 2 de noviembre)

### Estado exacto de GitHub
- Repositorio: `Neopram/whetzy`; PR #489; rama `feat/whetzy-clean-transform-2026-11-28`.
- HEAD: `834e00e6e681235d75710384e545fb919f541020`; base de PR/master: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- PR OPEN / DRAFT / mergeable según la lectura de GitHub; 1.056 commits ahead, 0 behind, 370 archivos, +28.460 / −2.633. No está mergeada.
- No se ha desplegado producción ni aplicado migración desde esta continuación. No cambiar `master`.

### Trabajo incorporado desde la última continuidad
- Registro administrativo: `AdminActionLog.result` y `request_id`; middleware valida la cabecera y limpia contexto con `finally`; el Owner con 2FA ve resultado/correlación en el endpoint y en el panel ES/EN.
- Privacidad: exportación RGPD versionada a v4; actor-side reason/data omitidos, target-side reason de su propio caso conservado; IDs/IP/request ID/data minimizados; purga desvincula ambos roles y limpia texto libre, IP y request ID; IP/request ID se minimizan a 90 días.
- Migración `20261130_admin_action_log_context` después de `20261130_learning_assistance_events`, con downgrade protector. El test de grafo y los documentos señalan esa revisión como head esperado.
- Pruebas nuevas/ampliadas para persistencia, validación de request ID, API, export, purga, retención, grafo Alembic y visibilidad en UI. Traducciones ES/EN, contrato backend y mocks frontend actualizados.
- JSON de traducciones/contratos/fixtures parseado correctamente de forma estática. TypeScript, Vitest y Pytest no ejecutados.

### Bloqueo de validación
- Run `46266477358` asociado al HEAD actual al corte: los cuatro jobs terminan en failure con `steps=null`. No contar como tests fallidos ni como PASS.
- `.github/workflows/ci.yml` usa `ubuntu-latest` (no self-hosted); la causa raíz externa no está confirmada.
- No ejecutar `alembic upgrade`, downgrade ni re-upgrade en producción. PostgreSQL y el estado `alembic_version` desplegado siguen sin validarse.
- Gate 55.2 permanece PARCIAL: el registro actual refleja acciones confirmadas; aún no registra intentos administrativos fallidos en una transacción independiente. El TTL del evento mínimo de auditoría sigue pendiente de decisión legal/operativa.

### Siguiente secuencia obligatoria
1. Resolver el acceso a un runner funcional en el SHA vigente o disponer de un runner aislado autorizado.
2. Ejecutar backend (incluyendo la suite lenta), migración PostgreSQL fresh + downgrade/re-upgrade, frontend (typecheck/Vitest/i18n/build), E2E y Android; conservar logs y reportar cada job por separado.
3. Corregir fallos funcionales reales y repetir en el nuevo SHA.
4. Validar export/purga con ledgers no vacíos y matriz SQLite/PostgreSQL.
5. Completar auditoría de intentos fallidos y definir retención del evento mínimo antes de cerrar 55.2.
6. Revisión independiente de seguridad, académica y legal; solo entonces preparar aceptación del Owner.

No inventar porcentaje global: `WHETZY_SCORECARD.md` declara que no calcula media global; diferenciar implementación, verificación y operación.


## 9. Delta de continuidad tras reconciliar CI — 2026-11-29

La última lectura de GitHub después de los cambios de documentación de esta continuación informa:
- HEAD `0ed99b1b14258e54222129eba05259c4ab1b6fd1`; PR #489 OPEN / DRAFT / unmerged / mergeable.
- 1.059 commits ahead, 0 behind, 370 archivos, +28.515 / −2.633; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- Run automático `46266639102`: backend, frontend, Android y E2E completados con `failure`; los cuatro exponen `steps=null`. No hubo evidencia de ejecución y no debe contarse como fallo funcional ni como PASS.
- El YAML de CI declara `ubuntu-latest` para los cuatro jobs. La causa raíz externa continúa sin identificarse.
- No se ha aplicado migración, fusionado PR ni desplegado producción.

El avance cuantificable de la oleada de auditoría administrativa se estima en **~80% de implementación**: modelo, middleware, API, exportación v4, purga, minimización de 90 días, UI ES/EN, contratos, pruebas escritas y documentación están incorporados. La verificación ejecutable de esta oleada permanece en **0%** hasta que haya runner con steps y resultados. Faltan, además, auditoría de intentos fallidos en una transacción independiente y decisión de retención del evento mínimo.

No extrapolar este 80% al producto Whetzy ni a la PR completa. El scorecard no define ni calcula un porcentaje global ponderado.

## Continuidad vigente — orden World-Class no destructiva (2026-11-29)

### Punto de partida confirmado
- Repo: Neopram/whetzy.
- PR #489, rama feat/whetzy-clean-transform-2026-11-28.
- HEAD de código antes de la expansión documental: 14250e0e35fda35baf65682b2d47e3e189724a57.
- Base PR observada: ea3e11b59f472bb0e8842dd56ab1f740af5a4855.
- PR abierta, Draft, no fusionada, mergeable en la lectura consultada.
- Inventario paginado de branches: 373 nombres; una PR abierta detectada. No se eliminó ni fusionó ninguna rama.
- La rama backup/whetzy-489-before-content-import-2026-11-28 se conserva como snapshot de 87 archivos; no usarla como release.

### Cambios de código de esta continuación
- API frontend: timeout 30 s por defecto, 45 s tutor, 60 s exportación, también durante el body JSON.
- Timeout devuelve resultado incierto. Quiz no lo convierte en offline saved ni reenvía automáticamente.
- Refresh transitorio no invalida sesión.
- Tests para fetch colgado, body colgado y refresh timeout añadidos a services.api.test.ts.
- Estado: IMPLEMENTED + TESTS_WRITTEN. No hay evidencia de Vitest/typecheck ejecutados.

### Documentación viva añadida
- FINAL_EXECUTION_PROTOCOL.md
- PRODUCT_INVARIANTS.md
- UX_ACCEPTANCE_GATES.md
- TECHNICAL_DEBT_REGISTER_2026-11-29.md
- Se actualizan README/índice, CLAUDE, ledger, plan maestro, arquitectura, transformación, gap register, capability catalog, riesgos, scorecard, changelog, runbook, API y despliegue/recuperación.
- Los documentos son criterios y registros; no significan que los gates estén pasados.
- Ledger: fila 42.3 permanece PARCIAL (el cliente tiene deadlines, pero E2E/server-side timeouts y pruebas siguen pendientes). Serie 55 permanece 0/17 DONE.

### Siguiente ejecución obligatoria
1. Consultar el HEAD final de PR y workflow runs de ese SHA exacto.
2. Resolver el runner (Owner: Settings → Actions → General / Billing and licensing → Actions) o autorizar runner aislado.
3. Ejecutar Vitest/typecheck/i18n/build, backend completo y suite lenta, tests de contenido, PostgreSQL migration fresh/upgrade/downgrade/re-upgrade, E2E y Android; guardar logs/totales.
4. Revisar idempotencia/reconciliación de cada mutación crítica, timeouts DB/provider/worker, pagos sandbox, export/purge, seguridad y WCAG.
5. Presentar resultados por dimensión y solicitar aprobación del Owner; nunca merge/deploy automáticamente.

### Límite de alcance
No crear otra serie ni duplicar IDs. No cambiar precio/planes, ADR, permisos del Owner, catálogo o runtime para elevar el progreso. WI permanece independiente y read-only/aggregate cuando se autorice. No se calcula porcentaje global.

## Continuidad final de esta oleada — jobs fail-closed y aceptación (2026-11-29)

### Estado exacto de GitHub
- HEAD: `de0b26bb75008c423495117bd796250be774dd73`; PR #489 OPEN / DRAFT / unmerged / mergeable.
- Base: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- 1.101 commits ahead, 0 behind, 375 archivos, +29.745 / −2.706.
- Run automático `46269858022` asociado al HEAD actual: backend, frontend, Android y E2E terminan en failure con `steps=null`; no se acredita checkout ni ejecución de tests. No contarlo como fallo funcional ni como PASS.

### Oleada de background jobs
- Auditoría confirmó que no hay productor interno de filas `Job` en la app; la cola no debe poblarse artificialmente.
- `send_email`, `export_csv`, `dkt_retrain` se retiran del registry activo; los nombres de funciones siguen como compatibilidad, pero fallan con `DisabledJobTypeError`. `execute_job` rechaza también tipos desconocidos.
- Si aparece una fila legacy, `process_pending_jobs` la deja en `failed` con código explícito, `completed_at`, sin `result`, sin falso `done` y sin retry automático.
- Los handlers activos siguen siendo `reactivation_check` y `run_payouts`. Email transaccional se envía por `app.services.email`; CSV carece de contrato/productor aprobado; DKT sigue offline-only.
- Se añadieron tests para los tres job types legacy, tipo desconocido y estado terminal. **Escritos, no ejecutados.**
- Sigue abierta la deuda DEBT-OPS-01: no hay lease recovery si un proceso muere después de marcar una fila running; tampoco timeout por tipo, retry persistente ni dead-letter formal. No reencolar trabajos con side effects sin idempotencia y reconciliación.

### Inventario documental
Se incorporan cuatro documentos nuevos y se actualiza `docs/INVENTARIO_DOCS.md` a 273 rutas únicas (28 normativos-vivos, 109 referencias-vivas, 91 históricos, 39 legales, 6 obsoletos). El inventario estructural sigue pendiente de ejecutar `scripts/check_docs.py` en entorno Python correcto.

### Siguiente dependencia
Owner: resolver el runner de Actions o autorizar uno aislado. Agente: ejecutar suites exactas en SHA vigente; no presentar los tests de timeout, privacidad o jobs como aprobados hasta ver logs/artefactos reales. Después, auditar lease/recovery e idempotencia de cada job activo, probar PostgreSQL SKIP LOCKED y crash/restart. Ningún merge, deploy, migración productiva o pago queda autorizado por esta oleada.

## Corte exacto de continuidad — PR #489 / HEAD `101f453bcd4bbc4d35bea583f1f92b17b06f2830` (2026-11-29)

### GitHub
- PR #489: OPEN / DRAFT / unmerged / mergeable.
- Rama: `feat/whetzy-clean-transform-2026-11-28`; base/master SHA: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- HEAD: `101f453bcd4bbc4d35bea583f1f92b17b06f2830`.
- 1.185 commits ahead, 0 behind; 382 archivos; +31.094 / −2.797.
- Run automático exacto `46272384695`: backend, frontend, Android y E2E completados con failure; los cuatro jobs exponen `steps=null`. No se acredita checkout ni ejecución de pruebas. No es PASS ni fallo funcional confirmado. La causa raíz externa continúa sin demostrar.

### Código y criterios nuevos de esta continuación
- API frontend común y rutas no estándar con deadlines: 30 s default, 45 s tutor, 60 s export; flags 8 s; Web Push read 8 s / mutations 12 s; browser push 12 s y prompt 60 s; newsletter 12 s; campaign telemetry 1,5 s; health status 5 s.
- El deadline cubre JSON body parsing. Caller AbortError se preserva; timeout da outcome unknown. Quiz no se encola offline ni se reenvía automáticamente.
- Newsletter usa estado uncertain; Perfil confirma DELETE remoto/local de Push antes de apagar la preferencia. Si falla, mantiene preferencia y endpoint local para reintento.
- PushManager.subscribe no puede abortarse: si resuelve después del deadline, el hook elimina la suscripción local tardía y no envía POST al backend.
- Tests escritos para services API, flags, newsletter, Push, Profile y health. No ejecutados.
- Worker: tipos legacy sin productor salen del registry y fallan con job_type_disabled; unknown type con unknown_job_type. Batch default=1. Cancelación en handler hace rollback de DB no confirmada, deja failed/outcome_unknown y no reintenta; cancelación de claim antes del handler libera solo si el timestamp sigue siendo el del claim original, sin pisar successor. Tests escritos, no ejecutados.
- Continúa pendiente lease/token/heartbeat/fencing para recuperar filas running tras crash, timeouts por tipo, retry persistente y dead-letter. La protección de timestamp no es lease recovery.

### Documentación actualizada
FINAL_EXECUTION_PROTOCOL.md, PRODUCT_INVARIANTS.md, UX_ACCEPTANCE_GATES.md, TECHNICAL_DEBT_REGISTER_2026-11-29.md y los registros canónicos/operativos se han reconciliado. El ledger no crea series nuevas ni marca 42.3/INV-16 como DONE. La serie 55 continúa 0/17 DONE. No hay porcentaje global válido.

### Próximo gate
Owner: resolver Actions Settings/Billing o autorizar runner aislado. Agente: ejecutar suites y migraciones en SHA exacto con logs/totales. Después: revisar server-side timeouts, payment sandbox, E2E, lease recovery, WCAG manual, SLO performance, backups/restore. No merge, deploy, migración productiva o pago desde esta PR.

## Corrección de corte posterior — `294d33aa1f7b09dc9eec1709aac18c01e5466805` (2026-11-29)

La última lectura de GitHub después de la oleada adicional informa:
- PR #489 OPEN / DRAFT / unmerged / mergeable.
- Rama `feat/whetzy-clean-transform-2026-11-28`; base/master `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- 1.190 commits ahead, 0 behind; 382 archivos; +31.164 / −2.797.
- Run `46272537127` asociado a este SHA: los cuatro jobs (backend/frontend/Android/E2E) terminan `failure` con `steps=null`. No hubo evidencia de checkout ni ejecución de tests. No es PASS ni fallo funcional confirmado.
- El inventario de review threads de PR devuelve 0 hilos abiertos; no sustituye revisión independiente.

El código nuevo de timeouts, estados inciertos, baja Push, cancelación de workers y claim guard está incorporado en la rama; sus pruebas siguen escritas/no ejecutadas. No se ha mergeado, desplegado, aplicado migración productiva ni tocado `master`.


## Continuidad remota exacta — 2026-11-30 / PR #489

**No usar los cortes anteriores como HEAD actual.** El estado remoto confirmado es:

- Rama: `feat/whetzy-clean-transform-2026-11-28`
- HEAD: `a16b46a9373a2b728e74cc49beafd5c5b4db132f`
- Base `master`: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`
- PR #489: OPEN / DRAFT / unmerged; 1.469 commits ahead, 0 behind; 426 archivos (+38.694 / −3.148).
- Run exacto [46363197279](https://github.com/Neopram/whetzy/actions/runs/46363197279): backend, frontend, Android y E2E completan sin runner (`runner_id=0`, `steps=[]`). No se ejecutó checkout, instalación ni prueba. No declarar PASS ni fallo de código.
- Master no se modificó; no hubo merge, deploy, migración aplicada ni operación de pago.

### Trabajo técnico incorporado desde el corte anterior
- Alembic: se reconciliaron el test de grafo, Runbook y ledger con la punta fuente `20261130_admin_failure_audit` (94 archivos visibles); solo inspección estática. PostgreSQL runtime desconocido.
- Billing: `payout.completed` usa fila bloqueada, identidad exacta e importe exacto; importe ausente/malformado/distinto queda en `processing`. El marketplace/payout sigue desactivado.
- Sandbox JS: Worker dedicado `/js-worker.js`, CSP de respuesta `connect-src 'none'`, sin scripts externos ni workers hijos, retorno por MessagePort. E2E intenta red/import/worker hijo/spoof; no ejecutado. CSP es defensa en profundidad, no VM.
- Trust flows: pruebas de 404 vs indisponibilidad para Certificate/Mastery; Duel conserva opción y no avanza sin ACK; backend trata replay idéntico como idempotente y elección distinta como 409; E2E simula commit server-side y pérdida de respuesta.
- Projects: la documentación ahora refleja que Python/JS son exploratorios y no pueden avanzar ni completar por el booleano del cliente; SQL sigue verificado en servidor.

### Bloqueos y siguiente orden
1. Owner: resolver disponibilidad/asignación de GitHub Actions hosted runner o autorizar un runner efímero aislado sin secretos de producción. No repetir retries idénticos.
2. Después: ejecutar primero pruebas focalizadas (Alembic graph, webhook payout, test duels idempotency, Certificate/Mastery retries, JS sandbox CSP, Project verification), corregir fallos reales y luego suite completa.
3. PostgreSQL desechable: fresh upgrade, downgrade protector y re-upgrade; pruebas de concurrencia/webhooks, export/purge, worker leases.
4. Mantener gates legales/editoriales, H.10 beta, H.9 accesibilidad física, Paddle cancellation reconciliation, performance/backup/restore y release Owner como bloqueados hasta evidencia.
5. No fusionar, desplegar, alterar master o activar payments/payouts sin aceptación explícita del Owner.

El histórico de este documento describe cortes anteriores. El SHA anterior y este bloque son la referencia vigente de continuidad.


## Git governance — Owner action added 2026-11-30

The latest remote branch object reports `master.protected=false`. The available integration cannot read branch protection settings (403), and the rulesets endpoint returns a plan/public-repository restriction. Before release, the Owner must arrange protected-`master` enforcement (PR review, no self-approval, required real checks, no force-push/deletion) or choose a supported alternative. No repository visibility, plan or protection setting was modified.


## Continuidad remota exacta — 2026-11-30, corte posterior

**SHA remoto:** `9e5c522cf0b5a5a329e2998653ba30528944ec00`  
**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**Base:** `master` / `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`  
**PR #489:** OPEN / DRAFT / unmerged · 1.483 commits ahead · 0 behind · 430 archivos (+39.376 / −3.216, según el snapshot de GitHub anterior a este addendum).

### CI del SHA exacto

[Run 46365686879](https://github.com/Neopram/whetzy/actions/runs/46365686879) corresponde a este HEAD. Los cuatro jobs terminaron con failure antes de ejecutar pasos: `runner_id=0`, runner vacío, `steps=[]`. No es PASS ni fallo funcional del código. No repetir retries idénticos.

### Continuación implementada desde el handoff anterior

- El Markdown de contenido bloquea esquemas ejecutables y URL protocol-relative; destinos no permitidos se convierten en texto plano.
- Tutor tiene regresiones parametrizadas para Python, JavaScript, fill_blank_exec y fix_bug, usando proveedor capturador.
- Perfil/Push tiene regresión de fallo de lectura de la preferencia: interruptor permanece deshabilitado y no hay acción remota por un valor inventado.
- Evidence build separa commit de código, SHA del árbol `content/` y fecha del último commit de contenido; shallow history queda expresado como desconocido.
- La matriz de retención incluye `admin_action_failures` con purga de 90 días; el Runbook distingue claramente snapshots históricos del head actual de migraciones.
- El plan de las doce oleadas se actualizó sin marcar DONE: sigue sujeto a las evidencias del runner, PostgreSQL, pruebas dinámicas y dependencias humanas.

### Siguiente ejecución

1. Owner: resolver el bloqueo de asignación de GitHub Actions runner y la protección de `master`. No cambiar `runs-on` ni eliminar gates a ciegas.
2. Con runner real, ejecutar primero smoke y pruebas focalizadas del último SHA; corregir cualquier fallo de código observado.
3. PostgreSQL desechable: `alembic heads`, fresh upgrade, downgrade protector, re-upgrade; luego concurrencia/replay/export/purge/worker.
4. Browser real: CSP de cada Worker, spoof, pérdida de respuesta Duel, errores públicos, navegación y responsive; después a11y/performance.
5. Conservar Track30 NO_GO, payouts apagados, Stripe legacy desactivado y cancelaciones Paddle P0 hasta los sign-offs requeridos.

No merge, deploy, mutación de master, credenciales reales, operación de pagos ni cambios en WI.


## Handoff exacto — 2026-11-30 — corte de código `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2`

- PR #489: OPEN / DRAFT / unmerged; rama `feat/whetzy-clean-transform-2026-11-28`; base `master` en `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- Comparación: 1.484 commits ahead, 0 behind; 430 archivos (+39.499/−3.216) antes de este commit documental.
- Run [46366111315](https://github.com/Neopram/whetzy/actions/runs/46366111315) para el SHA exacto: cuatro jobs, todos `runner_id=0`, runner vacío, `steps=[]`. No se ejecutó código.
- El árbol de trabajo contiene 94 migraciones fuente y la punta es `20261130_admin_failure_audit`; test AST actualizado pero sin ejecución.
- Los últimos bloques incorporados incluyen: worker JS dedicado/CSP, safe Markdown links, provenance de contenido en Evidence, tests de contexto Tutor y Push, alineación lección/quiz fail-closed, retención admin failures y reconciliación de arquitectura/competencia.
- Payouts siguen apagados; falta moneda/proveedor canónicos. Cancelación/restauración Paddle sigue P0; Stripe legacy disabled; RevenueCat inactive.
- Track30 sigue NO_GO. Ninguna oleada está en DONE solo por tener código o tests escritos.

**Orden para continuar:** resolver runner + branch protection con Owner; después ejecutar focalizadas, suites completas y migraciones PostgreSQL desechables. Mantener sin merge/deploy ni secretos reales.
