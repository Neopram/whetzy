> **Refresh notice — 2026-11-30:** The 2026-11-29 cut-off recorded in this register is a historical checkpoint. The current PR head, CI run, focused ADR/billing findings and newly added regressions are in [ADR_TRACEABILITY_AUDIT_2026-11-30.md](engineering/ADR_TRACEABILITY_AUDIT_2026-11-30.md) and [RELEASE_READINESS_2026-11-30.md](RELEASE_READINESS_2026-11-30.md). Do not carry forward old issue statuses or HEAD values without rechecking the remote candidate.

# Registro vivo de deuda técnica y brechas — corte 2026-11-29

**Repositorio:** Neopram/whetzy  
**Rama:** feat/whetzy-clean-transform-2026-11-28  
**Último corte remoto reconciliado:** `9e5c522cf0b5a5a329e2998653ba30528944ec00` (2026-11-30). Este documento conserva addenda históricos; el estado vivo debe revalidarse contra el SHA remoto vigente.  
**PR:** #489, abierta / Draft / no fusionada.  
**Naturaleza:** auditoría estática y reconciliación documental. No afirma que todas las áreas del repositorio se hayan sometido a una prueba dinámica.

## 1. Cómo leer este registro

**Severidad:** CRITICAL / HIGH / MEDIUM / LOW.  
**Estado:** CONFIRMED / IMPLEMENTED_UNVERIFIED / TESTS_WRITTEN / EXTERNAL_BLOCKER / NEEDS_REVALIDATION / FOUNDER_DECISION / ACCEPTED_DEBT.

Un finding solo pasa a RESOLVED cuando:
1. la causa raíz está corregida en un SHA identificable;
2. la prueba apropiada se ejecuta y queda registrada;
3. se valida la superficie de seguridad/privacidad que corresponda;
4. la documentación y el ledger coinciden con el comportamiento;
5. si aplica, la operación/producción se observa por separado.

Una PR cerrada, un commit, una captura o un test escrito no cierran una deuda.

El archivo WHETZY_OPEN_RISKS.md conserva la historia de hallazgos. Muchos puntos fueron escritos en cortes anteriores (por ejemplo, 2026-11-02) y no deben citarse como riesgo actual sin revalidación en el SHA vigente. Este registro separa findings actuales y revalidaciones pendientes sin borrar aquella historia.

## 2. Registro actual

| ID | Severidad | Dominio | Hallazgo/evidencia | Impacto | Responsable | Dependencia | Criterio de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|
| DEBT-CI-01 | CRITICAL | CI / calidad | Run exacto del HEAD `9e5c522cf0b5a5a329e2998653ba30528944ec00`: `46365686879`; los cuatro jobs (`backend`, `frontend`, `android`, `e2e`) terminan en 1–2 s, todos con `runner_id=0`, runner vacío y `steps=[]`. No hubo checkout ni comandos. Workflow declara `ubuntu-latest` y pasos explícitos; causa raíz externa no demostrada. | No hay aceptación ejecutable de backend, frontend, Android, E2E ni migraciones. | Owner (Settings/Actions) + agente CI | GitHub Actions runner/plan/permisos | Run del SHA vigente con runner real, checkout y steps/logs; causa/mitigación documentadas. | EXTERNAL_BLOCKER |
| DEBT-DB-01 | CRITICAL | Alembic / PostgreSQL | El árbol del HEAD auditado contiene 94 archivos Alembic. El tail visible termina en `20261130_admin_failure_audit` (tras `20261130_provider_event_log`); se encontró y corrigió en esta rama una expectativa de test obsoleta que aún fijaba `20261130_job_claim_token`. La prueba de grafo, `alembic heads`, upgrade/downgrade/re-upgrade, DB fresh y estado PostgreSQL siguen sin ejecutarse. | No se puede afirmar que una base nueva o existente migre con seguridad ni que PostgreSQL desplegado coincida con la rama. | Agente backend + revisor independiente | Runner con PostgreSQL desechable y dump/entorno autorizados | Fresh install; upgrade desde cada ruta soportada; downgrade protector; re-upgrade; un único head; FK/índices/datos; alembic_version; evidencia exacta y sin tocar producción. | TESTS_WRITTEN / EXTERNAL_BLOCKER |
| DEBT-DB-02 | HIGH | Documentación de esquema | Runbook, test AST y ScriptDirectory deben coincidir con el tail actual: `20261130_job_claim_token` → `20261130_provider_event_log` → `20261130_admin_failure_audit`; inventario observado: 94 archivos. Esta PR actualiza la expectativa fuente, pero hasta ejecutar Alembic no demuestra el grafo cargado ni el estado de PostgreSQL. | Próximos agentes podrían seguir una cadena desactualizada o confundir el grafo fuente con el esquema aplicado. | Agente documentación | Verificación de HEAD y migraciones | Mantener la punta fuente `20261130_admin_failure_audit`; ejecutar grafo y migraciones en PostgreSQL desechable; verificar `alembic_version` solo en un entorno autorizado, nunca inferirlo desde el código. | IMPLEMENTED_UNVERIFIED — referencia documental reconciliada; runtime pendiente |
| DEBT-ADAPT-01 | HIGH | Placement / CAT | El replay verifica la selección contra el pool congelado por banda, parámetros, política y semilla; no demuestra que la consulta viva original incluyera todos los candidatos elegibles. | No-reproducibilidad de la consulta o pool incompleto podría pasar inadvertida aunque el replay sea internamente consistente. | Agente motor académico | Contrato de elegibilidad y consulta histórica | Congelar criterios de consulta/estado de elegibilidad o demostrar y probar el pool completo; mantener explícita la limitación actual. | IMPLEMENTED_UNVERIFIED / LIMITATION_KNOWN |
| DEBT-ADAPT-02 | HIGH | BKT / calibración | Existe pipeline dry-run-first y provenance, pero la promoción de parámetros calibrados requiere muestra real elegible y asistencia server-owned completa; no se ha demostrado una calibración productiva de alumnos reales. | Riesgo de promocionar parámetros sintéticos/legacy o inferir ausencia de ayuda por falta de telemetría. | Agente científico + Owner para cohorte | H.10 y eventos elegibles reales | Muestra, usuarios, split por usuario, digest, mejora holdout, provenance, criterios de promoción y revisión independiente; sin datos fabricados. | EXTERNAL_BLOCKER / TESTS_WRITTEN |
| DEBT-ADAPT-03 | HIGH | Evidence / auditoría académica | Los caminos Quiz, duelo, test-out y Placement tienen snapshots/ledgers distintos; hay límites históricos y de exhaustividad documentados. Las pruebas nuevas de replay/export/purge siguen sin ejecución. | Un consumidor secundario podría interpretar evidencia mutable, aproximada o incompleta como evidencia exacta. | Agente motor + revisor académico | CI y PostgreSQL | Inventario de escritores/consumidores cerrado; replay exacto/approximate/unknown etiquetado; export/purge con ledger no vacío; pruebas ejecutadas. | IMPLEMENTED_UNVERIFIED |
| DEBT-PRIV-01 | HIGH | Privacidad / auditoría admin | `admin_action_log` conserva eventos exitosos; `admin_action_failures` añade persistencia independiente para excepciones y HTTP 5xx en rutas `/admin/*`, con retención técnica de 90 días. No cubre rechazos 4xx ni todos los fallos externos. El TTL del evento mínimo y su base jurídica siguen pendientes de Owner/revisión legal. | Retención contextual potencialmente personal; trazabilidad incompleta de fallos administrativos. | Owner + responsable legal/privacidad + agente backend | Decisión de retención y modelo de fallo | Aprobar plazo/acceso/base jurídica; definir modelo de intentos fallidos; probar export/purge y retención en SQLite/PostgreSQL. | FOUNDER_DECISION / IMPLEMENTED_UNVERIFIED |
| DEBT-PAY-01 | CRITICAL | Pagos / entitlements | La rama contiene trabajo reciente de webhooks, idempotencia, reconciliación y controles comerciales. No hay suite real de sandbox/concurrencia/replay ni validación PostgreSQL asociada al SHA actual. | Cobro duplicado, entitlement prematuro, refund/revoke incorrecto o ledger desalineado. | Agente backend/finanzas + revisor independiente | Runner, sandbox y Owner para credenciales | Webhook firmado, eventos repetidos/concurrentes, pagos fallidos, refund/revoke, replay, ledger y reconciliación probados en sandbox sin dinero real. | IMPLEMENTED_UNVERIFIED / EXTERNAL_BLOCKER |
| DEBT-SEC-01 | CRITICAL | Seguridad / autorización | Hay matrices, autenticación, 2FA Owner, rate limiting, firma admin y tests. La revisión de esta oleada fue estática; no demuestra que todos los endpoints/consumidores estén protegidos en runtime. | Acceso cruzado, abuso de endpoints, exposición de PII o mutación privilegiada. | Agente seguridad + revisor distinto al implementador | CI, entorno aislado y pruebas adversarias | Enumeración de endpoints, matriz de roles, bypass de UI, CSRF/XSS/SQLi, rate limit, cookies/sesiones y prueba de aislamiento de datos; logs y resultado. | NEEDS_REVALIDATION |
| DEBT-UX-01 | HIGH | UX / accesibilidad | Existen design tokens, pruebas axe y regresión visual documentada. No se ha demostrado cobertura de todas las rutas/estados ni auditoría manual WCAG 2.2 AA en el SHA actual. | Controles inaccesibles, navegación imposible, defectos de lectura/contraste/foco y frustración en móvil. | Agente frontend + especialista a11y | Runner; H.9/dispositivo para parte manual | Matriz de rutas × estados × ES/EN × viewport; axe; teclado; lector de pantalla; zoom/reflow; reduced motion; defectos registrados por severidad. | NEEDS_REVALIDATION |
| DEBT-UX-02 | HIGH | Investigación de usuarios | No se encontraron resultados de usability research real en esta auditoría. H.10 (cohorte beta ≥30) sigue siendo una dependencia humana. | No sabemos si las tareas son intuitivas o dónde abandonan usuarios reales. | Owner + responsable de beta | H.10, consentimiento y privacidad | Sesiones reales consentidas, tareas, completion/time/error/confusion, feedback anonimizado y análisis con limitaciones. No simular usuarios. | EXTERNAL_BLOCKER |
| DEBT-PERF-01 | HIGH | Rendimiento / SLO | Hay mediciones históricas de Lighthouse, pero no un baseline actual por release candidate que cubra API, quiz, tutor, DB, carga y dispositivos. | Optimizaciones a ciegas y saturación no detectada. | Agente performance/ops | Runner/preview y tráfico de prueba controlado | p50/p95/p99, LCP/INP/CLS, dispositivo/red, concurrencia, memoria/CPU/DB pool, saturación y umbrales aprobados por Owner. | NEEDS_REVALIDATION |
| DEBT-OPS-01 | HIGH | Background jobs / resiliencia | El worker reclama un job por vez con UUID de ownership, heartbeat en sesión DB independiente, lease de 120 s, timeout de handler (900 s por defecto y configurable por tipo) y fencing por token. El loop ejecuta `recover_expired_job_leases`, que marca claims vencidos como `failed/outcome_unknown` y nunca los reencola automáticamente; los tipos legacy/unknown fallan cerrados. No hay productor interno aprobado para filas Job ni política persistente de retry/dead-letter/alertas. | Los side effects externos de resultado incierto requieren reconciliación; las filas legacy running sin token no se recuperan automáticamente. | Agente backend/ops + revisor independiente | Runner, PostgreSQL, contratos por job y decisión del Owner para nuevos productores | Ejecutar pruebas de heartbeat, fencing, expiración, caída/reinicio, cancelación y PostgreSQL SKIP LOCKED; definir idempotencia/reconciliación antes de retries; diseñar DLQ/alertas y productores solo con contrato aprobado. | IMPLEMENTED_UNVERIFIED — lease/heartbeat/timeout y cierre seguro por expiración implementados; tests escritos/no ejecutados; retry/DLQ/productores pendientes |
| DEBT-API-01 | HIGH | Cliente / timeouts | PR #489 limita la API común (30 s default, 45 s tutor, 60 s export), flags (8 s), Web Push API (8 s lectura/12 s mutación), browser Push (12 s y permiso 60 s), newsletter (12 s), analytics (1,5 s best-effort) y health status (5 s). El timer cubre body JSON; AbortError por deadline se propaga en helper, refresh, request y login. Quiz no encola offline ante timeout; newsletter muestra estado uncertain; push conserva la suscripción local si DELETE no se confirma. | Si el resultado de una mutación se desconoce, el usuario podría duplicar una operación o creer que se guardó; un DELETE no confirmado podría dejar una suscripción remota activa. | Agente frontend + revisor backend | Vitest/typecheck/E2E en runner | Ejecutar tests de fetch/body colgado, body no-2xx, refresh colgado, newsletter, flags, push y health; comprobar outcome unknown, no retry automático, estados UI recuperables, cancelación caller, 204/no-JSON y semántica DELETE. Extender auditoría a nuevas rutas que se añadan. | IMPLEMENTED / TESTS_WRITTEN — ejecución pendiente |
| DEBT-CONTENT-01 | HIGH | Contenido / currículo | Hay checkers estructurales, inventario de fuentes, auditoría de profundidad y cobertura por skill; no sustituyen revisión de precisión técnica, answer key, equivalencia pedagógica y licencia por lote. | Una pregunta incorrecta o una licencia incompatible daña aprendizaje y confianza. | Editor académico + revisor legal para licencias | Muestras representativas y revisión humana | Revisión por track/skill con muestreo documentado, defectos, fuentes, equivalencia ES/EN y corrección de answer keys; conservar práctica vs simulacro. | NEEDS_REVALIDATION |
| DEBT-DEP-01 | MEDIUM | Dependencias / supply chain | La presencia de lockfiles y workflow no demuestra que los audits de dependencias hayan corrido en el SHA actual ni que SBOM/licencias/CVEs estén al día. | Vulnerabilidades o dependencia sin mantenimiento/licencia compatible. | Agente supply-chain | Runner con pip/npm audit y SBOM tooling aprobado | pip-audit/npm audit, SBOM, licencia, versión, actividad, CVE, riesgo de proveedor, coste y salida; excepciones justificadas y fechadas. | EXTERNAL_BLOCKER |
| DEBT-WI-01 | MEDIUM | Boundary interrepositorio | El plan de implementación ya define WI como institución separada/read-only/aggregate. La verificación conjunta de desconexión, permisos y recuperación no se ejecutó aquí. | Acoplamiento accidental o filtración de datos/secretos entre sistemas. | Responsables de ambos repos (separados) | Acceso/permiso y contrato read-only | Whetzy construye y opera sin WI; integración solo con agregados autorizados, sin runtime import, DB shared ni secrets; probar desconexión. | POLICY_DOCUMENTED / NEEDS_REVALIDATION |
| DEBT-BRANCH-01 | MEDIUM | Gobierno Git | El inventario paginado devolvió 373 ramas. #489 es la única PR abierta detectada. Hay ramas históricas y snapshots; dos hotfix branches Alembic son antiguas y su cambio de migration/test ya está en master. El backup #489 conserva una snapshot previa de 87 archivos. | Fusionar por nombre o borrar ramas puede duplicar cambios o perder salvaguardas. | Owner + agente Git hygiene | Reconciliación SHA/base y revisión de autor | Mantener ramas intactas; identificar commits exclusivos por rama y dueño; documentar decisión conservar/archivar/merge; eliminar solo con autorización expresa. | CONFIRMED — sin acciones destructivas |
| DEBT-GIT-02 | HIGH | Gobierno / protección de rama | El objeto remoto de `master` informa `protected=false`. La lectura del endpoint de protección está restringida a la integración; el endpoint de rulesets responde `403` indicando que el plan debe actualizarse o el repositorio hacerse público. No se verificó un mecanismo alternativo de enforcement. | `master` puede recibir pushes directos sin reglas de aprobación/checks; una rama feature protegida por PR no basta para evitar un cambio accidental directo. | Owner | Decisión de plan y seguridad GitHub | Habilitar branch protection/ruleset con PR review, no self-approval, required checks reales y bloqueo de force-push/deletion; si el plan no lo permite en privado, decidir upgrade o flujo alternativo aprobado. | EXTERNAL_BLOCKER |
| DEBT-DOC-01 | HIGH | Documentación / verdad única | El ledger tenía una punta Alembic obsoleta; riesgos históricos contienen estados de distintos cortes; el scorecard no tiene una media global válida. | Agentes pueden interpretar hechos históricos como estado actual o fabricar porcentajes. | Agente documentación + owner de área | SHA exacto y checkers | Fechas y SHA en cada snapshot; ADR/ledger/código alineados; riesgos antiguos con estado por revalidar; sin score global promedio. | CONFIRMED — reconciliación documental en curso |

## 3. Hallazgos de ramas y preservación

Consulta de GitHub al corte:
- PR abierta detectada: #489; rama feat/whetzy-clean-transform-2026-11-28.
- Inventario de ramas paginado: 373 nombres.
- s1-hotfix-alembic-double-head (SHA 3fe31d35bff422a3ee28bd5be2d560b1c82ed12f) y claude/fix-alembic-heads (SHA 5ea52b0472b6eb0b0cae86ef6aa379a3852b21e9) conservan un commit histórico sobre la corrección de 20261010_tutor_tokens. La revisión de la migración y del test relevante muestra que la relación padre actual ya es 20261010_oauth_pkce en master; no se justifica cherry-pick automático.
- claude/youthful-allen-i8k7zb-hotfix-alembic (SHA 6e03355b53586f3eb572b83e787bf9c38ba582c6) está detrás y no aporta commits exclusivos frente a master.
- backup/whetzy-489-before-content-import-2026-11-28 (SHA c95eeaa8e527390952267249eab5480bf77b309e) mantiene una snapshot de 163 commits / 87 archivos según compare con master. No se fusiona ni borra; sirve como referencia de recuperación hasta que Owner decida lo contrario.

El inventario de nombres no equivale a auditoría diff-by-diff de las 373 ramas. Los commits exclusivos restantes deben priorizarse por relevancia/recencia y por si existe PR; no se borra ni fusiona ningún branch desde este registro.

## 4. Prioridad de cierre

**P0 — antes de cualquier release:** DEBT-CI-01, DB-01, PAY-01, SEC-01 y todas las vulnerabilidades críticas confirmadas que aparezcan en una revalidación actual.

**P1 — calidad central del producto:** API-01, ADAPT-01/02/03, PRIV-01, OPS-01, CONTENT-01 y UX-01.

**P2 — validación de producto y escala:** UX-02, PERF-01, DEP-01, WI-01, BRANCH-01 y DOC-01.

La prioridad no autoriza a saltarse dependencies, H.10/H.9, decisiones del Owner o controles legales.

## 5. Regla de actualización

Al cerrar un finding, conservar la fila y añadir evidencia: SHA, test/comando, ambiente, resultado, limitaciones, revisor y despliegue. No borrar su historia. Si el mismo defecto vuelve, marcar regresión y enlazar su causa anterior.


## Addendum de evidencia — 2026-11-29

- `DEBT-API-01`: se cerró un defecto adicional del wrapper `fetchJsonWithTimeout()`: el parseo JSON ya no convierte un AbortError provocado por deadline en body vacío. El test de body bloqueado está escrito; no ejecutado. Estado: IMPLEMENTED / TESTS_WRITTEN, no VERIFIED.
- `DEBT-OPS-01`: los tipos legacy y desconocidos fallan cerrados. El worker ya incorpora UUID de ownership, heartbeat/lease, timeout y expiración fail-closed a `failed/outcome_unknown`; tests escritos/no ejecutados. Retry persistente, dead-letter, alertas, productores aprobados y reconciliación de side effects siguen abiertos.
- CI del SHA `32aec4556cf6d2cbffa9ab53849ca1514d399881`: run `46270465241`, cuatro jobs en failure sin steps/logs; no se ejecutó código. Los commits posteriores necesitan evidencia de CI asociada a sus SHA.
- Evidencia detallada y criterios de aceptación: `docs/CONTINUITY_2026-11-29_API_WORKER.md`.


### Actualización de DEBT-API-01 — propagación de abort

La revisión de todos los caminos `response.json()` amplió la corrección: fetchJsonWithTimeout, refresh, respuesta no-2xx y login propagan aborts al wrapper. Se añadieron pruebas para body JSON bloqueado, body no-2xx y refresh 200 bloqueado. Estado: IMPLEMENTED / TESTS_WRITTEN; no ejecutar suites sin runner. No cambia la clasificación global de la deuda ni el gate de release.

### Addendum de UX/timeout — rutas HTTP no estándar y baja Push (2026-11-29)

El cliente compartido no es el único consumidor de red. PR #489 incorpora deadlines explícitos a flags, push, newsletter, analytics de campaña y health status. Newsletter presenta un estado uncertain después de timeout para no pedir un segundo POST a ciegas. El helper deja que AbortError de lectura JSON llegue al wrapper de deadline; JSON vacío/no-JSON sin cancelación sigue siendo tolerado.

En Perfil, la secuencia de baja push ahora es: confirmar eliminación remota/local de la suscripción → actualizar preferencia remota → reflejar el nuevo estado. Si DELETE falla, la preferencia sigue activa y el toggle muestra error, dejando reintento en lugar de ocultar una suscripción posiblemente activa.

Pruebas escritas:
- hooks.useExperiment.test.tsx — flags timeout;
- statusPage.checkHealth.test.ts — health timeout;
- landing.newsletter.test.tsx — incertidumbre y ausencia de reenvío;
- hooks.usePushNotifications.test.tsx — VAPID timeout y DELETE fallido sin limpiar local;
- profileScreen.pushPreferences.test.tsx — secuencia segura y fallo de DELETE.
No ejecutadas. El gate DEBT-API-01 sigue abierto hasta Vitest, typecheck, E2E y revisión de mutaciones server-side.


### Addendum DEBT-OPS-01 — shutdown seguro

Se redujo el claim batch por defecto a 1 y el camino de cancelación intenta convertir el job actual a `failed` con outcome desconocido, sin requeue. Test de cancelación escrito/no ejecutado. Quedan leases/heartbeat/fencing, stale-running triage, retry por handler, dead-letter y pruebas Postgres con crash/restart. El estado permanece PARCIAL; no cerrar la deuda.


### Addendum DEBT-OPS-01 — cancelación durante claim

Se cubre también la ventana anterior al handler: ante cancelación/fallo del commit de claim, se hace rollback y se intenta restaurar a `queued` las filas no iniciadas. Test escrito/no ejecutado. La rama de cancelación durante el handler sigue marcando outcome desconocido y requiere reconciliación. No hay lease heartbeat ni recuperación automática de jobs stale.


### Addendum DEBT-OPS-01 — protección frente a sucesor de claim

La liberación de una reclamación interrumpida ahora está condicionada a IDs + `status=running` + timestamp exacto del claim; no pisa una reclamación sucesora. Tests para liberación normal y carrera con sucesor escritos/no ejecutados. Sigue sin haber token de fencing persistente, lease heartbeat, dead-letter ni recuperación automática segura.


### Addendum DEBT-OPS-01 — ownership UUID persistido

Se añadió `jobs.claim_token UUID NULL` mediante `20261130_job_claim_token`. El worker compara este UUID junto a ID y estado para liberar claims o cerrar jobs; el downgrade bloquea la pérdida de tokens no nulos. Se añadió test de carrera con claim sucesor y tests de COMMIT terminal ambiguo. Estado: IMPLEMENTED / TESTS_WRITTEN / MIGRATION_WRITTEN, no TESTED ni VERIFIED.

Continúa abierta la deuda: leases/heartbeat, stale-running triage/recuperación controlada, retries persistentes solo con idempotencia, dead-letter, alertas, y tratamiento manual de filas legacy `running` sin token. No se debe declarar resiliencia completa por disponer del UUID.


### Addendum DEBT-OPS-01 — filas legacy sin token

Las filas `running` heredadas con `claim_token IS NULL` no se auto-recuperan. El Runbook incluye consulta SELECT de triage sin datos de usuario/payload. El intervalo de 15 min es solo filtro de inspección, no timeout. Requeue/retorno a queued requiere reconciliar previamente side effects externos y decisión operativa; no está automatizado.


### Addendum DEBT-OPS-01 — redacción de errores

Los paths de handler, commit ambiguo y worker loop ya no persisten ni registran `str(exc)`; usan códigos de outcome y tipo de excepción. Test de que el mensaje de proveedor no entra en `Job.error` ni log añadido; ejecución pendiente. Mantener revisión de redacción para nuevos handlers/worker logs.


### Addendum DEBT-OPS-01 — reconciliación de lease y heartbeat (2026-11-29)

La lectura del código de `job_worker.py` confirma que el worker ejecuta `recover_expired_job_leases()` en cada ciclo, renueva leases con una sesión DB independiente y cancela el handler cuando pierde ownership. La expiración se cierra como `failed/outcome_unknown`; no es un retry automático ni garantiza la reconciliación del side effect externo. El estado de la fila se mantiene `IMPLEMENTED_UNVERIFIED` hasta ejecutar las pruebas de concurrencia/crash y PostgreSQL en un runner real. La deuda restante es retry idempotente, dead-letter, alertas, productores con contrato y reconciliación operativa.


### Addendum — code review continuation (2026-11-29)

- **Fixed:** `POST /exams/mock/{attempt_id}/submit` referenced `engine_transitions`, which is not defined in that endpoint. The NameError prevented the mock result from being persisted. Removed the unrelated test-out ledger write; strengthened `test_unanswered_questions_count_as_incorrect` to assert that a standard mock submission persists and leaves the private engine ledger empty.
- **Fixed:** learning-credit calculation accepted any passed test-out report, including `legacy_unverifiable` attempts whose grading snapshot is absent/corrupt and whose mastery transition is deliberately not applied. Skipped-skill rewards now require both `evidence_eligible == true` and `snapshot_status == frozen_v1`; regression fixture proves a legacy pass does not earn those credits.
- **Verification status:** regression tests are committed but not executed. CI run `46298647276` on HEAD `83d717452da25018d64e04cbee048f17888f403b` again ended with all four jobs failing before any steps; the connector exposes no runner, steps, or logs. This is not a test failure and not a PASS.
- **Remaining:** execute backend pytest/Ruff/mypy, frontend npm CI, E2E, Android, and fresh PostgreSQL upgrade/downgrade/re-upgrade on a functioning runner; inspect the resulting failures and correct them. No production migration or release is authorized by this audit.

- **Fixed:** the test-out endpoint computed private BKT/Elo/FSRS transition records but did not persist them to `MockExamAttempt.engine_transition_ledger`. The stray write had been placed in the unrelated mock-submit endpoint, where it referenced an undefined variable. The write now occurs in `submit_track_exam`; the existing integration test `test_passed_test_out_routes_frozen_evidence_to_original_skill_after_reassignment` verifies ledger length and deterministic replay for every item.

- **Fixed:** ADR-98 hides the practice-bank size from Free, but the first UI pass also hid certification mock format (question count and duration). A shared `catalogMetaVisible` contract now preserves the certification exam format while keeping bank counts private; `TrackRead.total_questions` is correctly nullable, while `PlacementResult.total_questions` remains a numeric sitting count. A frontend regression covers Free certification vs. learning-track metadata.


## 38. Revalidación de auditoría administrativa y worker — 2026-11-29

### DEBT-PRIV-01 — registro de intentos fallidos

Revisión directa de `backend/app/services/admin_log.py`, `backend/app/models/admin.py`, `backend/app/api/v1/endpoints/admin.py` y `backend/tests/test_admin_audit_coverage.py`:

- `AdminActionLog` ya dispone de `result` (default `success`) y `request_id`; el request ID se obtiene del contexto validado de `RequestIDMiddleware` en el INSERT. No corresponde añadir columnas duplicadas.
- `admin_log.record()` crea la fila en la sesión/transaction que proporciona el endpoint y no hace commit. Esto mantiene atomicidad entre mutación confirmada y su auditoría.
- La cobertura AST comprueba que las rutas admin mutables llegan a `admin_log.record` o `AdminActionLog`, pero no demuestra auditoría de intentos que terminan en excepción antes del INSERT ni de transacciones revertidas.
- No se añadió un `except` genérico que intente escribir el fallo en la misma sesión: tras rollback puede no haber actor/contexto fiable y esa fila volvería a perderse. Tampoco se abrió una segunda sesión sin resolver primero el contrato de identidad, clasificación de resultado, sanitización de error, correlación y aislamiento de commit.

**Decisión:** conservar el comportamiento actual de atomicidad para acciones exitosas y mantener explícita la brecha de intentos fallidos. Para cerrarla hace falta un servicio de auditoría independiente con sesión/fábrica dedicada, actor autenticado resuelto antes de la acción, códigos de resultado allowlisted, payload/error estrictamente redactado, request_id validado y pruebas de rollback/commit-failure; la escritura de auditoría no debe convertir una acción fallida en exitosa ni ocultar la excepción original. Requiere revisión de privacidad y pruebas PostgreSQL. Estado: FOUNDER_DECISION / IMPLEMENTED_UNVERIFIED; no resuelto.

### DEBT-OPS-01 — cola de trabajos

Revisión directa de `backend/app/services/job_worker.py` y del arranque en `backend/app/main.py`:

- El worker reclama un solo job con `FOR UPDATE SKIP LOCKED`, token UUID, lease de 120 s y heartbeat con sesión DB separada cada 30 s; los handlers tienen timeout positivo validado (900 s por defecto).
- La expiración se registra como `failed/outcome_unknown`; no se reencola automáticamente un trabajo cuyo efecto externo pudo haberse producido. El fencing impide que un worker antiguo confirme el estado terminal tras perder ownership.
- `send_email`, `export_csv`, `dkt_retrain`, `reactivation_check` y tipos desconocidos se rechazan explícitamente. No hay productor interno aprobado ni contrato durable para esos tipos; no deben activarse por quitar el fail-closed.
- El loop se inicia en el lifespan de FastAPI. No se encontró evidencia de un productor autorizado para estas filas ni de una política completa de retry/DLQ/alertas.

**Decisión:** mantener handlers no soportados deshabilitados y no habilitar retries, DLQ o productores por defecto. Antes de activar cualquier tipo: definir productor, esquema/versionado de payload, autorización, idempotency key, límites, reconciliación de side effects, política de retry/DLQ y alertas; ejecutar pruebas de caída/lease/fencing/concurrencia en PostgreSQL desechable. Estado: IMPLEMENTED_UNVERIFIED para lease/fencing/fail-closed; retry/DLQ/productores siguen pendientes.

### Evidencia y límites de esta revalidación

- Auditoría estática de los archivos anteriores; no se ejecutó pytest, PostgreSQL, CI ni pruebas de recuperación en runtime.
- No se modificaron workers, handlers, productores, wallets, pagos ni integraciones externas.
- No se declara resuelto DEBT-PRIV-01 ni DEBT-OPS-01. No se cambia el estado NO-GO de Track30.

#### Precisión adicional: `run_payouts` no es un handler deshabilitado

La relectura de `job_worker.py` y `periodic.py` confirma una excepción importante que debe quedar explícita: `run_payouts` sí está registrado (timeout 120 s) y llama a `process_monthly_payouts`. Ese servicio, únicamente en día UTC 15, cambia filas `InstructorPayout` de `pending` a `processing` cuando alcanzan el mínimo de 50 EUR; no transfiere fondos ni invoca un proveedor de pagos. La misma función también se ejecuta desde `periodic_jobs_loop`; el filtro por `status == pending` y el bloqueo `FOR UPDATE SKIP LOCKED` evitan que la segunda ejecución procese las mismas filas. Esto es una mutación interna de preparación/liquidación, no una transferencia bancaria. Debe mantenerse así: el pago real sigue siendo una acción manual del Owner. El worker no debe describirse como totalmente inactivo ni como un motor de pagos automatizado.


## 39. Revisión auth transaccional — recuperación y verificación de correo — 2026-11-29

### Cambios incorporados en la rama de trabajo

- /auth/forgot-password ahora invalida todos los enlaces anteriores no usados antes de emitir uno nuevo. El bloqueo de la fila users serializa peticiones concurrentes por cuenta en PostgreSQL.
- /auth/reset-password bloquea la cuenta, reclama el token mediante UPDATE condicional (used=false y expires_at > now), invalida los enlaces hermanos y cambia contraseña/jwt_version en la misma transacción. Un token que expire mientras espera el bloqueo ya no puede usarse.
- /auth/register rechaza en producción la creación de una cuenta cuando el proveedor efectivo de correo es el fallback log; devuelve 503 antes de persistir al usuario. Evita cuentas no verificables por una configuración de correo ausente.
- La emisión de enlaces de verificación comparte el bloqueo por usuario con el endpoint de verificación. Verificar reclama el token mediante UPDATE condicional y fecha de expiración; la primera verificación consume todos los enlaces hermanos para impedir que sigan vivos.
- Se añadieron regresiones de integración para invalidación/replay de reset, invalidación de enlaces de verificación y registro sin correo configurado.

**Estado:** IMPLEMENTED_UNVERIFIED. Código y tests están en la rama, pero no se ha ejecutado pytest ni validado concurrencia real en PostgreSQL. Requiere CI ejecutable, pytest y una prueba multi-conexión PostgreSQL de reset/resend/verify. No declarar PASS hasta obtener esa evidencia.

## 40. DEBT-PAY-02 — cancelaciones externas no reconciliables tras fallo

La relectura de account_deletion.py, paddle_billing.py, webhooks.py y GDPRRequest encontró una brecha de alto impacto:

- Al solicitar el borrado, la cuenta se desactiva y se confirma la transacción local; después se llama a cancel_subscription para Paddle.
- El resultado False (sin API key, error HTTP o fallo de red) no altera la respuesta del borrado ni deja una fila de reconciliación durable. La cancelación puede no haberse producido.
- Tras 30 días, _purge_user elimina paddle_subscription_id y subscription_provider del usuario. GDPRRequest conserva estado/fecha, pero no el ID externo ni el resultado de cancelación. Se pierde así la referencia local necesaria para localizar la suscripción fallida.
- En reembolsos, el evento Paddle se confirma antes de solicitar la cancelación inmediata del plan; si la llamada posterior falla, el evento ya queda consumido y el webhook duplicado no vuelve a solicitarla. Hoy solo queda una alerta en logs para actuación manual.
- Hay una segunda brecha en sentido inverso: restore_if_pending cancela la solicitud GDPR y reactiva la cuenta local, pero no revierte una cancelación futura que el borrado hubiera programado en Paddle. La cuenta puede recuperarse y aun así perder la renovación al final del periodo. Si Paddle ya pasó la fecha y el estado cambió a canceled, su API no permite reinstaurar esa suscripción.

**Decisión de seguridad/negocio:** no bloquear ni retrasar el derecho de borrado por indisponibilidad de Paddle; tampoco activar retries financieros opacos o una transferencia automática. Antes de release, diseñar una outbox/reconciliation record separada de la identidad educativa del alumno, con referencia externa mínima, estados explícitos (pending/attempted/succeeded/manual_review), timestamps, error allowlisted y audit trail sin credenciales ni datos de pago sensibles. El Owner debe tener una vista de cancelaciones pendientes y capacidad manual de reconciliación. Para reintentos automáticos se requiere contrato explícito de idempotencia, límites/backoff, seguridad de credenciales, alertas y pruebas sandbox. Definir plazo legal de retención de la referencia externa antes de purgarla.

**Impacto:** P0 antes de facturar usuarios en producción. La cancelación de suscripción no está demostrada cuando falla el proveedor; la purga actual puede borrar el identificador de seguimiento. No resolver cambiando silenciosamente la respuesta del endpoint ni preservando todos los datos indefinidamente.

**Estado:** OPEN / FOUNDER_DECISION. No se ha implementado la outbox. No se han usado credenciales reales, no se han llamado APIs financieras externas y no se ha ejecutado ninguna operación de pago.

## 41. Contrato de checkout Stripe — validación de precio y consentimiento — 2026-11-29

- El endpoint /billing/checkout ya no admite iniciar checkout sin eu_withdrawal_waiver=true. La ruta devuelve 422 antes de tocar Stripe.
- stripe_service.create_checkout_session verifica que price_id pertenezca a _price_map(), construido exclusivamente con STRIPE_PRICE_PLUS, STRIPE_PRICE_PRO y STRIPE_PRICE_CREATOR configurados por el Owner. Un ID arbitrario del cliente se rechaza antes de Customer.create o Checkout.Session.create.
- El endpoint traduce el rechazo del catálogo a 422. Stripe no se ha activado; no se usaron claves reales ni se contactó con el proveedor.
- Se añadió backend/tests/test_billing_contracts.py con regresiones para falta de consentimiento, ID arbitrario (ninguna llamada al proveedor) y uso del único precio configurado.

**Estado:** IMPLEMENTED_UNVERIFIED. Tests añadidos, aún no ejecutados en CI ni localmente. La ruta Stripe es un raíl legado; la allowlist impide IDs arbitrarios si se configura, pero no sustituye sandbox, idempotencia de webhook ni conciliación financiera antes de habilitarlo.
 
## 42. Webhook Paddle — envelope obligatorio para idempotencia — 2026-11-29

- El receptor ahora rechaza antes de aplicar efectos cualquier envelope firmado sin event_id válido, event_type válido o occurred_at parseable. También valida el límite de longitud de event_id/event_type/entity_id para no dejar eventos imposibles de persistir en las columnas del ledger.
- Antes, event_id vacío saltaba silenciosamente la tabla PaddleEvent y ejecutaba el handler sin deduplicación. Para eventos de suscripción también quedaba deshabilitada la protección de orden al no tener occurred_at.
- Se añadieron cinco regresiones de integración: event_id ausente/vacío, event_type ausente y occurred_at ausente/ilegible; verifican 400 y ausencia de modificación del plan o inserción del evento.
- Los eventos bien formados siguen usando el ledger transaccional y su clave de evento. No se han ejecutado pagos ni APIs externas.

**Estado:** IMPLEMENTED_UNVERIFIED. Tests no ejecutados; requiere pytest y PostgreSQL real para validar el claim concurrente/unique-key y el orden de suscripción.

 
## 43. DEBT-PAY-03 — restauración de cuenta no reconcilia la cancelación Paddle

La función restore_if_pending actualiza la solicitud GDPR a cancelled y sincroniza users.is_active, pero no hace ninguna operación sobre Paddle. Sin embargo, request_deletion solicita cancelar la suscripción al final del periodo mediante POST /subscriptions/{id}/cancel.

La documentación oficial vigente de Paddle confirma dos reglas relevantes:
- Para quitar una cancelación programada antes de que surta efecto, se envía PATCH /subscriptions/{subscription_id} con scheduled_change: null.
- Una suscripción cuyo estado ya pasó a canceled no se puede reinstaurar; el cliente debe crear una suscripción nueva.

Fuentes técnicas de referencia:
- https://developer.paddle.com/build/subscriptions/cancel-subscriptions/
- https://developer.paddle.com/api-reference/subscriptions/cancel-subscription/
- https://developer.paddle.com/api-reference/subscriptions/update-subscription/

**Por qué no se añade un PATCH automático todavía:** la cuenta puede haber tenido una cancelación futura solicitada por el propio cliente antes de pedir el borrado. Quitar cualquier scheduled_change.action=cancel podría deshacer una decisión de facturación previa. Falta persistir, al solicitar el borrado, si Whetzy creó una nueva cancelación o si ya existía una cancelación previa, y cuál era su ID externo exacto. También hay que resolver la carrera con un webhook que convierta la suscripción en canceled mientras se intenta restaurar.

**Diseño requerido antes de release:** registrar de forma durable el origen de la cancelación y el subscription_id mínimo; al restaurar, solo eliminar la cancelación programada por Whetzy si sigue siendo reversible; si ya está canceled, informar al usuario y ofrecer una nueva compra, nunca fingir que el plan fue restaurado. Las cancelaciones fallidas o no reconciliables deben quedar en la misma cola Owner/manual-review de DEBT-PAY-02. La referencia externa necesita una política de retención separada de los datos educativos.

**Impacto:** P0 antes de declarar fiable el ciclo de borrar/restaurar una cuenta con Paddle. La gracia de 30 días restaura el acceso a Whetzy, pero hoy no garantiza restaurar la renovación de la suscripción.

**Estado:** OPEN / FOUNDER_DECISION. No se han enviado PATCH/POST a Paddle, no se han usado credenciales reales y no se ha cambiado ningún estado de suscripción.

 
## 44. Ciclo GDPR — serialización de baja, restauración y purga — 2026-11-29

### Contrato aplicado en la rama

- Todas las escrituras de ciclo de vida adquieren primero el bloqueo de la fila users y después el de gdpr_requests: solicitud de baja, restauración tras login, cancelación Owner y purga. Se evita el orden inverso que podía crear deadlocks y se serializan sobre el mismo usuario.
- La solicitud repetida reutiliza la fila pending y no vuelve a incrementar jwt_version, revocar sesiones ni solicitar a Paddle una segunda cancelación.
- La restauración vuelve a consultar y bloquear todas las solicitudes pending después de adquirir el bloqueo del usuario; revalida el límite de 30 días bajo bloqueo y cancela las solicitudes pendientes duplicadas en una sola transacción.
- La purga no confía en la lista inicial de candidatos: después del bloqueo reconsulta las filas pendientes, comprueba el plazo, purga una sola vez y mueve todas las filas históricas pending a completed.
- El login con contraseña comprueba el resultado de la restauración antes de emitir sesión. OAuth hace la misma comprobación después del bloqueo; si el preflight quedó obsoleto, redirige a account_inactive sin emitir cookies ni crear sesión. Si la gracia venció, la cuenta está suspendida o la purga ya ganó la carrera, no registra login exitoso ni crea sesión.
- Se añadió regresión de callback OAuth: preflight positivo simulado seguido de restauración fallida debe devolver account_inactive y crear cero sesiones.
- La cancelación administrativa usa el mismo orden de bloqueo y cancela todas las filas pendientes duplicadas.
- Se añadieron tests unitarios para jwt_version idempotente, restauración de filas duplicadas, cancelación Owner de filas duplicadas y bloqueo de sesión después de vencer la gracia. Se añadió test file PostgreSQL opcional con conexiones independientes para doble solicitud y carrera restore/purge.

**Estado:** IMPLEMENTED_UNVERIFIED. Las pruebas nuevas no han sido ejecutadas. El test PostgreSQL solo corre con WHETZY_PG_TEST_URL apuntando a una base desechable ya migrada; SQLite no demuestra FOR UPDATE. Antes de liberar se debe ejecutar pytest completo y las dos carreras en PostgreSQL. No se declaran resueltos los DEBT-PAY-02/03 de Paddle.

 
## 45. Ledger mínimo Stripe / RevenueCat y conflictos manual_review de Paddle — deduplicación, orden y privacidad — 2026-11-29

### Implementación en la rama

- Nueva tabla `billing_provider_events`, con restricción única `(provider, event_id)`; índice para consultar el último evento por proveedor/cuenta y `occurred_at`.
- Solo guarda `provider`, `event_id`, `event_type`, `user_id`, `entity_id`, `occurred_at`, `status` y `processed_at`. **No guarda el payload completo, correos, direcciones, datos de tarjeta ni tokens**.
- Stripe y RevenueCat validan identidad y timestamp antes de aplicar cuando sus rails están habilitados. Stripe legacy está deshabilitado por defecto por H.29 (`STRIPE_LEGACY_BILLING_ENABLED=false`); la ruta solo opera tras reautorización explícita. RevenueCat permanece inactivo hasta que existan compras en las apps. El bloqueo de `users` serializa eventos y la unicidad impide reaplicar entregas duplicadas.
- Para Paddle, el ledger común solo conserva conflictos `manual_review`; la deduplicación normal sigue residiendo en `PaddleEvent`. El mismo registro mínimo permite consultar conflictos de los tres proveedores en la bandeja Owner.
- Eventos temporalmente antiguos se registran como `ignored_stale`; avisos de una suscripción/transacción reemplazada como `ignored_old_entity`; conflictos con un rail distinto vigente o con el catálogo como `ignored_policy`.
- RevenueCat resuelve UUID de `app_user_id`, `original_app_user_id` y `aliases`; solo una compra nueva o un cambio explícito de producto pueden establecer una entidad distinta. Renovación/expiración/cancelación de una transacción anterior no revoca la actual.
- Stripe solo concede nivel a un `price_id` configurado. No reemplaza una suscripción Paddle/RevenueCat vigente y un `subscription.deleted` de un ID antiguo no cancela la suscripción actual.
- Cuando llega un evento de compra/suscripción de un rail que choca con otro rail todavía vigente, el evento queda como `manual_review` y se emite log de error en lugar de pisar el entitlement. El ledger no es aún una cola con UI/alertas ni permite reembolsar/cancelar; esa operación sigue siendo Owner/manual.
- La purga GDPR elimina los registros `billing_provider_events` del usuario. Hay regresión añadida para comprobarlo. No se retienen bodies de webhook para reconciliación; los fallos externos Paddle quedan en DEBT-PAY-02/03.

**Migración:** `20261130_provider_event_log` cuelga de la única cabeza inspeccionada `20261130_job_claim_token`; no se ha aplicado en una base PostgreSQL. El downgrade ahora se niega a borrar el ledger si contiene evidencia, y tiene tests unitarios del guard. Requiere upgrade/re-upgrade, unicidad bajo dos conexiones y downgrade seguro en DB desechable.

**Retención:** para cuentas activas, la tabla no tiene un TTL independiente implementado. En el borrado de cuenta se purga al completar la gracia operativa de 30 días. Esto describe código, no fija el plazo legal de retención. El Owner debe aprobar el TTL de los registros para cuentas activas (RET-10), el acceso administrativo y la base jurídica con asesoría.

**Estado:** IMPLEMENTED_UNVERIFIED. Tests y migración no ejecutados; Actions no ha asignado runner. No activar los rails financieros por este cambio ni asumir que resuelve reconciliación de cargos/cancelaciones.

 
## 46. DEBT-PAY-04 — conflictos de billing revisables, sin reconciliación externa ni alertas

El ledger de eventos de Stripe/RevenueCat y de conflictos Paddle conserva ahora `status=manual_review` cuando un evento llega desde otro proveedor mientras el usuario mantiene un plan vigente por un rail distinto. La protección evita que un webhook cambie el entitlement activo, pero no resuelve el cargo externo que pudiera haber ocurrido antes de que llegue la notificación.

**Implementado en la rama:**
- `GET /admin/billing/provider-events?event_status=manual_review` ofrece una bandeja paginada al Owner.
- `POST /admin/billing/provider-events/{provider_event_id}/review` exige Owner + 2FA, motivo obligatorio y deja actor/motivo/contexto mínimo en `admin_action_log`.
- El Command Center muestra la bandeja dentro de Ingresos en ES/EN. “Revisado” significa que una persona inspeccionó el evento; no significa que el cargo se haya conciliado, reembolsado o cancelado.
- Tests añadidos para Owner+2FA, Owner sin 2FA, no Owner, doble revisión, log de auditoría y recorrido E2E; ejecución todavía pendiente.

**Sigue pendiente — P0 antes de habilitar simultáneamente varios rails:**
- No hay alarma duradera, notificación, asignación, SLA ni exportable de excepciones. El Owner debe consultar la bandeja.
- No hay reconciliación real con Stripe/RevenueCat/Paddle ni botón financiero. Las acciones externas permanecen fuera del sistema y requieren autorización/idempotencia propias.
- El estado `reviewed` no permite registrar todavía el resultado externo ni verificarlo automáticamente. Diseñar resolución separada, con actor/fecha/motivo allowlisted y evidencia externa mínima.
- Crear alertas con deduplicación, escalado y SLA antes de considerarlo operativamente atendido.

**Estado:** PARTIALLY_IMPLEMENTED / OPEN. No se han ejecutado reembolsos, cancelaciones ni operaciones externas.

 
## 47. H.29 — rail Stripe legado desactivado por defecto

El código heredado de Stripe aún existe para compatibilidad y pruebas, pero la decisión vigente del titular es Web = Paddle (Merchant of Record) y compras en tiendas = Apple/Google; RevenueCat tiene código pero no está habilitado hasta publicar las apps. Stripe está descartado.

Cambios:
- Nuevo ajuste `STRIPE_LEGACY_BILLING_ENABLED: bool = False`.
- `POST /billing/checkout` y `POST /billing/webhook` devuelven 410 `stripe_legacy_billing_disabled` cuando el ajuste está en false. Las claves Stripe presentes en el entorno no activan por sí solas el rail.
- Los tests heredados habilitan explícitamente el ajuste dentro de sus fixtures; la prueba del contrato verifica que el rail cerrado rechaza checkout y webhook.
- La divulgación CCPA ya identifica Paddle como Merchant of Record para pago web y no menciona Stripe. La política publicada ES/EN mantiene Paddle como proveedor web, no RevenueCat todavía. README legal explica el estado del código heredado.

**Condición para reactivar:** decisión expresa del titular; actualización de privacy/terms/refund y subprocesadores; revisión de contratos y transferencias; credenciales segregadas de sandbox/live; pruebas de webhook/idempotencia y autorización financiera. No reactivar solo por configurar secretos.

**Estado:** IMPLEMENTED_UNVERIFIED. Tests no ejecutados; no se hizo request a Stripe ni se usaron claves reales. El default false queda explícito en Settings.

 
## 48. Webhooks Paddle — bloqueo de cuenta, identidad de suscripción y reembolsos — 2026-11-29

### Endurecimiento escrito en rama

- Los eventos `subscription.*` exigen un ID de entidad válido antes de registrarse/aplicarse.
- Resolución y bloqueo: se bloquea la fila `users` por `custom_data.user_id`; cuando falta, se intenta resolver por `paddle_subscription_id`. Los ajustes/reembolsos bloquean la cuenta por usuario, suscripción o compra de certificación antes de cualquier revocación.
- Un evento de suscripción final solo puede cancelar el ID que sigue siendo la suscripción Paddle actual del usuario. Un cancel antiguo no puede retirar una suscripción nueva.
- Una compra/actualización activa no puede reemplazar otra suscripción Paddle que siga dando acceso ni una entitlement viva de otro proveedor. El evento conflictivo se conserva en `billing_provider_events` como `manual_review` para la bandeja Owner.
- Una compra de certificación que llega después de que la cuenta se haya desactivado por borrado GDPR se registra como `manual_review`; no se concede el certificado a una identidad inactiva.
- Reembolso completo: solo revoca el entitlement Paddle cuando el `subscription_id` reembolsado sigue siendo el ID y proveedor Paddle actuales. Un reembolso de un ID anterior no cancela la suscripción que lo reemplazó.
- Se conserva la política de acceso existente: `past_due` no concede ni extiende acceso premium; no se amplió la ventana de gracia de cobro.
- La deduplicación normal Paddle sigue en `PaddleEvent`; `billing_provider_events` se usa para conflictos Owner `manual_review`. No se guarda el payload original.

**Pruebas añadidas/ajustadas:** segunda suscripción Paddle vigente → manual_review; compra Paddle frente a proveedor vigente → manual_review; cancelación antigua seguida de reemplazo real; reembolso del ID antiguo sin afectar el nuevo plan; evento de suscripción sin ID → 400; webhook sobre cuenta inactiva → manual_review.

**Estado:** IMPLEMENTED_UNVERIFIED. Ninguna prueba se ha ejecutado y no se ha aplicado migración/DB. El acceso a PostgreSQL y un runner CI funcional siguen siendo requisitos para demostrar los locks concurrentes.


## 49. Auditoría independiente de fallos HTTP administrativos — 2026-11-30

La brecha detectada en el registro administrativo no se resuelve escribiendo `AdminActionLog` antes de que termine la operación: esa fila comparte la transacción y puede desaparecer en el rollback que documentaría.

**Implementado en esta rama:**
- Nueva tabla `admin_action_failures`, sin FK a usuarios y separada de `admin_action_log`.
- `AdminFailureAuditMiddleware` observa únicamente rutas `/admin/*` y persiste respuestas 5xx/excepciones mediante `AsyncSessionLocal`, una sesión y un commit independientes de la transacción de la petición. El endpoint paginado `GET /admin/action-failures` permite consultarlas solo al Owner con 2FA.
- Conserva únicamente request_id, método, plantilla de ruta, status HTTP, clase de excepción y fecha. No conserva cuerpo, query string, headers, IP, mensaje de excepción, IDs de usuario ni credenciales.
- Las respuestas 4xx esperadas no se registran como incidentes de servidor. Si la escritura independiente falla, se registra el error técnico en el logger y no se sustituye la respuesta original.
- La migración de downgrade se niega a borrar evidencia existente. Se añadieron tests unitarios para excepción, respuesta 5xx, exclusión de 4xx y fallo del propio almacén de auditoría, más una regresión de integración del listado Owner. La tarea periódica de retención elimina estos registros al superar 90 días, conforme a la ventana publicada para logs de seguridad/auditoría; hay regresión de integración para conservar los registros recientes.

**Límites explícitos:** esto registra fallos HTTP 5xx de rutas administrativas, no cada rechazo de negocio ni cada acción financiera fallida que devuelva 4xx. No sustituye el registro de éxitos de `AdminActionLog`, ni crea alertas o SLA automatizados. La plantilla de ruta puede quedar en el fallback genérico si el router no la expone al middleware.

**Validación:** IMPLEMENTED_UNVERIFIED. Código, migración y tests están en la rama; todavía no se han ejecutado. Se requiere CI real, upgrade/downgrade PostgreSQL y prueba de integración que provoque un 5xx tras rollback y verifique que la fila independiente permanece.



## 50. Paddle — persistencia del estado `past_due` sin alterar entitlements — 2026-11-30

**Hallazgo confirmado por lectura cruzada de implementación y regresión existente:**
- `backend/app/services/paddle_billing.py::apply_subscription_event` solo aplicaba estados de suscripción `active`/`trialing` (además de los estados terminales); `past_due` salía por `return False`.
- El test `test_past_due_keeps_access_while_paddle_retries` exigía actualizar el estado y conservar el acceso, pero originalmente intentaba aplicar `past_due` sobre un usuario recién creado sin una suscripción Paddle actual. El test no modelaba la precondición de propiedad.
- Si el webhook llegaba a una suscripción Paddle ya existente, el evento se podía registrar en `PaddleEvent` sin actualizar `subscription_status`; el usuario podía conservar un estado antiguo.

**Corrección en esta rama:**
- `past_due` solo se acepta cuando `subscription_provider == "paddle"`, `paddle_subscription_id` coincide exactamente y el evento incluye un precio Paddle conocido.
- La transición actualiza únicamente `subscription_status = "past_due"`; no concede premium, no cambia tier ni proveedor y no extiende/modifica expiración.
- El test principal ahora crea primero una suscripción Paddle válida y después aplica `past_due`; se añadieron regresiones para impedir que otro proveedor o una suscripción Paddle distinta sea alterada.

**Diferencia entre rails:** el test legado de Stripe conserva su política separada (su flujo `past_due` revoca `is_premium`). No se ha unificado artificialmente el comportamiento de proveedores distintos.

**Estado:** IMPLEMENTED_UNVERIFIED. Cambio y tests están en el HEAD de PR #489; no se han ejecutado. Se requiere pytest focalizado, suite completa y prueba de webhook PostgreSQL antes de considerar cerrado el hallazgo. No se modificó master ni se activó ningún rail real.



**Extensión de cobertura de webhook — 2026-11-30:** se añadió una regresión de endpoint que crea primero la suscripción Paddle, entrega `subscription.updated/past_due`, verifica que se persiste el estado sin cambiar premium ni expiración y vuelve a entregar el mismo evento para comprobar idempotencia. Sigue sin ejecución real.


## 51. Reconciliación del tail Alembic y CI del HEAD — 2026-11-30

**Corte remoto inspeccionado:** rama `feat/whetzy-clean-transform-2026-11-28`, HEAD previo a este commit `ea5cf08784c883ba180b9162900a9f438ea80d2f`, PR #489.

- El árbol GitHub devuelve 94 archivos bajo `backend/alembic/versions/*.py`.
- El tail adicional inspeccionado es `20261130_job_claim_token` → `20261130_provider_event_log` → `20261130_admin_failure_audit`.
- Se detectó que `backend/tests/test_alembic_revision_graph.py` todavía exigía `20261130_job_claim_token` como head. En este commit se añaden las dos aristas finales y se fija la expectativa en `20261130_admin_failure_audit`.
- Se actualiza el resumen vigente del RUNBOOK y la fila 55.2 del ledger para reflejar que la auditoría independiente implementada cubre excepciones y HTTP 5xx, no cada rechazo 4xx ni cada fallo de proveedor.
- Esto es reconciliación estática del contenido versionado. No se ejecutó el test del grafo, `alembic heads`, ni ningún upgrade/downgrade; no se consultó ni modificó PostgreSQL desplegado.

**CI del HEAD exacto:** run [46321990862](https://github.com/Neopram/whetzy/actions/runs/46321990862); cuatro jobs, `runner_id=0`, `steps=[]`, sin checkout ni comandos. No es PASS ni fallo funcional del código.

**Estado:** migración/documentación reconciliadas en fuente; validación dinámica bloqueada por runner. DEBT-CI-01 y DEBT-DB-01 permanecen CRITICAL y abiertos.


## 52. Payout completion — idempotent target and amount fail-closed — 2026-11-30

- `handle_payout_completed` selects the exact `InstructorPayout.id`, matches `instructor_id`, requires `status=processing` and now locks the selected row with `FOR UPDATE`.
- A payout is marked `completed` only when `amount_cents` is an integer (not bool) and exactly equals the stored `earnings_cents`. Missing, malformed or mismatched amounts leave the payout in `processing` for Owner reconciliation; no completion is inferred from a warning.
- The previous regression that deliberately allowed mismatched amounts to complete was replaced with parameterized fail-closed cases for mismatch, missing amount, boolean and string values. The multi-payout test still checks that only the payout named by the event is closed.
- The webhook and payout job do not transfer funds. Payouts remain disabled by H.25; this change does not enable marketplace payouts or make a provider call.

**Validation:** tests are written but not executed. No sandbox, external payout or PostgreSQL concurrency test has run. The acceptance status remains PARTIAL / IMPLEMENTED_UNVERIFIED, not DONE.


## 53. JavaScript exercise Worker — restrictive response CSP and isolated result channel — 2026-11-30

**Hallazgo estático:** el runtime JavaScript anterior se construía como Blob Worker. Aunque no disponía de DOM, heredaba la política de conexiones de la página y podía intentar `fetch`, XHR, WebSocket o importar otros scripts. Un Worker sin DOM no equivale a un Worker sin red; además, el propio código del alumno podía invocar `self.postMessage` y competir con el canal de resultados del host.

**Corrección incorporada en esta rama:**
- El runtime pasa a un Worker dedicado same-origin, `/js-worker.js`, con política de respuesta específica: `connect-src 'none'`, `script-src 'unsafe-eval'` únicamente para permitir los ejercicios, `worker-src 'none'` y sin fuentes externas de scripts.
- Los resultados viajan por un `MessagePort` transferido y capturado por el handler; los mensajes directos a `self.postMessage` no son el canal que consume el host.
- El wrapper espera snippets async para poder verificar el rechazo real de fetch por CSP y conserva el timeout externo que termina el Worker.
- `sql-worker.js` y `pyodide-worker.js` reciben políticas más estrechas: SQL solo necesita recursos same-origin; Pyodide conserva carga same-origin del runtime/WASM, sin acceso al origen API ni workers hijos.
- `vite.config.ts` aplica las mismas cabeceras a dev/preview para que la prueba E2E no dependa únicamente de Cloudflare Pages.
- Se añadió E2E de navegador para comprobar que fetch, importScripts y workers hijos quedan bloqueados. El doble de Vitest se actualizó, pero se documenta como prueba de contrato y no como prueba de aislamiento.

**Limitaciones:** CSP es defensa en profundidad, no una VM ni un sandbox de seguridad fuerte frente a todos los ataques de ejecución JavaScript. Debe mantenerse el código del alumno sin secretos, y los tests reales de navegador + revisión CSP de producción siguen siendo obligatorios.

**Validación:** tests escritos, no ejecutados. El CI remoto sigue sin asignar runner. No se afirma que la política haya sido desplegada.


## 54. Worker result integrity — prevent learner-controlled self.postMessage from spoofing host output — 2026-11-30

The dedicated JavaScript Worker now returns the result only through the transferred `MessagePort` held by the parent runtime. The browser E2E additionally has the learner snippet send a forged `self.postMessage({output: ...})` before the actual result; the host must ignore that global worker message and accept only the private port response. This complements the response CSP checks for network, imported scripts and child workers.

**Validation:** browser E2E source updated at the branch HEAD; not executed because GitHub Actions still fails before runner assignment. This is a regression assertion, not a verified security claim until the real browser run succeeds.


## 55. Duel answer lost-response replay — API idempotency + browser recovery — 2026-11-30

- The API already locks the duel row. If the same participant retries the same `question_id` and `selected_index`, it returns the stored result before `apply_evidence`; a different choice for an already answered question remains HTTP 409.
- Added backend regression that sends the same answer twice with a different retry response-time value, asserts identical response payload and exactly one persisted answer event with the original timestamped response time.
- Extended the browser E2E to let the first answer reach/commit on the server and then abort only the response to the page. The UI must show the saved-state uncertainty, refuse to advance, retain the same choice, retry that same choice, and only then reveal the next action.
- This closes a missing test contract, not a new implementation claim. The tests are written and must run against PostgreSQL/browser in the final gate; no PASS is claimed.


## 56. Estado del HEAD remoto y reconciliación de oleadas — 2026-11-30

**Corte comprobado:** `a16b46a9373a2b728e74cc49beafd5c5b4db132f`; PR #489, rama `feat/whetzy-clean-transform-2026-11-28`; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.

- PR #489: OPEN / DRAFT / unmerged; comparación `master...HEAD`: 1.469 commits ahead, 0 behind. El árbol de trabajo no se ha integrado en `master`.
- El workflow exacto del HEAD, run [46363197279](https://github.com/Neopram/whetzy/actions/runs/46365686879), termina los cuatro jobs en failure con `runner_id=0`, `runner_name=""` y `steps=[]`. Esto no es una prueba ejecutada, no es PASS y tampoco permite diagnosticar fallo funcional.
- Se corrigió la expectativa del test de grafo Alembic a `20261130_admin_failure_audit`; se mantienen 94 archivos fuente en el inventario. No se ejecutó el test ni Alembic contra PostgreSQL.
- Se endureció el webhook `payout.completed`: solo cierra la fila exacta y bloqueada si importe entero coincide. Payouts siguen apagados y no se transfieren fondos.
- Se sustituyó el JS Blob Worker por `/js-worker.js`, CSP restrictiva y retorno por `MessagePort`; se añadieron pruebas E2E de red/import/worker hijo y spoof de `self.postMessage`. SQL/Pyodide permiten solo los recursos same-origin requeridos; CSP no equivale a una VM.
- Se alinearon regresiones de Certificate y Mastery Report (404 frente a indisponibilidad), retry de respuesta de Duel y replay de la misma opción tras pérdida de la respuesta HTTP.
- Se corrigió el teardown para reflejar el contrato actual de Project: Python/JS local no otorgan progreso; SQL se valida en servidor. La verificación Python/JS sigue pendiente.
- Se actualizó el ledger de deuda a los riesgos abiertos y las pruebas añadidas; el scorecard histórico no se recalcula por ausencia de evidencia comparable.

**Estado por gate:** código y tests escritos en varios bloques; ejecución completa aún no acreditada. DEBT-CI-01, DEBT-DB-01, DEBT-PAY-01 y DEBT-SEC-01 siguen CRITICAL/abiertos; DEBT-PAY-02/03 siguen P0 y requieren diseño/decisión del Owner. No merge, deploy, migración productiva ni activación de rails financieros.


## 57. Tutor runtime-domain regression coverage — 2026-11-30

- Existing tutor tests already assert curriculum hierarchy, SQL-specific instructions, repeated-miss adaptation, grounded-source attribution and removal of injected `system` history turns.
- Added parameterized integration cases for `python_exec`, `js_exec`, `fill_blank_exec` and `fix_bug`. They capture the system/user prompts, assert multidomain identity, require the correct runtime rule and reject a contradictory language rule.
- The tests call the actual tutor endpoint with a capturing provider; they do not contact an external LLM or prove answer factuality. They remain written/unexecuted until a real runner executes the final gate.


## 58. Payout currency and provider contract — P0 open — 2026-11-30

The code-level webhook hardening is partial, not a financial reconciliation contract:

- `InstructorPayout` stores `earnings_cents` and status but no currency, provider, or external provider payout reference.
- Marketplace documentation allows different disbursement rails (Stripe Connect, USDC/Solana, Wise) depending on the instructor. These rails do not share one implicit currency/unit contract.
- The current webhook now locks the exact internal payout + instructor + status and requires a non-boolean integer `amount_cents` equal to `earnings_cents`. This prevents a different amount from closing the row, but identical numeric cents in a different currency could still be semantically wrong.
- No provider transfer is performed by this handler; monthly processing only prepares payout rows. H.25 remains disabled.

**Decision needed before enabling payouts:** define an explicit currency and minor-unit exponent per payout, canonical provider/rail, immutable external payout ID, signed event contract and settlement status semantics. Decide rounding/FX and reversal/chargeback treatment. Then store the contract on each payout, reconcile exact currency + amount + provider payout ID under lock, and validate on a provider sandbox with duplicate/out-of-order and concurrent delivery.

**Status:** OPEN / FOUNDER_DECISION / P0. No currency is guessed; no external payout operation or provider API was called.


## 59. Branch protection on the private repository — Owner action — 2026-11-30

- The GitHub branch object for `master` returned `protected=false`.
- The branch-protection GET endpoint could not be inspected with the connected integration (403). The repository rulesets endpoint explicitly returned 403 with the message that the feature requires an upgrade or a public repository.
- This is a governance/configuration finding, not a source-code defect. Do not infer that PR draft status or the existence of CI YAML enforces protected merges.
- Owner acceptance: enable a protected default branch/ruleset with required PR review, no self-approval, required checks that actually execute, and block force-push/deletion. If private-repo plan entitlement prevents it, choose an appropriate plan or document an independently enforced alternative.

**Status:** EXTERNAL_BLOCKER / Owner decision. No plan, visibility or repository settings were changed.


## 60. Revalidación de continuidad y CI exacto — 2026-11-30

- HEAD remoto inspeccionado: `9e5c522cf0b5a5a329e2998653ba30528944ec00`; PR #489 OPEN / DRAFT / unmerged; comparación `master...HEAD`: 1.483 commits ahead, 0 behind.
- Run exacto [46365686879](https://github.com/Neopram/whetzy/actions/runs/46365686879): backend, frontend, E2E y Android finalizaron en 1–2 segundos con `runner_id=0`, `runner_name=""` y `steps=[]`. No hubo checkout ni comandos.
- Se actualizó el mapa de oleadas para el HEAD actual y se añadieron cortes técnicos a arquitectura/teardown competitivo. Los documentos históricos no se reescribieron ni se les cambiaron sus puntuaciones.
- El Runbook informa 94 revisiones fuente y la punta `20261130_admin_failure_audit`; no se ha validado la base PostgreSQL desplegada.
- `master` sigue reportado `protected=false`; el plan/rulesets necesita decisión Owner. No se cambió visibilidad, plan, rama base, producción ni base de datos.
- La traza de Evidence expone código SHA y content tree SHA por separado; su prueba y los tests de Markdown, Tutor y Push siguen sin ejecución.

**Estado:** la implementación y la documentación de continuidad avanzaron; CI, PostgreSQL, sandbox real, seguridad dinámica y los gates humanos siguen bloqueados. No declarar release-ready ni cerrar la serie 55.


## 61. Revalidación de HEAD y bloqueo de runner — 2026-11-30

- HEAD remoto observado: `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2`; PR #489 OPEN / DRAFT / unmerged; 1.484 commits ahead, 0 behind.
- Run exacto [46366111315](https://github.com/Neopram/whetzy/actions/runs/46366111315): backend, frontend, E2E y Android finalizaron con `runner_id=0`, runner vacío y `steps=[]`. No hubo checkout, instalación ni comandos.
- Esta ausencia de ejecución no es PASS ni fallo funcional. No repetir retries idénticos.
- La protección `master` permanece como bloqueo externo; no se modificó configuración de plan/repositorio.
- No se ejecutó Alembic/PostgreSQL, browser E2E, pytest, Vitest, Android Gradle, performance ni backup/restore.

**Estado:** DEBT-CI-01 CRITICAL / EXTERNAL_BLOCKER; release bloqueado.
