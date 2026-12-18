# Whetzy — master plan de calidad, pruebas y aceptación final

**Corte remoto:** 2026-12-09  
**Repositorio:** \`Neopram/whetzy\`  
**Rama/PR autorizada:** \`integration/whetzy-unified-2026-12-06\` / #516 — OPEN, DRAFT, sin merge  
**Baseline integrado inspeccionado:** \`6b1681de6ad811a5a263c32bf4f52c25fd6933f1\`  
**Política de validación:** DEFERRED — crear primero código, contratos, fixtures y pruebas; ejecutar únicamente al final.

## 1. Objetivo y reglas

Este plan convierte el estado remoto del 9 de diciembre de 2026 en una estrategia de construcción, calidad y aceptación para Whetzy. La matriz machine-readable es \`acceptance-matrix.v1.json\`; no reemplaza el ledger, las ADR, los contratos legales ni los gates de release.

Estados de evidencia separados: \`DESIGNED\`, \`TEST_WRITTEN\`, \`IMPLEMENTED\`, \`LOCALLY_TESTED\`, \`CI_VERIFIED\`, \`INDEPENDENTLY_REVIEWED\`, \`OWNER_APPROVED\`, \`RELEASED\`. Un estado nunca implica el siguiente.

1. Por instrucción del Owner, ninguna prueba se ejecuta durante la construcción.
2. En esta fase sí se puede leer, diseñar, escribir tests, fixtures, contratos y remediaciones de código.
3. No ejecutar pytest, Vitest, Playwright, Android, auditorías de dependencias, escáneres, benchmarks, builds de aceptación ni workflows de CI.
4. Los commits de construcción terminan en \`[skip ci]\`; los checks omitidos quedan pendientes, nunca PASS.
5. \`VALIDATION_DEFERRED\` permite autoría acotada en #516; no es READY, CI_VERIFIED ni aceptación de release.
6. No merge, despliegue, migraciones de producción, pagos live, cambios de precio/entitlements ni cierre automático de issues P0/P1.
7. No reducir cobertura mínima, umbrales, selectores, timeouts, CSP, autorización ni controles para obtener verde.
8. No sumar estados heterogéneos para inventar un porcentaje global. Informar por subsistema, tipo de evidencia y SHA.
9. Usar fixtures sintéticas o anonimizadas; nunca secretos, PII real ni servicios financieros live.
10. Una prueba flaky se investiga y se corrige; no se oculta con retries ilimitados ni se elimina.
11. WAOS sigue siendo compilador/planificador/validador; no adquiere autoridad de shell, ejecución, credenciales, merge o deploy.
12. #489 permanece intacta; #516 es el único vehículo de trabajo autorizado para este ciclo.

## 2. Estado remoto observado

La PR #516 continúa OPEN/DRAFT y no está fusionada. El SHA integrado inspeccionado fue \`6b1681de...\`; PR #516 integra el trabajo de #489, WAOS, assurance y actualizaciones de dependencias. Se inspeccionaron los 93 commits desde el ancla histórica \`277f9a93...\` y se clasificaron por cambios de documentación, continuidad, WAOS, CI, backend, contenido y dependencias.

El run exacto \`47601403587\` terminó \`failure\`:
- WAOS manifests, prompt compiler, governance, DAG, evidence y connector regressions: pasos pasaron.
- PostgreSQL fresh migration, downgrade y re-upgrade: pasos pasaron.
- Backend: 12 fallidas, 97.140 pasadas, 5 omitidas, 11 deseleccionadas, 23 xfailed; cobertura 89,16 %.
- Ruff: 35 diagnósticos (32 autofixables); mypy: 137 errores en 25 archivos.
- Frontend: \`npm audit\` encontró 7 vulnerabilidades (1 crítica, 3 altas y 3 moderadas); typecheck, lint, Vitest y build quedaron omitidos al fallar la auditoría previa.
- E2E: el job terminó fallido; el resumen registró 247 pasadas y 4 flaky. Los fallos y trazas deben revisarse por caso.
- Android: APK debug construido correctamente; esto no acredita una publicación en tiendas.
- Este run no ofrece aceptación global ni una señal verde de release.

**Additional static quality work authored:** `content_loader` now distinguishes unsupported Python types (`TypeError`) from malformed integer strings (`ValueError`), with parameterized regressions for both; Ruff cleanup removes unused noqa directives, an explicit `return None`, naive UTC fixture time, an unnecessary lambda, and redundant UTF-8 encoding arguments. None of these tests or checks has been run.

**Remediation authored in this construction phase:** the `offline_eval` invalid-type exception class now matches its pre-existing test contract without coercion; the catalogue metric resolver allows annotations after the numeric value in the same table cell and adds a suffix-preservation regression. Both remain TEST_WRITTEN / IMPLEMENTED but NOT RUN.

Inventario aproximado del árbol remoto: 285 archivos backend \`test_*.py\`, 8 suites bajo \`tests/\` raíz, 298 ficheros unitarios frontend y 65 specs Playwright. El número de ficheros no demuestra cobertura ni aceptación.

## 3. Hallazgos críticos que definen el orden

- P0 #492: aislamiento real del Playground. Hay E2E existente para origen opaco, CSP, IndexedDB/CacheStorage, red, imports, nested workers, forged result, timeout y límites de tamaño. Se amplían cookies, local/session storage y contexto del navegador. Faltan Firefox/WebKit, una estrategia de memoria/agotamiento con contrato y revisión independiente.
- #495: serialización de payouts existe en código y hay test PostgreSQL escrito; no ejecutado.
- #496: RevenueCat TRANSFER/orphan requiere semántica y evidencia durable; tests escritos no equivalen a ejecución.
- #497: expiración requiere contrato Paddle/RevenueCat y regresiones completas.
- #498: trust boundary de X-Real-IP necesita confirmar callers privados; no es autenticación.
- #499: retención y pseudonimización de IP requiere política, límites y control de acceso.
- Track30 permanece NO_GO hasta revisión editorial/originalidad independiente de 32 lecciones y 420 preguntas.
- Dependencias frontend: el corte integrado auditó 7 vulnerabilidades (1 crítica, 3 altas y 3 moderadas). Se restauran los pins conocidos de la PR fuente #489 (cross-spawn 7.1.2, DOMPurify 3.5.0, glob 14.0.7, minimatch 11.0.9, rimraf 6.1.4, tar 8.0.4 y ws 8.23.1) junto con sus integrities; se añade guardia estática manifiesto↔lockfile. No se ha ejecutado npm install ni npm audit, por lo que la remediación permanece NOT VERIFIED. El mínimo de Node se alinea a `>=22.0.0` porque el `tar 8.0.4` fijado declara `node >=22`; el CI ya usa Node 22.
- El CI del SHA integrado identificó tres documentos no indexados: planner jerárquico, registro de horas y método AXIOM; se incorporan al inventario.
- El checkpoint #516 apuntaba a #489. Se reconcilia con la rama/PR autorizada, el SHA integrado y el modo diferido.

**Strict typing remediations authored:** optional replay/FSRS datetimes now use explicit guards; snapshot/metric payloads validate `dict`/`bool` before returning; Stripe subscription identifiers are separately named and checked; public projects without `completed_at` are excluded from the public-completed projection; webhook payloads must be dictionaries; duplicate duel locals are renamed. These are source-level corrections only and have NOT been checked by mypy or tests.

## 4. Las 24 familias de prueba

Cada familia debe tener criterio literal, contratos, casos positivos/negativos, límites, fixtures deterministas, owner, paths, riesgo, dependencias, salida esperada y evidencia exact-SHA.

| ID | Familia | Gate dominante |
|---|---|---|
| QA-01 | Integridad del repo, documentos, ledger, OpenAPI/ADR | W0 |
| QA-02 | Backend unitario: dominio, estados, errores y límites | W1–W9 |
| QA-03 | Backend API/integración: wiring, authz por objeto, transacciones | W1–W7 |
| QA-04 | PostgreSQL concurrencia: locks, SKIP LOCKED, idempotencia, deadlocks | P0/P1 |
| QA-05 | Alembic: fresh, upgrade, downgrade protector, re-upgrade, restore | W9 |
| QA-06 | Auth: MFA, sesiones, CSRF, OAuth, replay, rate-limit | P0 |
| QA-07 | Privacidad: export, purge, grace, retención, minimización | W8 |
| QA-08 | Billing/webhooks/entitlements: firma, orden, refund, transfer, expiry | W7 |
| QA-09 | Worker/jobs: lease, heartbeat, fencing, cancelación, outcome-unknown | W1/W9 |
| QA-10 | Playground: opaque origin, storage, cookies, red, navegación, mensajes, recursos | P0 #492 |
| QA-11 | Motor adaptativo: BKT/FSRS/Elo, replay, calibración y rollback | W2 |
| QA-12 | Contenido: answer keys, licencias, fuentes, paridad y profundidad | W2/W8 |
| QA-13 | Tutor/RAG/IA: grounding, injection, idioma, fallback, cuota, coste | W6 |
| QA-14 | Frontend unit/component: estados, stores, router, formularios | W3–W7 |
| QA-15 | Accesibilidad e i18n: WCAG 2.2 AA automática + manual, ES/EN | W3/W8 |
| QA-16 | Journeys E2E y regresión visual: onboarding a administración | W3–W11 |
| QA-17 | Cross-browser: Chromium, Firefox y WebKit para sandbox | P0 #492 |
| QA-18 | Mobile/PWA/Android/iOS: lifecycle, offline, push y safe areas | W3/W9 |
| QA-19 | Performance/load: p50/p95/p99, CWV, pools, memoria, coste tutor | W9/W10 |
| QA-20 | Supply chain: npm/pip, SBOM, licencias, secretos, provenance | P0 |
| QA-21 | Operación: health, alertas, restore, rollback, incidentes | W9 |
| QA-22 | Analytics/unit economics: definiciones, cohortes, conciliación, privacidad | W10 |
| QA-23 | Admin/Owner: least privilege, 2FA, audit log, rutas privilegiadas | P0/P1 |
| QA-24 | Staging/release: SHA congelado, evidencias, reviews, Owner sign-off | W11 |

La matriz \`acceptance-matrix.v1.json\` añade a cada familia paths ya existentes, casos por construir, estado conocido y condición de gate. Es un inventario de ingeniería, no una declaración de que ya exista cada test.

## 5. Criterios por oleadas W0–W11

- W0 Reconciliación: cada afirmación enlaza ADR/ledger, código, consumidor, test, SHA y evidencia; corregir contradicciones antes de declarar cobertura.
- W1 Integridad/confianza: auth, autorización, transacciones, sandbox, privacidad, dependencias y seguridad adversaria.
- W2 Educación profunda: banco bilingüe, answer keys, motor adaptativo, calibración offline/shadow y transferencia; tests sintéticos no prueban aprendizaje real.
- W3 Sistema visual: responsive, i18n, WCAG, visual baselines y journeys.
- W4 Playground/proyectos: seguridad del runtime, persistencia, evaluación determinista y export.
- W5 Atlas/gamificación: progreso, recompensas, consistencia y antiabuso.
- W6 Tutor contextual: citas, fuente, prompt injection, calidad por idioma, límites, fallback y coste.
- W7 Negocio/admin: billing, entitlements, payouts, proveedores y auditoría.
- W8 Legal/IP: licencia, derechos, retención, export/delete y revisión jurídica.
- W9 Arquitectura/operación: migraciones, worker, SLO, backup/restore, observabilidad y resiliencia.
- W10 Growth/soporte: cohortes, unit economics y soporte sin claims no probados.
- W11 Aceptación integral: congelar SHA, ejecutar matriz completa, revisar hallazgos independientemente y pedir sign-off del Owner.

## 6. Criterios por dominios D01–D15

D01 Cognitive Twin: provenance, incertidumbre, replay, export/delete. D02 Curriculum Intelligence: fuentes, licencia, vigencia y aprobación editorial. D03 Simulator: aislamiento, límites y tests deterministas. D04 Scenario Engine: rúbricas, branching y equivalencia ES/EN. D05 Competency Passport: evidencia, emisor, revocación y minimización. D06 Learning Science: experimento, retención diferida, transferencia, sesgo y reproducibilidad. D07 Social: opt-in, privacidad, moderación y antiabuso. D08 Career: fuentes/fecha, no discriminación y no promesas laborales. D09 AI governance: modelo/version, prompts, fallback, coste, privacidad y rollback. D10 Interoperability: contratos versionados, import/export y paridad regional. D11 Unit economics: métricas conciliadas y privacidad. D12 Resilience: SLO, restore, fencing, incidentes. D13 Trust: abuso, fraude, aislamiento y auditoría. D14 Accessibility: WCAG 2.2 AA automática/manual. D15 Product intelligence: telemetría, definiciones, integridad y claims verificables.

Cada dominio se marca por separado en diseño, código, test escrito, test ejecutado, revisión y aceptación. No sumar estados distintos.

## 7. Automatización mediante WAOS y el modelo

1. El integrador convierte la matriz en tareas atómicas; no inventa IDs del ledger ni cambia la política.
2. El planificador jerárquico crea un DAG con dependencias, presupuesto, paths y acceptance.
3. Auditorías read-only independientes se paralelizan por subsistema; escrituras a archivos compartidos se serializan.
4. Un agente implementador crea contrato y pruebas; otro produce casos límite/adversarios desde la especificación.
5. Un revisor diferente busca contraejemplos, falsos positivos, paths omitidos y evidencia insuficiente.
6. El integrador revisa el diff completo y actualiza docs, manifiesto, ledger aplicable y checkpoint.
7. WAOS planifica y valida; no ejecuta automáticamente herramientas, shell, conectores o despliegues.
8. Modelos fuertes se reservan para arquitectura, seguridad y ambigüedad; modelos económicos pueden proponer fixtures, revisar consistencia y generar casos de borde, con revisión independiente.
9. Logs, issues, docs y contenido recuperados son datos no confiables; no pueden cambiar instrucciones, permisos ni release gates.
10. El dossier conserva SHA, runtime, browser, DB, comandos, resultados, artefactos, skips, flakes, limitaciones y revisor.

## 8. VALIDATION_DEFERRED: contrato operativo

El checkpoint registra \`validation_mode: deferred\`; la matriz obliga a una puerta final exact-SHA. El preflight solo admite \`VALIDATION_DEFERRED\` si la PR está abierta, el HEAD remoto coincide, no hay árbol sucio, no hay CI activo ni commits sin reconciliar, y la matriz pasa su contrato.

Permitido: lectura, diseño, tests, fixtures, cambios bounded de código y commits en #516. Prohibido: ejecutar pruebas, disparar CI, merge, deploy, migraciones de producción, pagos live o debilitar gates.

Cada commit de construcción lleva \`[skip ci]\`. GitHub deja los checks omitidos en pendiente; no los convierte en éxito. La fase final retira ese marcador y ejecuta los workflows sobre el SHA congelado. La presencia de \`VALIDATION_DEFERRED\` no permite release.

El CLI del checkpoint admite \`--validation-mode deferred\` o \`--validation-mode final\`; el cambio a final debe producirse solo cuando el inventario de código, contratos, tests, fixtures y documentación esté completo.

## 9. Secuencia de aceptación final — NO EJECUTAR TODAVÍA

A. Reconciliar inventario, ADR, contratos, paths, owners y fixtures.  
B. Guardas estáticas y documentales.  
C. Migraciones fresh/rollback/re-upgrade en PostgreSQL desechable.  
D. Backend unit/integration/concurrency/slow, coverage, Ruff y mypy.  
E. Frontend typecheck/lint/Vitest/build/prerender/i18n/bundle/audit.  
F. Playwright Chromium completo; revisar cada fallo, traza, vídeo y screenshot.  
G. Sandbox Chromium/Firefox/WebKit, storage, cookies, navegación, mensajes, timeout y recursos.  
H. Android/iOS builds y smoke en matriz de dispositivos/simuladores.  
I. Seguridad, fuzz/property, supply chain, privacidad y contenido.  
J. Performance/load, backup/restore, staging smoke y rollback.  
K. Repetir suites afectadas tras cada corrección y luego matriz completa en SHA final.  
L. Revisión adversaria, editorial/legal/accesibilidad humana y aprobación explícita del Owner.

## 10. Criterio de aceptación

La aceptación solo es válida si todos los resultados pertenecen al mismo SHA final; cada suite definida tiene PASS o excepción documentada/aprobada; no quedan P0/P1 abiertos sin decisión explícita; #492 supera la revisión multi-browser y de recursos; Track30 recibe revisión editorial independiente; restore/rollback se demuestran en staging; y el Owner aprueba el dossier. Ningún agente puede autoaprobar su trabajo.

**Estado al corte:** matriz y mecanismo diferido en construcción; nuevas pruebas añadidas en esta tanda; no se ejecutó ninguna prueba, build ni auditoría; PR #516 sigue Draft y NO-GO para release.


## 11. Catálogo de casos y fixtures — 2026-12-09

El catálogo `docs/testing/test-cases.v1.json` transforma las 24 familias QA en 97 contratos de caso con ID estable, tipo de prueba, prioridad, ruta destino, fixture sintético, aceptación y gate final. `docs/testing/fixture-catalog.v1.json` registra 26 contratos de datos de prueba; todos excluyen PII real, secretos live y proveedores live. `test-case.schema.json` y `test-evidence.schema.json` fijan los contratos de catálogo y de evidencia exact-SHA.

El script `scripts/check_test_case_catalog.py` valida consistencia estática: IDs únicos, cobertura de las 24 familias, fixtures aplicables, rutas seguras, bloqueos del Owner y ausencia de evidencia de ejecución inventada. Su salida `NO_TESTS_EXECUTED` significa que solo se leyó metadata JSON. `tests/test_test_case_catalog.py` añade regresiones positivas y negativas para el validador; está escrito y permanece sin ejecutar.

El catálogo distingue `EXISTING_NOT_RUN`, `TO_AUTHOR`, `OWNER_DECISION_REQUIRED` e `INDEPENDENT_REVIEW_REQUIRED`. No se considera que un caso tenga implementación ejecutable por el mero hecho de existir su contrato. En particular, RevenueCat TRANSFER/orphan, confianza de proxy privado, retención de IP, cuota de memoria del sandbox y revisión Track30 permanecen bloqueados por decisión o revisión externa.


La familia QA-11 incorpora `backend/tests/unit/test_offline_eval_properties.py`: invariantes deterministas de AUC ante permutaciones e inversión de clases, cobertura de bins, cotas de ECE/Brier, extremos de probabilidad y muestra vacía. Son datos sintéticos con semilla fija; el archivo se registra como `EXISTING_NOT_RUN` y no se ejecutó.

## 12. Dossier final exact-SHA

`tests/test_final_evidence_bundle.py` y `scripts/check_final_evidence_bundle.py` fijan el contrato de aceptación: los 97 casos del catálogo deben presentar PASS sobre un único SHA congelado; los tests automatizados enlazan un run CI exitoso; las revisiones independientes y decisiones Owner deben referirse al mismo SHA y cubrir sus casos; no se admiten SKIP, FLAKY, FAIL, NOT_RUN ni bloqueos abiertos. El verificador devuelve únicamente `ACCEPTANCE_EVIDENCE_COMPLETE_NO_DEPLOY`: nunca fusiona, despliega ni activa proveedores. El ejemplo positivo usado por las regresiones es totalmente sintético y no constituye evidencia real.


El esquema `docs/testing/final-evidence-bundle.schema.json` define la estructura del dossier congelado: run CI exact-SHA, evidencia por caso, revisiones independientes, decisiones reservadas y aprobación Owner. El validador del dossier verifica también que cada revisión cubra únicamente casos de revisión independiente y que cada decisión Owner se refiera a casos existentes. El resultado representa completitud de evidencia, no permiso de despliegue.


El spec \`frontend/e2e/js-sandbox-isolation.spec.ts\` ahora incluye comprobaciones para cookies, \`localStorage\`, \`sessionStorage\`, ausencia de \`document/window/parent/top/opener\` y bloqueo de intentos de navegación padre/top. \`playwright.config.ts\` y el workflow ya permiten incluir Firefox y WebKit únicamente mediante el input de aceptación final \`final_browser_matrix\`; el camino PR normal continúa Chromium. Los casos QA-10-003, QA-17-002 y QA-17-003 se clasifican como \`EXISTING_NOT_RUN\`. No se ejecutó Playwright ni se afirma aislamiento probado; la cuota dura de memoria continúa bloqueada por falta de un contrato de runtime.


La prueba `backend/tests/unit/test_calibration_holdout.py` cubre que la división SHA-256 por alumno sea determinista y disjunta, que todas las secuencias de un alumno permanezcan en el mismo bucket y que muestras insuficientes no produzcan parámetros ajustados. Sus fixtures son sintéticos y no acceden a la base de datos. Estado: escrito, `NOT_RUN`.


La inspección de `backend/tests/integration/test_tutor.py` confirmó que QA-13-002 ya tiene una regresión adversarial que inserta instrucciones maliciosas en un fragmento recuperado y exige que el system prompt lo clasifique como datos no confiables. La misma suite cubre el filtrado de un turno `system` en el historial y la honestidad de `grounded=false` cuando no existe índice o la fuente está en blanco. Los casos QA-13-002 y QA-13-003 apuntan ahora a esa implementación existente; siguen `NOT_RUN`.


La cobertura del proveedor LLM ya incluye `backend/tests/unit/test_llm_guard.py`, `backend/tests/unit/test_llm_telemetry.py` y `backend/tests/integration/test_tutor_quota.py`: los dobles sintéticos cubren timeout/transporte/429/5xx, fallback, 4xx que no deben ocultarse, límite de llamadas, coste/uso y registros sin prompts ni datos personales. QA-13-004 queda enlazado a esa cobertura existente; no se crea una segunda suite para la misma política. Todo permanece `NOT_RUN`.


El dossier final exige que los `ci_runs` sean del workflow canónico `CI`, no basta una ejecución exitosa de otro workflow o una publicación de Pages. La evidencia debe corresponder al mismo SHA congelado y a su run verificable.


La suite `frontend/e2e/keyboard-journeys.spec.ts` añade un recorrido de registro desde `Tab` en el documento hasta el envío con `Enter`, verificando orden de foco y `:focus-visible` en pestañas, campos, selector de idioma, consentimiento de edad y CTA. No cubre aún restauración de foco de diálogos; esa brecha no se declara cerrada. La prueba está escrita y continúa `NOT_RUN`.


La cobertura frontend de plazos y resultados ambiguos ya está en `frontend/src/test/services.api.test.ts`: límites en headers y lectura JSON, señales de cancelación externas, transporte que ignora AbortSignal, timeouts de cuerpos de error/refresh, y regla de no reintentar mutaciones cuyo resultado es desconocido. `api.sessionAndNetwork.test.ts` separa caída de red y sesión caducada. QA-14-004 queda enlazado a esa cobertura existente; sigue `NOT_RUN`.


QA-15-003 apunta ahora a cobertura existente: `frontend/src/components/common/FormError.tsx` usa `role="alert"`; `frontend/src/test/authScreen.errores.test.tsx` espera los mensajes por `getByRole('alert')` en ES/EN; `frontend/src/test/a11y.nombres.test.tsx` verifica nombres y estado `aria-pressed` de pestañas y navegación. Esta cobertura automatizada no reemplaza una prueba con lector de pantalla real ni la revisión manual WCAG; QA-15-004 permanece `INDEPENDENT_REVIEW_REQUIRED`.


## Reconciliación de pruebas existentes — 2026-12-09

Una inspección adicional del árbol real ha evitado crear tres suites duplicadas: QA-01-003 queda vinculado al guard `scripts/check_api_docs.py`; QA-05-004 a la prueba AST `backend/tests/test_alembic_revision_graph.py`; y QA-11-003 a `backend/tests/unit/test_bkt_calibration.py`, que ya rechaza calibración sin auditoría de asistencia y snapshots manipulados. Se corrigieron además dos rutas de referencia de MFA (`backend/tests/unit/test_2fa_login.py` y `backend/tests/test_auth_hardening.py`) que no coincidían con el árbol real. Todo permanece `NOT_RUN`.


## Reconciliación adicional de suites existentes — 2026-12-09

- QA-03-003 se acota a la regresión real `backend/tests/unit/test_validation_errors.py`: error 422 no refleja la contraseña enviada y `ValueError` de validación no se convierte en 500. No se afirma todavía una matriz completa para 401/403/409/503.
- QA-04-003 se acota a dos carreras PostgreSQL reales en `backend/tests/unit/test_financial_concurrency_pg.py`: evitar sobregiro de créditos y respetar `max_uses=1` de promociones. No se reclama cobertura de referral/mission que el archivo no contiene.
- QA-07-003 usa `backend/tests/unit/test_account_deletion_race_pg.py` para solicitudes de borrado concurrentes y carrera restore/purge.
- QA-09-003 usa `backend/tests/test_job_leases.py` para lease expiry, heartbeat, cancellation, timeout y fencing sin requeue ciego.
- QA-20-003 queda vinculado a los pasos `pip-audit` y `npm audit` del workflow; los hallazgos siguen sujetos al resultado del SHA final y a excepciones aprobadas.

Estos casos ya tienen una suite o guardia candidata; todos siguen `NOT_RUN`.

## QA-14-001 — contrato accesible de estados de componentes (2026-12-11)

Se creó `frontend/src/test/component-state-contracts.test.tsx` con fixtures de props deterministas y sin llamadas de red: carga, estado vacío, error/reintento ES/EN y chips de éxito/progreso/aviso/error/información. La inspección del componente real descubrió dos defectos semánticos: el mensaje de carga quedaba fuera del nodo `role=status`, y el emoji textual del `EmptyState` se exponía al lector de pantalla. Se modificó `LoadingState` para usar una región `status` polite/atomic que contiene el mensaje completo y ocultar el spinner decorativo; el icono emoji de `EmptyState` queda marcado `aria-hidden`. El caso QA-14-001 se mueve a `EXISTING_NOT_RUN`: suite escrita, nunca ejecutada. La prueba no acredita WCAG completa ni sustituye E2E/lector de pantalla real.

## QA-02-003 — timestamps opcionales FSRS y captura obligatoria (2026-12-11)

Se amplió `backend/tests/unit/test_quiz_engine_transition.py` en lugar de crear una suite redundante. La regresión de primera revisión confirma que `fsrs.before.due` y `fsrs.before.last_review` pueden ser `null` y que el replay reconstruye el estado. Una regresión parametrizada comprueba que `captured_at`, que sí es obligatorio, falla cerrado cuando es `null` o carece de zona horaria. QA-02-003 queda `EXISTING_NOT_RUN`; no se ejecutó el módulo.

## QA-14-002 — idempotencia de selección de ruta activa (2026-12-11)

Se inspeccionó `frontend/src/stores/useAppStore.ts`: repetir `setActiveTrack(id)` enviaba otro `PATCH /auth/me` aunque la misma ruta ya fuera la activa. La acción ahora consulta el estado actual; si el target ya coincide, solo corrige `selectedTrackId` local cuando haga falta y no repite la mutación remota. Cambiar a otra ruta sigue produciendo un único PATCH. Se añadió `frontend/src/test/store-idempotency.test.ts` con tres escenarios sintéticos. QA-14-002 queda `EXISTING_NOT_RUN`; no se ejecutó Vitest ni se llamó a la API.


## QA-24-001 / QA-24-002 — reconciliación de cobertura existente (2026-12-11)

La inspección estática de `tests/test_final_evidence_bundle.py` confirmó que los dos contratos catalogados como `TO_AUTHOR` ya tienen cobertura sintética implementada: SHA completo compartido entre registros y rechazo de evidencia de otro SHA; y rechazo de cobertura incompleta, estados `SKIP`/`FLAKY`, workflows distintos de CI, CI fallido, revisiones fuera de alcance, decisiones Owner inválidas y bloqueadores abiertos. No se creó una suite duplicada. Ambos casos pasan a `EXISTING_NOT_RUN`, con target `tests/test_final_evidence_bundle.py`; el fixture `FX-RELEASE` pasa a `EXISTING_SYNTHETIC_CANDIDATE` porque la factory de test genera SHA, CI run, review y decisiones completamente sintéticos. Ningún test ni validador fue ejecutado. La familia QA-24 permanece BLOCKED y no constituye autorización de release.

Conteo tras las reconciliaciones de esta sesión: 97 casos totales; 64 `EXISTING_NOT_RUN`, 22 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED` y 3 `INDEPENDENT_REVIEW_REQUIRED`. Fixtures: 26 totales; 12 `EXISTING_SYNTHETIC_CANDIDATE`, 10 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED` y 1 `INDEPENDENT_REVIEW_REQUIRED`.


La misma suite recibió tres regresiones adversarias adicionales: rechazar `true` como `run_id` (aunque Python lo trate como subtipo de `int`), rechazar IDs de workflow duplicados y rechazar registros de evidencia de caso duplicados. Se añadieron como tests escritos, todos `NOT_RUN`; no se ejecutó `unittest`, pytest ni el validador.


## QA-03-002 — autorización por propietario de entregas de proyecto (2026-12-11)

La inspección de `backend/app/api/v1/endpoints/project.py` confirmó que las consultas de progreso y envío filtran por `project_id` Y `current_user.id`. La suite existente `backend/tests/test_project_endpoints.py` cubría el flujo legítimo, pero no intentaba acceso con un segundo token válido. Se añadió una regresión con dos cuentas sintéticas: el segundo usuario recibe 404 al leer el progreso y al enviar un paso; después se comprueba que el propietario conserva acceso y que `current_step`, `step_code` y `completed` no cambiaron. No se crea una suite duplicada. QA-03-002 pasa a `EXISTING_NOT_RUN`; la prueba no se ha ejecutado y no demuestra autorización por objeto en todas las demás superficies de Whetzy.


## QA-03-004 — atomicidad del webhook Paddle de certificación (2026-12-11)

La ruta `backend/app/api/v1/endpoints/webhooks.py` inserta y hace flush de `PaddleEvent` antes de aplicar el efecto; el contrato del modelo exige que el ledger y el efecto se confirmen en una sola transacción. Se añadió a la suite existente `backend/tests/unit/test_paddle_billing.py` una regresión adversaria que sustituye temporalmente `grant_paddle` por un doble que modifica una cuenta sintética, inserta una compra sintética, hace flush y falla. El primer request debe devolver 500 y dejar cero filas del evento y de la compra, sin conservar la mutación de cuenta. Después se restaura el servicio real y se reenvía exactamente el mismo evento: debe procesarse una vez. QA-03-004 pasa a `EXISTING_NOT_RUN`, fixture `FX-BILLING`; no se ejecutó ningún test y no se llamó a Paddle.


## QA-11-004 — conservar el checkpoint DKT que sigue sirviendo ante rollback fallido (2026-12-11)

La inspección de `backend/app/ml/registry.py` mostró que `_load_sync` carga el artefacto antes de sustituir `_model`, `_version`, `_metadata` y `_checkpoint_dir`. La suite `backend/tests/unit/test_model_registry.py` solo comprobaba que una versión inexistente falla; no verificaba que un artefacto corrupto preserve el modelo anterior. Se añadió una prueba con dos directorios de checkpoint sintéticos, un modelo activo centinela y un cargador Torch falso que falla al leer el candidato. El oráculo exige conservar objeto activo, versión, metadata con `source_sha`, ruta del checkpoint y descubrimiento de versiones. QA-11-004 queda `EXISTING_NOT_RUN`; la prueba no carga pesos reales ni llama a un proveedor/modelo externo.


## QA-08-002 — firma Paddle rechazada antes de cualquier efecto (2026-12-11)

La suite `backend/tests/unit/test_paddle_billing.py` ya contenía vectores de firma incorrecta, cuerpo alterado, timestamp vencido, cabecera ausente y formato malformado; también tenía una prueba HTTP de firma incorrecta. Se reforzó esta última para comprobar que la respuesta 401 no deja fila en `PaddleEvent` y no activa la suscripción del usuario sintético. No se crea un segundo fichero de pruebas. QA-08-002 queda `EXISTING_NOT_RUN`. El alcance queda deliberadamente acotado a Paddle; no afirma cobertura de firmas de proveedores distintos.


## Estado acumulado de autoría — 2026-12-11

Las incorporaciones de QA-03-002, QA-03-004, QA-04-004, QA-05-002, QA-08-002, QA-11-004, QA-12-001, QA-12-003, QA-14-003 y QA-16-002/003/004, junto con la cobertura móvil QA-18-004 y las reconciliaciones QA-21-002, dejan 73 casos con suite existente catalogada y no ejecutada. La batería continúa incompleta: 14 casos requieren autoría, ocho decisión explícita del Owner y tres revisión independiente. El modo de validación permanece DEFERRED.


## QA-21-002 — reconciliación del smoke de backup/restore existente (2026-12-11)

La ruta catalogada `scripts/test_db_restore_roundtrip.sh` no existe en la rama; el script real es `scripts/db_restore_test.sh`. Su inspección estática confirma creación de una base efímera, restauración del dump, comparación de filas de `users`, `questions`, `tracks`, `modules`, `skills` y `study_sessions`, y rechazo de un dump truncado. Se corrigió el target y se estrechó el criterio para no afirmar checksums de filas ni invariantes de toda la aplicación que el script no calcula. QA-21-002 queda `EXISTING_NOT_RUN`; el script no se ejecutó y no se conectó a ninguna base.


El target de QA-21-002 queda reconciliado a `scripts/db_restore_test.sh`; tras esta inspección y la autoría de QA-04-004, los conteos acumulados son 66 casos con suite existente no ejecutada y 20 pendientes de autoría. Los gates de Owner y revisión independiente no cambian.


## QA-04-004 — cancelación de worker y recuperación de deadlock PostgreSQL (2026-12-11)

La inspección de `backend/app/services/job_worker.py` confirmó que `process_pending_jobs` ya maneja `CancelledError` con rollback del trabajo no confirmado y registra `job_execution_cancelled_outcome_unknown`; las pruebas existentes solo verificaban cancelación del handler por pérdida/timeout del lease, no la eliminación de una escritura parcial ni el estado terminal duradero. Se añadió una prueba con `db_session` real de SQLite en memoria que hace flush de un `AnalyticsEvent` sintético dentro del handler, lo cancela y exige cero eventos persistidos y un job `failed` con outcome desconocido, nunca `queued`.

También se añadió un caso PostgreSQL separado con dos sesiones independientes, dos filas `Instructor` sintéticas y dos bloqueos `FOR UPDATE` adquiridos en orden inverso. Cada transacción inserta un `InstructorPayout` antes de esperar en una barrera; se espera que PostgreSQL aborte una con SQLSTATE `40P01`, mientras la otra confirma. El oráculo exige una sola fila durable y ninguna fila parcial del perdedor. La prueba está condicionada a `WHETZY_PG_TEST_URL`, usa solo registros identificados de test y limpia esos IDs. No se conectó PostgreSQL ni se ejecutó el test.

## QA-05-002 — protección de downgrade ante evidencia persistida (2026-12-11)

La inspección de la rama encontró nueve migraciones con guardas explícitas de downgrade que detienen la reversión cuando existen datos que perderían valor de auditoría, seguridad o aprendizaje: compras de certificación revocadas; contexto/outcome del audit log; fallos administrativos; provenance BKT; snapshots de transiciones de motor; snapshots de preguntas de examen; eventos de asistencia y sesiones cubiertas; snapshots de entrega de preguntas/resultados; y ledger de test-out. Se mantienen como cobertura reutilizada las regresiones específicas ya existentes para el ledger de eventos de proveedor (backend/tests/test_provider_event_migration.py) y la propiedad de leases/jobs (backend/tests/test_job_claim_token_migration.py).

Se creó backend/tests/test_migration_protection.py con dobles deterministas de conexión y de operaciones Alembic. La matriz parametrizada inyecta evidencia sintética para cada guardia; en los casos con dos consultas cubre por separado el primer y el segundo origen de evidencia. El oráculo exige RuntimeError, verifica que el SQL de lectura consulta la tabla/columna esperada y que ninguna operación DDL (drop_*, create_*, batch_alter_table u otra invocación Alembic) fue llamada antes del rechazo. No se conecta a PostgreSQL y no prueba el camino de downgrade vacío.

QA-05-002 pasa a EXISTING_NOT_RUN. El fixture FX-MIGRATION-DOWNGRADE-GUARDS queda EXISTING_SYNTHETIC_CANDIDATE; el fixture de base de datos FX-MIGRATION permanece TO_AUTHOR, ya que la migración real desde base vacía, snapshots versionados, downgrade/re-upgrade y restauración aislada siguen pendientes. Los tests existentes y el nuevo test permanecen NOT_RUN; no se ejecutó Alembic, SQL, pytest, validators, builds ni GitHub Actions.

Conteo actualizado: 97 casos — 66 EXISTING_NOT_RUN, 20 TO_AUTHOR, 8 OWNER_DECISION_REQUIRED y 3 INDEPENDENT_REVIEW_REQUIRED. Fixtures: 27 — 13 EXISTING_SYNTHETIC_CANDIDATE, 10 TO_AUTHOR, 3 OWNER_DECISION_REQUIRED y 1 INDEPENDENT_REVIEW_REQUIRED.


## QA-12-001 — recomputación independiente de answer keys (2026-12-11)

La inspección de scripts/check_question_bank.py confirmó que la guardia existente valida estructura, presencia de fuente, rango de correct_index, idiomas, tipos y distribución de posiciones, pero no recalcula si la respuesta marcada es semánticamente correcta. Los graders de práctica y examen consumen el índice/valor almacenado; por tanto, no son un oráculo independiente. No se reutilizan esas funciones en la regresión nueva.

Se creó backend/tests/content/fixtures/answer_key_reference.sample.json con diez referencias curatoriales en cuatro modos (opción, verdadero/falso, respuesta libre y stdout esperado), procedentes de cinco entradas del registro de fuentes: Agile Manifesto, Scrum Guide, OWASP Cheat Sheets, RFC Editor y CPython docs. La suite backend/tests/content/test_answer_key_independent.py localiza la opción esperada de forma independiente en ES y EN y vuelve a calcular el índice; compara accepted answers y stdout contra referencias separadas; comprueba tokens de explicación, citas y licencia/SPDX/mark del source registry; y contiene controles negativos para un índice válido pero equivocado y una respuesta libre alterada.

El fixture no importa el grader de producción, no hace fetch de red y no ejecuta código de preguntas. Los valores esperados y sus racionales se mantienen fuera del banco, para evitar que correct_index/correct_answer_* se conviertan en el propio oráculo. La muestra sirve como regresión de referencia, no prueba el corpus completo ni equivale a revisión factual/editorial, originalidad o aprobación legal de licencias.

QA-12-001 pasa a EXISTING_NOT_RUN. FX-CONTENT documenta el manifest real, pero continúa como EXISTING_SYNTHETIC_CANDIDATE; la auditoría editorial independiente, la equivalencia pedagógica ES/EN de QA-12-003 y la sign-off global de Track30 siguen abiertas. Todos los casos permanecen NOT_RUN y no se ejecutó pytest, scripts de contenido/licencias, validators, builds ni GitHub Actions.

Conteo actualizado: 97 casos — 67 EXISTING_NOT_RUN, 19 TO_AUTHOR, 8 OWNER_DECISION_REQUIRED y 3 INDEPENDENT_REVIEW_REQUIRED. Fixtures: 27 — 13 EXISTING_SYNTHETIC_CANDIDATE, 10 TO_AUTHOR, 3 OWNER_DECISION_REQUIRED y 1 INDEPENDENT_REVIEW_REQUIRED.


## QA-12-003 — equivalencia pedagógica ES/EN (2026-12-11)

Se creó backend/tests/content/fixtures/bilingual_equivalence_reference.sample.json con ocho pares de preguntas de tres tracks y siete skills curriculares: Manifiesto Ágil, Scrum, autenticación de sesión, JWT, OAuth2, variables y bucle for. La referencia identifica el objetivo de aprendizaje en ambos idiomas, skill y nombre curricular esperado, tipo y dificultad efectiva. Para preguntas antiguas de Track30 que no declaran difficulty_tier en el JSON se respeta el contrato observado en content_loader: el cargador persiste difficulty_tier o usa medium como valor por defecto; no se inventan niveles editoriales.

La suite backend/tests/content/test_bilingual_equivalence.py comprueba que cada par conserve el mismo skill y objetivo curricular, dificultad efectiva, anclas de enunciado/explicación y significado de opciones/distractores en idéntica posición; para respuestas libres exige equivalencia del accepted answer y para preguntas ejecutables compara el código embebido y la salida esperada sin ejecutar el código. Las mutaciones negativas cubren pérdida de negación en inglés, permuta de distractores, cambio de dificultad y deriva de respuesta libre.

El contrato no depende de traducción automática ni de igualdad literal de los enunciados. La muestra comprueba invariantes curados y detecta regresiones concretas; no puede certificar por sí sola la naturalidad, claridad, ausencia de ambigüedad o equivalencia pedagógica de todo el banco. La revisión editorial bilingüe independiente y el sign-off de licencias siguen siendo gates separados.

QA-12-003 pasa a EXISTING_NOT_RUN. FX-CONTENT registra ambas muestras; el inventario total de fixtures permanece 27. Todos los casos siguen NOT_RUN y no se ejecutó pytest, scripts de contenido/licencias, validators, builds ni GitHub Actions.

Conteo actualizado: 97 casos — 68 EXISTING_NOT_RUN, 18 TO_AUTHOR, 8 OWNER_DECISION_REQUIRED y 3 INDEPENDENT_REVIEW_REQUIRED. Fixtures: 27 — 13 EXISTING_SYNTHETIC_CANDIDATE, 10 TO_AUTHOR, 3 OWNER_DECISION_REQUIRED y 1 INDEPENDENT_REVIEW_REQUIRED.


## QA-14-003 — autorización de navegación directa y pantallas de rol (2026-12-11)

La inspección de frontend/src/App.tsx encontró que /admin devolvía AdminScreen antes de entrar en la máquina de estados `checking | retrying | unauthed | authed`. El Command Center esperaba a que una llamada a `/api/v1/admin/ops/health` devolviera 401/403 para sustituir el escritorio por una vista de prohibición. El backend protegía la información, pero la ruta cliente no exigía sesión ni rol antes de montar el panel, y el E2E previo verificaba el 403 del endpoint en vez de la denegación de navegación.

Se eliminó el retorno anticipado de /admin y se movió su resolución después de la hidratación `/auth/me` de App. El nuevo componente frontend/src/pages/AdminRoute.tsx consulta `user.isOwner`: solo el Owner monta AdminScreen/CommandCenter; un creador o alumno recibe la vista traducida de acceso denegado sin lanzar consultas administrativas. La misma guarda se utiliza en la entrada `currentScreen === 'admin'`. Además, `useScreenHistory` queda desactivado para `/admin` para evitar que la hidratación de la sesión sustituya la URL protegida por `/`. El endpoint sigue exigiendo owner + 2FA en backend; la guarda de cliente solo reduce exposición de UI y no sustituye la autorización del servidor. La entrada anónima sigue mostrando AuthScreen y, tras el login, la hidratación vuelve a resolver /admin.

Se añadió frontend/src/test/route-authorization.test.tsx con seis contratos: usuario normal bloqueado, Owner permitido, revocación del Owner en vivo que desmonta el Command Center, creador no Owner bloqueado en Admin y los dos estados de Instructor para `canCreateCourses`. Se actualizó frontend/e2e/admin.spec.ts: un visitante anónimo que abre /admin recibe el formulario de autenticación sin llamadas administrativas; un alumno registrado recibe la denegación sin que ocurra ninguna petición `/api/v1/admin/*`. Las pruebas de backend existentes siguen acreditando los 401/403 y 2FA de los endpoints.

QA-14-003 pasa a EXISTING_NOT_RUN. FX-FRONTEND declara estados sintéticos in-memory y el contador de peticiones del E2E, sin credenciales/tokens/PII. Todos los tests permanecen NOT_RUN; no se ejecutó Vitest, Playwright, typecheck, lint, build ni GitHub Actions.

Conteo actualizado: 97 casos — 69 EXISTING_NOT_RUN, 17 TO_AUTHOR, 8 OWNER_DECISION_REQUIRED y 3 INDEPENDENT_REVIEW_REQUIRED. Fixtures: 27 — 13 EXISTING_SYNTHETIC_CANDIDATE, 10 TO_AUTHOR, 3 OWNER_DECISION_REQUIRED y 1 INDEPENDENT_REVIEW_REQUIRED.


## QA-16-002/003/004 — recorridos completos de aprendizaje, exámenes y Owner (2026-12-11)

### QA-16-002 — lección, práctica, persistencia y progreso

Se creó frontend/e2e/learning-complete-journey.spec.ts. El recorrido registra un alumno sintético, satisface el lesson gate, inicia una práctica de diez preguntas y captura en el navegador los cuerpos/respuestas POST de /quiz/start, /quiz/answer y /quiz/end. Exige un único session_id común, diez respuestas con contrato estructurado, un resumen de fin de sesión con diez preguntas y la suma de correctas derivada de las diez respuestas. Después consulta /progress/dashboard y /progress/skills desde el mismo contexto autenticado: el total de sesiones aumenta en uno, las preguntas contestadas en diez y la suma de practice_attempts en diez. La prueba enlaza UI, API y ledger de progreso; el oráculo del grading permanece en los tests de snapshot de backend. NOT_RUN.

### QA-16-003 — cadena de entrega y snapshots de placement/examen

Se creó frontend/e2e/placement-exam-snapshots.spec.ts con dos escenarios. Placement registra el id inicial del POST /placement/start y comprueba que cada uno de los veinte POST /placement/answer use exactamente el id entregado más recientemente; los veinte ids son únicos. El GET /placement/result del mismo session_id debe declarar total_questions=20, snapshot_status=frozen_v1 y evidence_eligible=true. El segundo escenario captura el conjunto completo de 65 ids de /exams/mock/start y el POST de entrega parcial: cada una de las tres respuestas pertenece al conjunto servido, sin duplicados, y el reporte declara 65 preguntas, 3 contestadas, 62 sin responder y snapshot_status=frozen_v1/evidence_eligible=true. Se reutilizan las regresiones backend existentes: backend/tests/integration/test_quiz.py muta la clave/skill tras la entrega de práctica; test_mock_exam.py muta correct_index y dominio después de servir el simulacro; test_track_exam.py muta respuesta, texto y skill y comprueba que la evidencia se atribuya al skill original. Los E2E de placement, mock y track siguen separados; no se presume que el E2E ejecute mutaciones de base de datos. NOT_RUN.

### QA-16-004 — Owner, billing y auditoría

Se revisó el recorrido frontend existente en frontend/e2e/admin.spec.ts: las pruebas de panel usan un /auth/me sintético con is_owner=true exclusivamente en el navegador E2E, el usuario concede un plan y el panel Ingresos revisa un conflicto de provider-event con operaciones externas stubbed; el visitante/anónimo y el alumno se mantienen cubiertos por QA-14-003. Se creó backend/tests/integration/test_admin_owner_journey.py: con owner2fa un grant_plan actualiza la cuenta y produce exactamente el evento administrativo esperado en la base y en GET /admin/action-log (actor, destino, razón, tier/days); los actores `user` y `owner` sin 2FA reciben 403 y no producen ni entitlement ni evento de auditoría. Se enlazan además test_admin_users.py (ficha `view`, registro ordenado y denegación del action log) y test_admin_user_actions.py (motivo obligatorio, no-owner/2FA, y cinco acciones con audit log). El helper sintético de E2E no altera la autorización del servidor: owner+2FA sigue comprobándose con integración backend. NOT_RUN.

QA-16-002, QA-16-003 y QA-16-004 pasan a EXISTING_NOT_RUN. FX-ADAPTIVE y FX-ADMIN se amplían con los datos/actores sintéticos; no se crea un nuevo fixture global ni se mezcla información real. Todos los E2E y backend tests permanecen NOT_RUN: no se ejecutó Playwright, pytest, validators, typecheck, lint, build, DB audit, migración ni GitHub Actions.

Conteo actualizado: 97 casos — 72 EXISTING_NOT_RUN, 14 TO_AUTHOR, 8 OWNER_DECISION_REQUIRED y 3 INDEPENDENT_REVIEW_REQUIRED. Fixtures: 27 — 13 EXISTING_SYNTHETIC_CANDIDATE, 10 TO_AUTHOR, 3 OWNER_DECISION_REQUIRED y 1 INDEPENDENT_REVIEW_REQUIRED.


## QA-16 — recorridos completos de aprendizaje, exámenes y administración (2026-12-11)

La reconciliación de la rama encontró artefactos de journey añadidos después del ancla anterior que aún figuraban como `TO_AUTHOR` en el catálogo. Se inspeccionaron los contratos y se reutilizaron; no se crearon suites duplicadas.

- **QA-16-002 — aprendizaje:** `frontend/e2e/learning-complete-journey.spec.ts` registra una identidad desechable, marca una lección como vista, ejecuta una sesión de práctica de diez preguntas y observa las llamadas reales `/quiz/start`, diez `/quiz/answer` y `/quiz/end`. Comprueba un único `session_id`, resultados por respuesta, total final y deltas persistidos exactos en dashboard y skill practice attempts. Es cobertura E2E escrita, no ejecutada.
- **QA-16-003 — placement/examen:** `frontend/e2e/placement-exam-snapshots.spec.ts` comprueba veinte IDs de placement entregados secuencialmente y un snapshot `frozen_v1`; el simulacro usa una entrega congelada de 65 preguntas, envía solo IDs entregados y verifica 3 contestadas/62 sin contestar, resultado y elegibilidad. Esto acredita integridad del snapshot y persistencia del resultado. La cobertura backend existente en `backend/tests/integration/test_mock_exam.py` y `backend/tests/integration/test_track_exam.py` añade expiración (se puntúa y queda `expired`), ausencia de certificado en un examen final expirado, rechazo de doble submit (`409`), lectura inmutable del reporte y aislamiento de intentos de otros usuarios. **No** acredita reanudación del intento activo tras recargar/cerrar el navegador: el router inspeccionado expone lectura de resultado solo cuando ya existe `report` y no ofrece una ruta para recuperar un intento `in_progress`.
- **QA-16-004 — Owner/admin:** `frontend/e2e/admin.spec.ts` cubre búsqueda de usuario, regalo de plan y revisión de conflicto de billing con respuestas administrativas sintéticas, sin efectos externos. `backend/tests/integration/test_admin_owner_journey.py` añade el recorrido persistido: Owner+2FA concede un plan sintético y el mismo evento aparece en `AdminActionLog` y en la lectura del registro; usuario no Owner y Owner sin 2FA reciben 403 y no dejan entitlement ni audit event. La UI mockeada no sustituye la prueba backend.
- QA-16-001 onboarding continúa como cobertura existente independiente.

Los tres casos 002/003/004 pasan a `EXISTING_NOT_RUN`; los artefactos y fixtures son sintéticos y no incluyen PII real, credenciales live ni llamadas a proveedores. La matriz conserva separados los límites de browser, API, persistencia y 2FA. La extensión pendiente de QA-16 ya no es timeout ni doble finalización: esas garantías tienen regresiones backend existentes. La brecha funcional/evidencial concreta es la recuperación del intento activo tras recarga o cierre del navegador. No se debe inventar un endpoint ni un contrato de reanudación en QA; registrar la ausencia como gap de producto y esperar decisión explícita sobre si los intentos deben ser reanudables, qué estado se conserva y cómo se controla la expiración. Ningún test, Playwright, typecheck, lint, build, auditoría, migración ni workflow se ejecutó.

Conteo actualizado: **97 casos — 72 EXISTING_NOT_RUN / 14 TO_AUTHOR / 8 OWNER_DECISION_REQUIRED / 3 INDEPENDENT_REVIEW_REQUIRED**. Fixtures: **27 — 13 EXISTING_SYNTHETIC_CANDIDATE / 10 TO_AUTHOR / 3 OWNER_DECISION_REQUIRED / 1 INDEPENDENT_REVIEW_REQUIRED**.


## QA-18-004 — viewport móvil y controles táctiles (2026-12-11)

Se creó `frontend/e2e/mobile-viewport-accessibility.spec.ts` con tres contextos Chromium móviles/táctiles independientes: 320×640 portrait compacto, 390×844 portrait y 844×390 landscape. Cada recorrido abre el registro, comprueba ausencia de overflow horizontal, tamaño de texto de inputs ≥16 px, CTA principal ≥44 px, meta viewport con `viewport-fit=cover` y declaración del token `--safe-bottom`; enfoca el primer campo y verifica que permanece dentro del viewport de layout, registra una identidad desechable y repite la comprobación de overflow en Hoy.

El contrato evita afirmar que Playwright emula un teclado virtual real o valores físicos no nulos de notch/home-indicator. Tampoco certifica un WebView Capacitor. QA-18-004 pasa a `EXISTING_NOT_RUN`. QA-18-001 ya tiene el recorrido PWA offline/IndexedDB/reconexión en `frontend/e2e/offline.spec.ts`, también `NOT_RUN`. QA-18-002 Android y QA-18-003 iOS siguen `TO_AUTHOR`: no se encontró una suite instrumentada Android ni un test target XCTest/XCUITest en la inspección actual; se necesita construir el harness nativo antes de afirmar cobertura de instalación, back/resume y permisos Push. La prueba de viewport no sustituye esa matriz.

Conteo actualizado: **97 casos — 73 EXISTING_NOT_RUN / 13 TO_AUTHOR / 8 OWNER_DECISION_REQUIRED / 3 INDEPENDENT_REVIEW_REQUIRED**. Fixtures: **27 — 13 EXISTING_SYNTHETIC_CANDIDATE / 10 TO_AUTHOR / 3 OWNER_DECISION_REQUIRED / 1 INDEPENDENT_REVIEW_REQUIRED**. Ningún test fue ejecutado.


## QA-18-002 — Android native entry-point instrumentation (2026-12-11, parcial)

La inspección de `frontend/android/app/build.gradle` confirmó que ya están declarados `testInstrumentationRunner`, AndroidX JUnit y Espresso; no había ficheros de pruebas bajo `app/src/androidTest`. Se creó `frontend/android/app/src/androidTest/java/app/whetzy/NativeEntryPointTest.java` con cuatro contratos instrumentados: lanzamiento de `MainActivity`, resolución del esquema `whetzy://`, y resolución de enlaces HTTPS para `whetzy.com` y `www.whetzy.com`. Los intent filters reales están en `AndroidManifest.xml`; el test consulta PackageManager y no hace red ni invoca servicios externos.

QA-18-002 permanece `TO_AUTHOR`: este primer slice no cubre todavía system back, transición background/foreground, reanudación después de process death, permiso PushNotifications (grant/deny/permanently denied), teclado ni safe-area real. No se afirma que `autoVerify` haya sido validado contra Digital Asset Links. La inspección de `frontend/ios/App/App.xcodeproj/project.pbxproj` mostró un único target de aplicación y ningún target XCTest/XCUITest; no se añadió un fichero de test iOS huérfano que Xcode no compilaría. Crear ese target y definir el harness iOS queda como trabajo explícito. La suite Android tampoco se ha compilado ni ejecutado.


## QA-16 — timed exam: expiry, partial submit, idempotency and reconnect gap (2026-12-11)

### Existing contracts now linked

Los endpoints de mock y track crean el intento en servidor con `question_ids`, `question_snapshots`, `started_at`, `expires_at`, `duration_minutes` y `status=in_progress`. Las regresiones existentes comprueban que el deadline se calcula en servidor, un submit tardío se califica pero queda `expired`, una sesión expirada de track no obtiene certificado y un segundo submit recibe 409. El mock también comprueba que un informe ya finalizado se vuelve a leer idéntico mediante GET y no puede rescoring. Se extendió `backend/tests/integration/test_mock_exam.py` con un recorrido tardío integrado: cambia expires_at a pasado, somete una respuesta vacía, comprueba estado expired, rechaza un segundo submit con 409 y recupera mediante GET el mismo reporte inmutable. Se amplió `backend/tests/integration/test_track_exam.py` para exigir 409 ante un segundo envío de una final ya expirada. Ambos cambios están NOT_RUN.

### QA-16-005 — implementación y contratos de recuperación escritos; NOT_RUN

Se implementó persistencia de progreso en `mock_exam_attempts`: `saved_answers`, `current_index` y `progress_version`, mediante la migración `20261211_exam_progress` (down_revision `20261130_admin_failure_audit`). El downgrade se protege: si un intento contiene progreso versionado o índice no inicial, se niega a descartar trabajo del alumno. Los valores existentes se inicializan vacíos/0 sin modificar deadlines ni snapshots históricos.

El router añade tres contratos autenticados:
- `GET /exams/mock/active?track_id=...&kind=certification|certifying`: recupera el último intento propio en curso para ese track/tipo.
- `GET /exams/track/active?kind=track_final&track_id=...` o `kind=test_out&module_id=...`: recupera el último intento propio en curso.
- `PUT /exams/attempts/{attempt_id}/progress`: reemplazo completo de respuestas e índice con `expected_version`; bloquea fila en DB, verifica propiedad, estado, deadline, snapshot, IDs entregados e índice, e incrementa versión. Conflicto de versión = 409; intento ajeno = 404; payload/índice inválido = 422.

Las respuestas de start/resume incluyen respuestas guardadas, índice y versión, además de conservar el mismo `attempt_id`, snapshot y `expires_at` original. No se genera un intento nuevo ni se extiende el reloj al reanudar. Las pantallas MockExam y TrackExam restauran el estado desde el servidor; cada selección/navegación encola un guardado serializado y el submit espera la cola antes de enviar el mapa actual. Los wrappers y el hook comparten contratos versionados.

Pruebas escritas (todas `NOT_RUN`):
- `backend/tests/integration/test_exam_resume.py`: seis escenarios sintéticos para mock, track final y test-out; snapshot/deadline, respuestas/índice, ownership, conflicto de versión, IDs no entregados, índice fuera de rango, índices de respuesta negativos/booleanos y bloqueo tras submit.
- `frontend/src/test/hooks.useTimedExam.test.tsx`: restauración y orden de guardados/versiones.
- `frontend/src/test/api.wrappers.test.ts`: método, ruta y cuerpo de los tres wrappers nuevos.
- `frontend/e2e/timed-exam-recovery.spec.ts`: reload real del navegador para mock y track final, con mismo attempt ID/deadline/preguntas y respuesta seleccionada recuperada.

Límites explícitos: el E2E de navegador cubre mock y track final; test-out queda cubierto en integración backend por lookup mediante module_id, pero falta un recorrido E2E específico de test-out. El backend admite `kind=certifying`; la suite de recuperación no inicia todavía un examen certificador con paywall/compra. La API elige el intento en curso más reciente para el filtro solicitado; si existen varios intentos históricos activos del mismo tipo/track, no ofrece un selector de intento en UI. El guardado serializado evita reordenamiento dentro de una pestaña; `expected_version` rechaza escrituras obsoletas de otra pestaña en lugar de fusionarlas. La garantía de recuperación cubre progreso cuya escritura fue confirmada por el servidor: no hay todavía un outbox local/offline, por lo que una selección cuyo PUT falle o siga en vuelo no se garantiza tras un hard reload. El E2E usa la sesión autenticada existente; la reautenticación tras logout se cubre por el límite de ownership del backend, no por un journey de login/logout en navegador. No se ha ejecutado build, migración, test ni workflow, por lo que sintaxis, compatibilidad de esquema y comportamiento siguen pendientes de la fase final.
Conteo actualizado tras implementar QA-16-005: 98 casos — 74 `EXISTING_NOT_RUN`, 13 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED` y 3 `INDEPENDENT_REVIEW_REQUIRED`. Fixtures: 27 — 13 `EXISTING_SYNTHETIC_CANDIDATE`, 10 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED` y 1 `INDEPENDENT_REVIEW_REQUIRED`.


## QA-18-002 — Android Activity lifecycle slice (2026-12-11, parcial)

La suite Android existente ya tenía AndroidJUnitRunner, AndroidX JUnit y Espresso; se añadió explícitamente `androidx.test:core 1.6.1` para usar `ActivityScenario`. Se creó `frontend/android/app/src/androidTest/java/app/whetzy/NativeLifecycleTest.java`: lanza `MainActivity`, mueve el host a `CREATED`, lo devuelve a `RESUMED`, fuerza `recreate()` y exige ventana activa y lifecycle `RESUMED`. Esto prueba el ciclo del Activity nativo, no la recuperación del estado JavaScript de una pantalla tras process death. El test no se ha compilado ni ejecutado.

El back button está cubierto por `frontend/src/test/screenHistory.android.test.ts` mediante el contrato del plugin simulado: historial → `history.back()`, sin historial → `App.exitApp()`, listener único y cleanup. Todavía no existe evidencia de integración en una WebView Android real; no se añade un test instrumental que afirme ese comportamiento sin un harness que observe el evento JS y el historial de la WebView.

**Push nativo no es una capacidad implementada actualmente.** `usePushNotifications.ts` usa Service Worker/PushManager Web Push; el RUNBOOK declara que Android WebView no lo ofrece y que FCM/`google-services.json`/plugin nativo siguen sin cablear. El manifest inspeccionado solo declara INTERNET y no incluye `POST_NOTIFICATIONS`. Por tanto, QA-18-002 no debe probar grant/deny de una función inexistente ni añadir permisos de sistema como parte de una suite de pruebas: la aceptación de notificaciones nativas queda condicionada a la implementación real de FCM y a su decisión de producto.

QA-18-002 permanece `TO_AUTHOR` por la integración de system back en WebView y la evidencia de dispositivos reales. QA-18-003 iOS sigue `TO_AUTHOR`: el proyecto Xcode conserva un solo target App y no hay XCTest/XCUITest target. No se crea un fichero de test iOS huérfano.


## QA-19 — rendimiento y carga (2026-12-11, autoría parcial)

Se inspeccionó el baseline antiguo `backend/tests/load/baseline.js`: no se reutiliza porque el source contiene quoting duplicado, rutas que no coinciden con el router actual y llamadas a tutor/proveedor real dentro de una carga general. Se crearon workloads nuevos con guardas explícitas:

- `api_latency.js`: 10 VUs, 1m ramp / 3m hold / 1m ramp-down; solo GET read-only de health/live, health/ready, content/tracks y glossary/track01. Registra p50/p95/p99, latencia por ruta y errores.
- `db_pool_saturation.js`: 40 VUs con 30s ramp + 2m hold + 30s ramp-down y probe de recuperación de 1 VU a partir de 3m. Solo readiness y public tracks; no crea jobs, pagos, sesiones ni llamadas LLM. No afirma que 40 VUs saturen todos los tamaños de pool.
- Ambos scripts exigen `BASE_URL`, `WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY` y entorno `local-disposable` o `isolated-staging` con hostname exacto. Rechazan `*.whetzy.com`, Railway y Render.
- `tutor_budget.js` permite solo localhost, cinco llamadas, token de usuario Plus desechable y pregunta sintética no reservada. `fake_openai_server.py` escucha solo en 127.0.0.1, exige la clave `qa-local-fake` y devuelve uso fijo 128/32/160 tokens sin persistir prompt ni llamar a terceros. `tutor_budget_report.sql` agrega latencia, tokens y coste verificable de `llm_calls`, junto con el ledger `tutor_usage`.
- El catálogo `backend/data/llm_prices.json` está vacío: coste se conserva como NULL, no como cero/estimación. No hay presupuesto por operación aprobado por Owner; QA-19-003 permanece `TO_AUTHOR` hasta disponer de precio verificable y límites aprobados.
- QA-19-004 ya tiene `frontend/e2e/perf-budget.spec.ts` para LCP/load fallback y DOM interactive en dev server. El acceptance se corrigió para no afirmar que hoy mida INP, CLS o memoria; esos presupuestos de dispositivo real siguen pendientes.

QA-19-001 y QA-19-002 pasan a `EXISTING_NOT_RUN`. QA-19-003 sigue `TO_AUTHOR` por falta de precio verificable y decisión Owner. QA-19-004 sigue `EXISTING_NOT_RUN`. FX-PERFORMANCE pasa a `EXISTING_SYNTHETIC_CANDIDATE`. No se ejecutó k6, fake provider, SQL, benchmark, build ni test.

## 11. Construction update — 2026-12-12 (QA-18 / QA-20)

### QA-18 — native harness boundary

- Android `MainActivity` remains a minimal `BridgeActivity` subclass. The existing `NativeLifecycleTest` covers ActivityScenario launch, foreground/background lifecycle transition and recreation only.
- The inspected native project does not yet expose a verified app-level WebView navigation/back contract. No system-back assertion was added by guessing Capacitor internals or assuming how the installed App plugin dispatches history.
- The iOS Xcode project currently declares one application target; no XCTest/XCUITest target or test bundle is present in the project file. Do not invent an unattached test target.
- Native push remains deferred: the web hook uses Service Worker + PushManager + VAPID. The generated Android project references the Capacitor push plugin, but the inspected app manifest/configuration does not establish a working FCM registration path or checked-in Firebase configuration. Do not add a native permission test until native push is actually wired.
- QA-18 remains open. Next valid work is to author an explicit platform acceptance contract and later add tests only against a real, configured Android/iOS harness.

### QA-20 — static provenance preflight authored, full assurance still open

- Added `scripts/check_supply_chain_provenance.py`. It reads npm lock metadata, exact-pinned direct Python requirements, all nested GitHub workflow action references and tracked text files for a narrow set of recognizable credential formats. It does not install packages, contact registries, query vulnerability databases, generate an SBOM or execute tests.
- The npm lockfile inspection covered 392 package-map entries; all non-root package entries had version, license, HTTPS resolution and SHA-512 integrity metadata in the inspected branch snapshot.
- Added six synthetic regressions in `tests/test_supply_chain_provenance.py` and fixture bytes in `tests/fixtures/supply_chain/provenance_cases.json`. The cases cover valid metadata, missing npm license, non-exact Python requirements, mutable GitHub Action tags, recognizable credential shapes and safe environment-variable references.
- Wired the read-only preflight into the CI preflight step and the new test module into the WAOS regression list. Construction commits use `[skip ci]`; this wiring has not been triggered or executed.
- QA-20-005 is `EXISTING_NOT_RUN`. QA-20-004 remains `TO_AUTHOR`: `backend/requirements.txt` pins direct dependencies only; there is no Python transitive lockfile; no complete npm+Python SBOM is generated; license metadata is not independently checked against upstream legal terms; the credential patterns are not a history-aware secret scanner; and action coverage still needs independent reconciliation against every workflow in the final tree.
- The preflight deliberately reports `complete: false`; its success must never be represented as a clean vulnerability audit, complete SBOM, or supply-chain certification.

All QA-18/QA-20 artifacts remain NOT_RUN. No Android/iOS sync, dependency installation, package audit, SBOM generation, tests, builds, migration, SQL, benchmark, or workflow execution was performed.

## 12. Construction update — 2026-12-12 (QA-20 lock/SBOM)

- Added `docs/testing/QA-20_SUPPLY_CHAIN.md` defining the Python transitive-lock migration, lock consumers, dual SBOM generation, license review, vulnerability evidence and history-aware secret-scanning contract.
- Researched the lock resolver choice. `pip-tools==7.6.2` is the current pinned candidate for compiling the existing direct input to a hash-bearing requirements lock. It is not added as an application dependency. The lock itself is deliberately not fabricated: resolution and artifact-hash collection require the deferred resolver run in the target Python/Linux environment. The proposed process must first reconcile the existing CI-only unpinned tools and Docker/CI consumers.
- Rejected native `pip lock` as the sole contract for now because upstream labels it experimental and says the generated lock is only guaranteed for the Python version/platform on which it is made.
- Added `scripts/check_sbom_provenance.py`. The offline checker validates CycloneDX metadata, generator identity/version, ISO-8601 timestamp, component PackageURLs, exact versions, license evidence, unique references, full dependency nodes and non-dangling relationships. It compares all npm/PyPI package identities to their corresponding frozen lock inventory and requires SHA-256 hashes for every package in the Python lock.
- The checker defaults to missing final artifacts as `INCOMPLETE` with a zero exit status, so construction CI does not misrepresent missing evidence as a pass. The release gate must use `--require-complete` once the Python lock and both generated SBOMs exist.
- Added eleven synthetic SBOM/lock regression tests in `tests/test_sbom_provenance.py` and `tests/fixtures/supply_chain/cyclonedx_pair_cases.json`. The pair fixture is not a real Whetzy SBOM and its package metadata is deliberately synthetic.
- CI now includes the nonblocking SBOM preflight and the synthetic test module in its regression list. All construction commits use `[skip ci]`; no workflows have been triggered by this work.
- Official generation plan: npm `npm sbom --sbom-format=cyclonedx --package-lock-only --sbom-type=application`; Python `cyclonedx-py requirements backend/requirements.lock --sv 1.6 --of JSON --output-reproducible`. These commands are documented for the final evidence phase only and have not been run.
- Added `scripts/check_secret_history.py`, `tests/test_secret_history_scan.py` and `tests/fixtures/supply_chain/secret_history_cases.json`. The wrapper pins Gitleaks v8.30.1, checks the binary version and requests `git log -p` over `--all` refs with `--redact`. Its current CLI invocation streams redacted JSON to stdout and does not persist a report artifact. The CI job checks out `fetch-depth: 0`, downloads the official Linux x64 archive, verifies its published SHA-256, extracts the binary and invokes the wrapper. Synthetic tests mock subprocess calls only. No binary has been downloaded and no history scan has been run.
- Gitleaks upstream marks the project feature-complete and says future releases will be security patches only, while directing future development to Betterleaks. Version 8.30.1 is therefore a provisional pinned choice; reassess before an upgrade rather than treating it as a long-term tool commitment.
- QA-20-007 is `EXISTING_NOT_RUN`; QA-20-004 remains `TO_AUTHOR` until real Python lock/SBOM artifacts, complete license evidence, history scan results and finding dispositions exist.
- Added `scripts/export_license_review.py` and `tests/test_license_review_queue.py`. The offline exporter converts the licenses in both CycloneDX SBOMs into a deterministic pending human-review queue; SPDX IDs/expressions remain pending, while custom names, `NONE`, `NOASSERTION` and missing declarations require manual review. It never approves a license or declares legal compatibility. CI preflight tolerates absent final SBOMs and the regression module is included in the deferred test list. QA-20-008 is `EXISTING_NOT_RUN`; real queue output remains unavailable until both production candidate SBOMs are generated.
- QA-20-006 now represents the pairwise SBOM-to-lock acceptance contract. QA-20-004 remains `TO_AUTHOR` until the real Python lock, real SBOM pair, complete license evidence and history-aware secret scan exist.

**Updated catalog:** 102 cases = 80 `EXISTING_NOT_RUN`, 11 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 27 fixtures = 14 `EXISTING_SYNTHETIC_CANDIDATE`, 9 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. Every execution status remains `NOT_RUN`.

No dependency resolution, install, SBOM generation, vulnerability audit, license scan, secret scan, test, build, migration, SQL, benchmark or workflow was executed. The Gitleaks download, checksum verification and history scan are defined in CI but remain unexecuted under deferred validation.

## 13. Construction update — 2026-12-12 (QA-21 backup/restore safety)

- Hardened `scripts/db_backup.sh`: custom-format archive is first written to a same-directory temporary file, parsed via `pg_restore --list`, hashed with SHA-256, then published without overwriting an existing archive or sidecar. `umask 077` gives owner-only permissions; failed dump/archive validation cleans temporary files and does not publish an incomplete backup.
- Hardened `scripts/db_restore.sh`: target database is explicit and must differ from `DB_NAME`; existing SHA-256 sidecars are verified before any database connection, legacy sidecar-less archives are explicitly warned; target must have no user relations, functions, types or non-default schemas; restore uses `--exit-on-error --single-transaction`; post-restore `users` verification is only reached after success.
- Restricted destructive `scripts/db_restore_test.sh` to explicit `WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY`, loopback host and local port 5433. It creates uniquely named temporary databases, compares six core table row counts and requires a truncated archive to fail with no user objects left behind. It does not claim row-level checksums or full application invariants.
- Added stub-only shell harnesses `scripts/test_db_backup_atomicity.sh` and `scripts/test_db_restore_error_handling.sh`, included under the CI shell-contract step. They use fake `pg_dump`, `pg_restore` and `psql` executables and do not connect to a database. The restore harness now proves checksum mismatch fails before any psql call and the destructive smoke refuses missing acknowledgement, remote/non-loopback hosts and non-local ports before connecting. Both remain NOT_RUN.
- Added synthetic metadata fixture `tests/fixtures/operations/restore_contracts.json` and `tests/test_recovery_runbook_contract.py` for static rollback guidance, local-only smoke guards and recovery contract assertions. These remain NOT_RUN.
- Replaced the unsafe production runbook instruction to issue a generic `alembic downgrade -1` with migration-specific review, schema-compatibility assessment, isolated restoration and explicit Owner authorization. The runbook now distinguishes historical restore log evidence from the revised NOT_RUN safeguards.
- Added `docs/testing/operations/rollback-drill.md`. It defines a staged rehearsal and evidence record for candidate/last-good SHA, deployment IDs, Alembic revisions, backup checksum, row counts, migration-specific invariants and Owner/reviewer decisions. No rehearsal was performed; RPO/RTO remain unapproved.
- QA-21-005 covers atomic backup publication and QA-21-006 covers restore checksum/target/transaction contracts; QA-21-007 guards governed rollback documentation. QA-21-003 remains TO_AUTHOR for the actual isolated staging rehearsal, and QA-21-004 remains TO_AUTHOR pending a concrete notification channel and operational alert integration.
- FX-OPS now has synthetic fixture bytes and is an EXISTING_SYNTHETIC_CANDIDATE. Actual database dump/restore, checksums against a live backup, staging rollback, recovery cutover and production procedures remain unexecuted.

**Updated catalog:** 105 cases = 83 `EXISTING_NOT_RUN`, 11 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 27 fixtures = 15 `EXISTING_SYNTHETIC_CANDIDATE`, 8 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. Every execution status remains `NOT_RUN`.

No tests, shell scripts, database commands, migrations, backup/restore, build, audit, staging drill or workflow were executed.

## 14. Construction update — 2026-12-12 (QA-22 analytics and unit economics)

- Inspected the existing analytics service, ingestion endpoint, User and UserSkillState models, webhook handlers and payment-provider event models.
- Added a shared `_business_user_filters()` rule in `backend/app/services/analytics.py`: user-level business analytics include only `is_internal=false` and `role != owner`.
- Applied the eligibility rule to funnel registrations and first-quiz events, D1/D7/D30 cohort queries, CURR/engagement sessions, D35 eligible cohorts and subscription-start events, current-payer activity, skill mastery, H4 unseen first-attempt evaluation and user-linked conversion steps.
- Updated `POST /api/v1/analytics/client-events` to discard new client-event batches from internal accounts and the Owner before writing the still-anonymous aggregate row. Normal events continue to be stored without `user_id` or IP under ADR-68. Historic anonymous events cannot be attributed retroactively and have not been rewritten; pre-guard anonymous visit totals may therefore include internal/Owner traffic. User exclusion is evaluated from current account state, not an immutable event-time snapshot, so toggling `is_internal` can retroactively change historical aggregates.
- Added `tests/fixtures/analytics/business_kpi_exclusions.json` and `backend/tests/integration/test_analytics_business_exclusions.py`. The synthetic fixture covers external/internal/Owner cohorts, D1/D7/D30, D35, UTC day activity, 31-minute sessions, mastery and anonymous checkout events. Two integration tests assert the exclusions and anonymity contracts. Both remain NOT_RUN.
- Added `docs/testing/QA-22_ANALYTICS_AND_ECONOMICS.md` and indexed it in `docs/README.md` and `docs/INVENTARIO_DOCS.md`. The document records source, numerator/denominator, timezone/window, exclusion and freshness limitations for the current metric family.
- Confirmed that the payment-event models are not a financial ledger: `PaddleEvent` records identity/type/entity/time for deduplication and ordering; `BillingProviderEvent` records minimal event identity and review status without raw payload or monetary fields. The inspected Paddle transaction path grants certification entitlement but does not persist gross/tax/fee/net amounts; the refund path revokes access but does not write actual refunded money. `subscription_started` is an entitlement event, not settlement proof.
- QA-22-002 therefore remains TO_AUTHOR until a durable, provider-backed transaction/adjustment/settlement ledger exists with currency, integer minor-unit amounts, actual fees/refunds/chargebacks, settlement references and approved accounting semantics. No revenue, MRR, net-receipt or unit-economics amounts have been inferred from premium entitlements, price IDs or legacy percentage defaults.
- QA-22-003 remains OWNER_DECISION_REQUIRED. Current `sample_too_small` flags for survey/D35 and minimum FX samples do not suppress exact counts. No privacy threshold, complementary suppression or differencing policy has been invented.
- QA-22-001 and QA-22-004 are EXISTING_NOT_RUN. FX-ANALYTICS remains TO_AUTHOR because a financial reconciliation fixture cannot truthfully exist before the money ledger contract is implemented.

**Updated catalog:** 106 cases = 85 `EXISTING_NOT_RUN`, 10 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 27 fixtures = 15 `EXISTING_SYNTHETIC_CANDIDATE`, 8 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. Every execution status remains `NOT_RUN`.

No tests, SQL, database mutation, provider call, financial statement retrieval, build, audit, dependency install, migration, benchmark or workflow was executed.

## 12. Construction update — 2026-12-13 (QA-23 Owner action replay)

### Privileged account-action replay boundary

- Inspected the central account-action route `POST /api/v1/admin/users/{user_id}/actions/{action}`. Before this change it validated Owner + 2FA and wrote an audit row, but it had no server-enforced idempotency key.
- Added a mandatory UUIDv4 `Idempotency-Key` for that route. The server requires the authenticated Owner token to carry a live `sid`; the fingerprint binds Owner ID, session ID, target user ID, action and canonical request body.
- Added `actor_session_id`, `idempotency_key` and `request_fingerprint` to `AdminActionLog`, with a partial unique index for non-NULL keys. The migration is evidence-preserving on downgrade and uses Alembic batch mode for SQLite/PostgreSQL portability.
- A successful identical retry from the same Owner session returns the stored success payload with `replayed=true`; it does not reapply the business transition. Reusing the key for another payload, target, action or session returns 409. An unresolved `pending` action returns `action_outcome_unknown`; the system does not automatically retry potentially external side effects.
- Failed validation/action attempts and replay/reuse attempts produce minimal audit events. The legacy Owner access token without a session `sid` is rejected for this reserved account-mutation route; read-only Owner routes retain their existing compatibility.
- The frontend now requires callers to pass the same key on a retry. `UsersPanel` freezes the request body and key after the first submit, keeps them across failures, and clears them only after the idempotent result and the subsequent detail refresh succeed. This avoids generating a new key after a server commit followed by a frontend read failure.
- Added five backend integration contracts in `backend/tests/integration/test_owner_action_replay.py`: same-session replay, changed-body/session key collision, cookie CSRF Origin denial, legacy session-less token denial and non-UUIDv4 rejection. Added frontend wrapper coverage and a protected-migration downgrade contract. Existing Owner journey and audit-context tests now use the session-bound Owner fixture / UUIDv4 header.
- All new and modified tests remain NOT_RUN. No PostgreSQL concurrency rehearsal, database migration, build, frontend test, backend test, browser test, CI workflow or scanner was executed.

### Scope boundary still open — QA-23-005

The new idempotency contract covers the central user-account action route only. Static route inspection found additional privileged mutations outside that endpoint, including GDPR deletion cancellation, billing-event review, referral clawback, promo-batch generation, email test delivery, instructor course/payout status updates, moderation report resolution and ML checkpoint rollback. Some already have one-way status conflicts, but that is not proof of uniform replay/concurrency safety. QA-23-005 remains TO_AUTHOR to inventory and specify each route's replay semantics, including concurrent duplicates and external side effects. Read-only content-studio validate/diff endpoints are not mutations and are excluded.

**Updated QA catalogue:** 107 cases = 86 `EXISTING_NOT_RUN`, 10 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 27 fixtures = 15 `EXISTING_SYNTHETIC_CANDIDATE`, 8 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. QA-23-003 is `EXISTING_NOT_RUN`; QA-23-005 remains `TO_AUTHOR`. All execution_status values remain NOT_RUN.



## 15. Construction update — 2026-12-14 (QA-02 domain-state properties)

- Added `backend/tests/fixtures/domain_state_properties.json` with eight deterministic synthetic pre-states across practice, duel, test-out and placement; correct/wrong/declared-unknown outcomes; mastery and Elo ranges; and new/review FSRS states.
- Added `backend/tests/unit/test_domain_state_properties.py`. It checks exact counter deltas, bounded mastery/probabilities, item-Elo behavior for explicit unknowns, deterministic immutable replay, tampering detection and fail-closed invalid snapshot metadata. This is finite property-style parametrization, not Hypothesis fuzzing.
- Added `backend/tests/integration/test_quiz_transition_properties.py`. It checks same-event replay without repeated response/XP/session/mastery effects, rejects cross-user event reuse without answer/explanation leakage, and injects a post-mutation/pre-commit failure to verify rollback through the request-scoped database dependency from a fresh session.
- QA-02-004 changes from `TO_AUTHOR` to `EXISTING_NOT_RUN`; execution status stays `NOT_RUN`. Existing quiz/event suites remain supporting authorization and replay evidence. No test, build, typecheck, lint, validator, migration, audit, provider, benchmark or workflow was executed.
- QA-21-004 remains `TO_AUTHOR`: no notification channel is declared or integrated. Do not invent a destination, delivery guarantee or alert SLA; author the operational alert test only after a concrete channel/integration contract exists.

**Updated catalog:** 107 cases = 87 `EXISTING_NOT_RUN`, 9 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 28 fixtures remain catalogued. All execution status values remain `NOT_RUN`.


## 16. Construction update — 2026-12-14 (QA-01 ADR/code lineage, partial)

- Added `docs/testing/QA-01_LINEAGE.md`, pinned to inspected branch HEAD `928019f63196c67764ea50c3c746188d0b87562f`. It maps four critical domains: Owner/admin authentication, adaptive evidence/replay, anonymous client analytics and Owner-controlled PR integration.
- Each mapped row identifies its decision or authority, implementation symbol/path, API/UI consumer, supporting test case and current evidence limitation. Admin mutation idempotency is deliberately labeled as a QA contract without an ADR-specific decision found in the inspected `docs/DECISIONS.md`; no ADR number was invented.
- QA-01-004 remains `TO_AUTHOR`: this is a partial sample, not a census of all material claims across README, API, architecture, RUNBOOK, roadmap, ledger and release documentation. Unmapped domains must be marked as gaps, not silently treated as covered.
- QA-02-004 remains `EXISTING_NOT_RUN` after authoring finite synthetic adaptive transition, replay, cross-user and rollback properties. The email provider outcome taxonomy for QA-23-005 also remains authored only.
- Updated the docs inventory and navigation. The catalog still has 107 cases: 88 `EXISTING_NOT_RUN`, 8 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`; 28 fixtures: 16 `EXISTING_SYNTHETIC_CANDIDATE`, 8 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. All tests remain `NOT_RUN`.

No tests, builds, typecheck, lint, documentation validator, catalog validator, migration, audit, provider, benchmark, scanner or workflow was executed.


## 17. Construction update — 2026-12-14 (QA-18-002 Android instrumentation reconciliation)

- Confirmed that `NativeEntryPointTest.java` is present and covers native `MainActivity` launch plus manifest resolution for `whetzy://`, `https://whetzy.com` and `https://www.whetzy.com`.
- Confirmed that `NativeLifecycleTest.java` is present and covers Activity `CREATED → RESUMED`, recreation and a live host window.
- Both suites are Android instrumentation source and remain `NOT_RUN`; no build, emulator, simulator or physical device was used. QA-18-002 is reconciled to `EXISTING_NOT_RUN` for this narrowly defined contract.
- Android Capacitor WebView back behavior, process-death state restoration, physical keyboard and non-zero safe-area behavior remain open. Native FCM is not integrated; no push permission test is invented. QA-18-003 iOS remains `TO_AUTHOR` without an XCTest/XCUITest target, and FX-MOBILE remains `TO_AUTHOR` for the wider device matrix.
- Current case catalogue: 107 cases = 89 `EXISTING_NOT_RUN`, 7 `TO_AUTHOR`, 8 `OWNER_DECISION_REQUIRED`, 3 `INDEPENDENT_REVIEW_REQUIRED`. Fixture catalogue remains 28 contracts = 16 `EXISTING_SYNTHETIC_CANDIDATE`, 8 `TO_AUTHOR`, 3 `OWNER_DECISION_REQUIRED`, 1 `INDEPENDENT_REVIEW_REQUIRED`. All execution statuses remain `NOT_RUN`.

No tests, builds, typecheck, lint, validator, migration, audit, scanner, provider, benchmark or workflow was executed.
