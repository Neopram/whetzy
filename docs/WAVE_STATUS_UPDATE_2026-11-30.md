# Whetzy — reconciliación de oleadas y capacidades

**Corte:** 2026-11-30  
**Repositorio:** `Neopram/whetzy`  
**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489) — abierta, draft, sin merge  
**Candidato observado:** `f62b7b237fa923e20647ebf98fbbe463481c3a01`  
**CI:** [run 46466439476](https://github.com/Neopram/whetzy/actions/runs/46466439476), ejecución #3475

> Este documento corrige la lectura de las oleadas sin sustituir el ledger canónico `docs/AUTONOMOUS_STATE.md`, ni declarar validación que todavía no haya terminado. Los estados de oleada expresan aceptación de producto/release, no un porcentaje agregado de líneas o tareas.

## 1. Correcciones de inventario

### 1.1 Conteo correcto de las capacidades adicionales

La tabla propuesta bajo el título «29 capacidades» contiene **27 identificadores**, no 29:

| Dominio | IDs | Cantidad |
|---|---|---:|
| Currículo | W-CURR-01…05 | 5 |
| Laboratorios y proyectos | W-LAB-01…04 | 4 |
| Certificaciones | W-CERT-01…03 | 3 |
| Marketplace | W-MKT-01…03 | 3 |
| Career & Workforce | W-CAREER-01…03 | 3 |
| Analytics | W-ANALYTICS-01…03 | 3 |
| PWA/offline | W-PWA-01…02 | 2 |
| iOS | W-MOBILE-01 | 1 |
| Accesibilidad | W-ACCESS-01 | 1 |
| Operaciones | W-OPS-01…02 | 2 |
| **Total** | **W-…-01…** | **27** |

No se deben describir las 27 como «27 funcionalidades ausentes». La evidencia anterior identifica capacidades ya existentes, parciales o limitadas que necesitan ampliación, integración o validación. El inventario debe conservar el estado por capacidad y la evidencia concreta.

### 1.2 Diez dominios World-Class complementarios

Se mantienen como **dominios de evolución propuestos**, no como funcionalidades existentes ni como 10 gaps confirmados:

1. Cognitive Digital Twin del alumno.
2. Autonomous Curriculum Intelligence.
3. Professional Scenario Simulator.
4. Evidence Passport.
5. Learning Science & Research.
6. Social Learning.
7. AI Governance & Model Intelligence.
8. Global Learning Interoperability (evaluar LTI 1.3, xAPI, Caliper y QTI según casos de uso).
9. Business Intelligence & Unit Economics.
10. Trust, Integrity & Anti-Abuse.

Estos dominios amplían el mapa estratégico; no deben generar IDs duplicados ni desplazar compromisos ya existentes del ledger.

### 1.3 Jerarquía documental

- `docs/AUTONOMOUS_STATE.md` + `scripts/ledger.py`: autoridad para el estado de las series/tareas numeradas. Las secciones generadas del ledger no se editan manualmente.
- Este documento y `docs/RELEASE_READINESS_2026-11-30.md`: agrupación de aceptación para el release. No reemplazan el ledger.
- `docs/PLAN_MAESTRO.md`: dirección de producto; sus snapshots históricos no son estado operativo actual.
- Informes fechados y scorecards antiguos: conservar como cortes históricos; añadir adendas fechadas en vez de reescribir el pasado.

## 2. Estado actualizado de las doce oleadas de aceptación

Estados usados: **PARTIAL** = parte de la capacidad está implementada/integrada, pero quedan gaps; **BLOCKED** = existe un gate necesario sin evidencia suficiente; **DEFERRED** = no es requisito de la primera release web; **NO-GO** = existe una prohibición/gate explícito que impide promoción. Un estado de implementación no equivale a release acceptance.

| Oleada | Alcance de aceptación | Estado actualizado | Evidencia y condición para avanzar |
|---|---|---|---|
| **W0 — Reconciliación y verdad** | SHA, rama/PR, inventario, ADR, capacidades, docs y ledger | **PARTIAL** | PR #489 y 444 rutas del diff fueron inspeccionadas; 27 IDs contados correctamente; inventario ADR de 96 encabezados no es auditoría de cumplimiento. Completar trazabilidad ADR→código→consumidor→test→ejecución y mantener el corte exact-SHA. |
| **W1 — Integridad y confianza P0** | Auth, autorización, transacciones, jobs, pagos, privacidad y migraciones | **BLOCKED** | Hay hardening y regresiones escritas. El run #3475 inició ejecución real; backend aún estaba instalando dependencias al tomar este corte. Requiere CI backend completo, PG concurrency, migraciones y revisión de seguridad. |
| **W2 — Educación profunda** | BKT/FSRS/Elo/IRT/CAT/EAP, replay, calibración, currículo y contenido | **PARTIAL / BLOCKED** | Replay, snapshots, provenance y calibración defensiva están en código; calibración productiva no acreditada. Track30 permanece NO-GO hasta revisión independiente de 32 lecciones y 420 preguntas. |
| **W3 — Sistema visual** | Diseño responsive, UX, regresión visual, i18n y accesibilidad | **BLOCKED** | Frontend audit/typecheck/Oxlint pasaron en #3475; Vitest seguía ejecutándose. Faltan build, pruebas visuales, WCAG 2.2 AA integral y aceptación móvil/AT. |
| **W4 — Playground y proyectos** | Ejecución JS/Python/SQL, aislamiento, persistencia y portafolio | **BLOCKED — P0** | Existe playground y ejecución diferenciada. El Worker same-origin conserva riesgo de acceso a IndexedDB/CacheStorage (issue #492); el test adversarial está escrito. No afirmar sandbox seguro hasta remediación aprobada y E2E real multi-browser. |
| **W5 — Atlas y gamificación** | Tracks, módulos, skills, progreso, recompensas y consistencia | **PARTIAL** | Catálogo, loader, glosarios y progreso están presentes; la cobertura estructural de mappings no prueba UX ni consistencia runtime. Completar pruebas backend/frontend y reconciliar contratos y datos. |
| **W6 — Tutor contextual** | Contexto, cuotas, fallback, seguridad, calidad y evaluación | **PARTIAL / BLOCKED** | Eventos de asistencia y límites temporales se han incorporado; tests no se consideran aprobados hasta ejecutar. Faltan evaluación de calidad, fallback bajo fallo de proveedor y validación de coste/cuota real. |
| **W7 — Negocio y administración** | Free/Pro, billing, entitlements, Owner actions, auditoría y payouts | **BLOCKED** | Hay hardening de Paddle/Stripe/RevenueCat y revisión manual; faltan sandbox de proveedores, reconciliación de Transfer/orphan events (#496), ejecución de concurrencia (#495) y decisión de payout/moneda. No habilitar rails ni pagos reales por esta documentación. |
| **W8 — Legal, privacidad e IP** | Licencias, notices, export/purge, retención y derechos | **BLOCKED / NO-GO parcial** | Exportación/purga y controles están implementados en parte, pero retención requiere decisión Owner. Track30 mantiene NO-GO editorial/licencias hasta sign-off independiente. |
| **W9 — Arquitectura y operaciones** | Deploy, observabilidad, jobs, DB, backup/restore, rollback | **BLOCKED** | Migración+seed PostgreSQL del job E2E completó en #3475; la validación backend fresh + downgrade/re-upgrade aún no había empezado al corte. Faltan restore/rollback drill, health/smoke y staging. |
| **W10 — Growth y soporte** | Adquisición, soporte, analítica y experimentación | **DEFERRED / PARTIAL** | Retención D1/D7/D30 y conversión D35 tienen base de código; no hay evidencia suficiente de causalidad, unit economics, cohortes de negocio o soporte operativo. No bloquea por sí solo el primer candidato web si no se publicitan capacidades no disponibles. |
| **W11 — Aceptación integrada y release** | Gates P0/P1, regresión completa, staging, rollback y Owner sign-off | **BLOCKED** | Android pasó en #3475. Frontend y E2E estaban en ejecución y backend aún no había llegado a migraciones/tests. Track30, sandbox P0, provider sandbox, backup/restore y aceptación Owner siguen abiertos. |

## 3. Evidencia CI nueva — run #3475

El workflow [46466439476](https://github.com/Neopram/whetzy/actions/runs/46466439476) está asociado al candidato indicado arriba. En el momento de la consulta, el run estaba **in_progress** y mostraba:

| Job | Estado en el corte | Pasos acreditados |
|---|---|---|
| Android | **SUCCESS** | Checkout, dependencias, build web, Capacitor sync, `assembleDebug` y upload APK completados. |
| Frontend | **IN_PROGRESS** | `npm audit`, TypeScript y Oxlint completados; Vitest en ejecución; build y gates posteriores pendientes. |
| E2E | **IN_PROGRESS** | PostgreSQL, checkout, instalación backend, migración+seed completados; instalación de Playwright en ejecución; E2E pendiente. |
| Backend | **IN_PROGRESS** | PostgreSQL iniciado, checkout y setup Python completados; instalación de dependencias en ejecución; migraciones, guards, Ruff, mypy, pytest y slow tests pendientes. |

**Interpretación:** el bloqueo histórico de jobs sin runner ya no describe este run. Android tiene PASS real para su job. Los checks frontend previos son PASS de pasos individuales, no PASS del job. La migración+seed E2E es PASS de ese paso, no prueba de rollback ni de toda la cadena backend. No se declara CI global PASS mientras el workflow no termine.

## 4. Condiciones de cierre por orden

1. **Cerrar el run #3475:** obtener conclusión final y logs/artifacts de los cuatro jobs; corregir cualquier fallo reproducible en un nuevo commit, nunca editar el resultado histórico.
2. **Backend/DB:** confirmar Alembic single-head, fresh upgrade, downgrade protector y re-upgrade en PostgreSQL desechable; después Ruff, mypy, pytest completo y slow tests.
3. **Frontend:** completar Vitest, build, prerender, bundle budget, Pyodide y paridad ES/EN.
4. **E2E:** completar Playwright y revisar los fallos por test, con reportes y trazas; incluir el test adversarial del Worker.
5. **P0 sandbox (#492):** aprobar una solución compatible con ADR-10 o registrar una decisión Owner que la superseda; probar IndexedDB/CacheStorage, red y canal privado en Chromium, Firefox y WebKit.
6. **Finanzas y privacidad:** ejecutar concurrencia PostgreSQL, validar eventos de proveedor en sandbox, resolver #495/#496, y decidir retención/payouts con el Owner.
7. **Contenido:** segunda revisión independiente de Track30; no promover mientras `content/release_gates.json` siga en NO_GO.
8. **Operaciones:** restauración desde backup, rollback, staging smoke, observabilidad y aprobación final.
9. **Release:** congelar SHA, vincular cada evidencia, obtener aprobación explícita del Owner y solo entonces considerar merge/deploy.

## 5. Reglas que se mantienen

- No tocar `master`, producción, datos reales, credenciales ni rails financieros en esta tanda.
- No cerrar issues de bloqueo solo porque el código o un test exista.
- No convertir test escrito en test pasado.
- No convertir un job Android exitoso en release web aprobada.
- No sumar estados heterogéneos para inventar un porcentaje global.
- No editar manualmente las secciones generadas de `AUTONOMOUS_STATE.md`.
- Mantener la separación Whetzy / Whetzy Intelligence (WI).

**Conclusión del corte:** la infraestructura de CI ha vuelto a ejecutar código; Android ya pasó y varios pasos de frontend/E2E tienen éxito parcial. Las doce oleadas quedan como arriba. El release integrado sigue **BLOCKED**, no porque nada funcione, sino porque aún faltan los gates que demuestran seguridad, comportamiento, migraciones, calidad de contenido y operación de extremo a extremo.


## Addendum de aprobación estratégica y ampliación del alcance — ADR-101 (2026-11-30)

El Owner aprobó como alcance estratégico de Whetzy los dominios D01–D15, WCE (7 motores y fases C0–C10), las expansiones de producto A–J y las nueve dimensiones NEW_PROPOSED de assurance. El registro completo de componentes, exclusiones y crosswalk está en [WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md](WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md). Esto resuelve la aprobación del alcance, no la reconciliación técnica individual. Los estados de las doce oleadas no cambian a DONE por la aprobación.

### Estado de aceptación W0–W11 después de integrar el nuevo alcance

| Oleada | Estado | Expansión aprobada incorporada | Gate que sigue abierto |
|---|---|---|---|
| W0 — Reconciliación y verdad | PARTIAL | D15 Product Intelligence; D12 procesos/incidentes; inventario y trazabilidad de los dominios | Crosswalk dominio→serie→código→consumidor→test→ejecución y coherencia documental; ledger sigue siendo autoridad |
| W1 — Integridad y confianza P0 | BLOCKED | D12, D13, D09 y partes de D05; antiabuso, idempotencia, prompt injection, privacidad y evidencia | CI backend, Ruff/mypy, pruebas adversarias, concurrencia, aislamiento y decisiones de datos |
| W2 — Educación profunda | PARTIAL / BLOCKED | D01, D02, D06 y WCE; Cognitive Twin, Curriculum Intelligence, Skill Graph y Learning Science | Baseline integrity, muestras reales, validación científica, modo sombra y aprobación de promoción |
| W3 — Sistema visual | BLOCKED | D14, D10 y D15; accesibilidad, localización, compatibilidad y UX feedback | Vitest completo, build, pruebas visuales, WCAG manual y matriz de navegadores/dispositivos |
| W4 — Playground y proyectos | BLOCKED — P0 | D03, D04, D05 y D13; simulator, escenarios, proyectos, portfolio y trust | Aislamiento Worker/IndexedDB/CacheStorage, runtime verificable, E2E adversarial y compatibilidad real |
| W5 — Atlas y gamificación | PARTIAL | D07, D01 y D13; territorios, expediciones, cooperación opcional y antiabuso | Validación de progreso/recompensas, moderación, prevención de colusión y pruebas runtime |
| W6 — Tutor contextual | PARTIAL / BLOCKED | D09, D01, D06 y D14; modos de tutor, fuentes, gobierno y evaluación | Evaluación por disciplina/idioma, prompt injection, fallback, coste, privacidad y calidad pedagógica |
| W7 — Negocio y administración | BLOCKED | D08, D11, D15 y D05; career, marketplace, unit economics y soporte | Sandbox/reconciliación de proveedores, outbox, concurrencia, payouts, moneda y fuentes financieras |
| W8 — Legal, privacidad e IP | BLOCKED / NO-GO parcial | D05, D07, D08, D10 y D13; derechos, credenciales, estándares y proveedores | Revisión legal, licencias, retención, derechos de creadores y sign-off Track30 |
| W9 — Arquitectura y operaciones | BLOCKED | D12, D09, D10 y D11; SLO, incidentes, procesos, costes y resiliencia | CI íntegra, restore/rollback drill, observabilidad, runbooks y proveedores |
| W10 — Growth y soporte | DEFERRED / PARTIAL | D08, D11, D15 y D07; career, discovery, feedback, comunidad y métricas | Cohorte real, soporte operativo, causalidad, unit economics y privacidad |
| W11 — Aceptación y release | BLOCKED | D01–D15 como criterios integrados de release | Todos los P0/P1, pruebas exact-SHA, contenido, seguridad, operaciones y Owner sign-off |

### CI: evidencia dinámica inspeccionada después del corte anterior

El run [46466439476](https://github.com/Neopram/whetzy/actions/runs/46466439476) (candidato anterior, SHA `f62b7b237fa923e20647ebf98fbbe463481c3a01`) ya tiene evidencia de ejecución real:

- **Android: SUCCESS** — job completo.
- **Frontend: FAILURE** — 2.307 tests passed y 1 failed de 2.308. El fallo exacto está en `frontend/src/test/proyectos.test.tsx`, caso «en Python, con el código de partida, no dice que el servidor ejecutó tests»: el texto de estado del paso aparece en la UI aunque el proyecto Python se ejecuta localmente y no genera evidencia server-side.
- **Backend:** migración PostgreSQL fresh y rollback/re-upgrade terminaron SUCCESS; guards de documentación/ledger/licencias, Ruff y mypy terminaron FAILURE; pytest seguía en ejecución en el último muestreo.
- **E2E:** instalación y migración+seed terminaron SUCCESS; Playwright E2E seguía en ejecución en el último muestreo.

No se declara CI global verde. El SHA `0b499f0ae1a64c93cdaa1b59e60fb438644d7310` tiene un workflow nuevo [46473311628](https://github.com/Neopram/whetzy/actions/runs/46473311628) en QUEUED; aún no aporta resultados. Runs de SHAs anteriores no sustituyen el resultado del candidato actual.

### Siguiente secuencia de cierre

1. Obtener conclusión y logs completos de backend/E2E del run anterior; separar fallos reales de checks/documentación.
2. Corregir el fallo del test de proyectos desde el contrato de UI, no debilitando la aserción.
3. Corregir el guard documental, Ruff y mypy; volver a ejecutar en nuevo SHA.
4. Confirmar pytest/slow tests y E2E Playwright; revisar reportes.
5. Resolver P0 de aislamiento del Worker, pagos/outbox, retención, licencias y operación.
6. Actualizar la matriz dominio→ledger solo tras inspección por código y no duplicar filas.
7. Congelar un SHA candidato, exigir jobs verdes, restore/rollback y revisión independiente antes de considerar promoción.

**Estado final de esta actualización:** alcance estratégico aprobado; implementación y release continúan bloqueados por evidencia y riesgos técnicos. No se toca master, producción, datos reales, precios ni proveedores.


## Corte posterior de documentación y corrección de fixture — 2026-11-30

- El alcance estratégico quedó formalizado en ADR-101 y en `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md`. El documento reconcilia el catálogo previo de 10 dominios con D01–D15 y mapea los 27 IDs W-CURR/W-LAB/W-CERT/W-MKT/W-CAREER/W-ANALYTICS/W-PWA/W-MOBILE/W-ACCESS/W-OPS a los quince dominios sin contarlos dos veces.
- Se actualizó el índice documental a 281 rutas: 29 normativo-vivo, 114 referencia-viva, 93 histórico, 39 legal y 6 obsoleto. Conteo comprobado contra las filas del inventario; el checker completo aún requiere CI.
- Se corrigió el fixture del test Python de proyectos para que `projectsApi.list` y `projectsApi.get` devuelvan ambos el runtime Python. Esto evita que el test configure el detalle en Python mientras la selección inicial proviene de un listado SQL. La corrección está en el candidato; no se declara pasada hasta CI.
- HEAD actual al corte: `e20df26089e6f4bbc3e4e8250b95c06b8827eab9`; PR #489 sigue OPEN/DRAFT, 447 archivos cambiados, +42.613/−3.294. Run exact-SHA [46475848308](https://github.com/Neopram/whetzy/actions/runs/46475848308) permanece QUEUED; aún no hay steps ni resultado para este SHA.
- El run anterior `46466439476` (SHA `f62b7b...`) muestra Android SUCCESS, Frontend FAILURE (1/2.308), Backend con migración fresh y rollback/re-upgrade SUCCESS pero guard documental/Ruff/mypy FAILURE y pytest en curso, y E2E en curso. No se convierte en CI PASS ni se traslada su resultado a HEAD actual.


## Exact-HEAD continuation — 2026-11-30 (post-ADR-101 reconciliation)

- **Observed PR #489 HEAD:** `0d91dccad35652bf7954f2c233fce8b5597b3e94`; branch `feat/whetzy-clean-transform-2026-11-28`; base `master` at `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; PR OPEN / DRAFT / unmerged. GitHub reports 1,619 commits, 447 changed files, +42,635 / −3,294. These are live PR metadata, not measures of completion.
- **Exact-SHA workflow:** [run 46476192230](https://github.com/Neopram/whetzy/actions/runs/46476192230) is QUEUED for this exact HEAD. Its Android, frontend, E2E and backend jobs are all QUEUED with no steps yet. No result can be inferred from earlier SHA runs.
- **Strategic scope:** ADR-101 and `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md` approve D01–D15, WCE (seven conceptual engines; C0–C10), product expansions A–J and nine NEW_PROPOSED assurance dimensions as roadmap scope. This is not implementation or release acceptance.
- **Wave disposition:** the W0–W11 states in the ADR-101 addendum remain the current acceptance states. No wave is promoted to DONE by the scope approval. `docs/AUTONOMOUS_STATE.md` and `scripts/ledger.py` remain authoritative for numbered work items.
- **Non-destructive rule:** do not create duplicate ledger series or duplicate implementations for BKT/FSRS/Elo/IRT, tutor, playground, projects, credentials, marketplace, gamification, admin, or mobile foundations. Reconcile each approved capability against source, contracts, consumers and executed tests first.
- **Release:** BLOCKED. The queued run must complete; P0 sandbox isolation, financial/provider concurrency and reconciliation, Track30 independent review, privacy/retention decisions, backup/restore/rollback and Owner acceptance remain gates. No merge, deploy, production migration, pricing/entitlement change, provider activation or production data operation is authorized.

This addendum refreshes only the exact-head observation. It does not rewrite historical run outcomes or change any wave state without new evidence.


## Addendum — plan de desbloqueo y ejecución acelerada (2026-11-30)

**Corte exact-SHA:** PR #489 OPEN/DRAFT/unmerged; HEAD observado antes de esta adenda `927061ee9188386f95dcc417d3512b5605270c51`; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`. Workflow [46477449588](https://github.com/Neopram/whetzy/actions/runs/46477449588), run #3495, QUEUED al consultar; no hay steps ni conclusión para este SHA. No heredar PASS de otro SHA.

### Decisión de priorización

El cuello de botella dominante es la falta de evidencia reproducible por SHA, no la ausencia de nuevas propuestas. La ejecución recomendada es: (A) restablecer CI con runner/steps/logs reales; (B) remediar en paralelo el aislamiento P0 del playground (#492); (C) ejecutar auditorías read-only independientes de auth/privacidad, DB/concurrencia, pagos, contenido/licencias, motor/tutor, UX/mobile y operaciones; (D) cerrar DB/proveedores en sandbox; (E) continuar WCE/tutor/proyectos; (F) UX/Atlas y expansión comercial.

### Estado de oleadas ratificado en este corte

| Oleada | Estado | Acción inmediata |
|---|---|---|
| W0 | PARTIAL | sincronizar snapshots exact-SHA; matriz ADR/ID→código→contrato→consumidor→test→ejecución y evitar duplicados |
| W1 | BLOCKED | CI real, concurrencia PostgreSQL, privacidad, idempotencia y revisión de seguridad |
| W2 | PARTIAL / BLOCKED | conservar motores actuales; WCE offline/shadow después de P0; no cambiar serving ni calibración productiva |
| W3 | BLOCKED | cerrar Vitest/build, regresión visual, WCAG 2.2 AA y compatibilidad real |
| W4 | BLOCKED — P0 | aislamiento del playground, prueba adversarial y E2E Chromium/Firefox/WebKit |
| W5 | PARTIAL | validar runtime/UX y consistencia de progreso; no ampliar gamificación antes de estabilidad |
| W6 | PARTIAL / BLOCKED | evaluación del tutor por tarea/idioma, fuentes, prompt injection, cuotas y fallback |
| W7 | BLOCKED | sandbox de proveedores, carreras multi-pool y conciliación de eventos; rails reales apagados |
| W8 | BLOCKED / NO-GO parcial | decisión Owner de retención, revisión independiente de Track30 y derechos/licencias |
| W9 | BLOCKED | CI, migraciones PG, backups/restore, rollback, observabilidad y staging |
| W10 | DEFERRED / PARTIAL | métricas y soporte verificables; no bloquear core salvo claims públicos no demostrados |
| W11 | BLOCKED | suite integrada, seguridad, accesibilidad, performance, staging, rollback y Owner sign-off |

Estos estados no se promocionan por aprobar ADR-101 ni por la creación del plan. El ledger y `scripts/ledger.py` siguen siendo la autoridad de estados numerados.

### Paralelización segura

Se aprueba como método de ejecución (no como cambio de arquitectura): auditar en paralelo siete lotes read-only; centralizar resultados en una matriz de evidencia; permitir un solo integrador para escrituras; usar pruebas focales durante iteración y matriz completa en release; no repetir workflows sin diagnosticar la causa; y vincular cada resultado a su SHA exacto. Los lotes y gates están detallados en `docs/WHETZY_FAST_TRACK_EXECUTION_PLAN_2026-11-30.md`.

**Restricciones:** no modificar master, WI, producción, datos reales, precios, entitlements ni proveedores; no activar payouts; no fusionar ni desplegar. La aprobación es de prioridad y método, no de release.


## Addendum — ejecución granular 8×4 tandas (2026-11-30)

Se adopta `docs/WHETZY_EXECUTION_BATCHES_2026-11-30.md` como registro operativo de 8 macro-oleadas y 32 tandas ordenadas de menor a mayor complejidad. Las ocho macro-oleadas son agrupaciones; W0–W11 permanecen canónicas. T01–T04 cubren higiene, mapa, ledger y trazabilidad; T05–T08 CI; T09–T12 dependencias, secretos, privacidad y operaciones; T13–T16 datos, migraciones, concurrencia y proveedores sandbox; T17–T20 sandbox adversarial; T21–T24 motores, tutor y proyectos; T25–T28 UX, accesibilidad, Atlas, BI y growth; T29–T32 aceptación integrada.

Estado al crear el programa: T01 IN_PROGRESS; T02–T32 NOT_STARTED. HEAD confirmado `87975c5609e1fb11821f4a57970c6f63763d149e`; run exact-HEAD `46478429801` QUEUED sin steps/runner evidence. Detalle y registro de sesión en el documento citado. No se declaran tests PASS por estar en cola.


## Addendum — estado de tandas al 2026-11-30

- **T01 PASS (documentación acotada):** siete documentos revisados; 0 enlaces Markdown locales rotos en el conjunto examinado. Los SHAs antiguos se conservan como históricos; no se han reescrito sin procedencia. No sustituye a `check_docs.py` ni a `ledger.py check`, que no se ejecutaron localmente.
- **T02 IN_PROGRESS:** inventario estructural read-only de 5.511 entradas; 521 rutas scripts, 637 backend, 1.489 frontend, 1.025 docs, 1.572 content; 94 migraciones; 301 archivos backend/tests; 364 archivos frontend test/spec; un workflow CI con cuatro jobs (backend/frontend/e2e/android).
- HEAD de seguimiento y run exact-SHA: ver el documento de tandas; jobs siguen queued sin evidencia de runner/steps.


## Addendum — resultado T02 / inicio T03 (2026-11-30)

T02 PASS como inventario estructural: árbol no truncado de 5.511 entradas; backend 637 rutas, frontend 1.489, content 1.572, docs 1.025, scripts 521; 94 migraciones Python, 301 archivos backend/tests, 654 frontend/src, 355 frontend/e2e, 56 Android y 21 iOS; un workflow CI con cuatro jobs. Se detectaron mapas técnicos de 2026-11-02 basados en SHA histórico y datos obsoletos (p.ej. 76 vs 94 migraciones); quedan como snapshots históricos pendientes de reconciliación, no se reescriben a ciegas.

T03 IN_PROGRESS: auditoría del ledger autónomo, sin modificarlo ni crear IDs paralelos. El ledger y `scripts/ledger.py` siguen siendo autoridad.


## Addendum — T03/T04 (2026-11-30)

T03 sigue IN_PROGRESS: inspección estática de 735 líneas del ledger; 203 filas con forma de ID, sin duplicados detectados por escaneo simple; cinco filas PRI 0 (31.1, 31.5, 31.8, 41.3, 42.1). El ledger no referencia textualmente ADR-101/D01–D15; el crosswalk estratégico sí existe en el documento de aprobación. No se ejecutó el parser canónico, por lo que no se declara check PASS.

T04 IN_PROGRESS: se creó la matriz inicial D01–D15 en `docs/WHETZY_DOMAIN_RECONCILIATION_MATRIX_2026-11-30.md`. Solo se registran referencias de ledger explícitas en el catálogo; las ausentes quedan sin inventar. Paths, contratos, consumidores y tests pendientes de reconciliación.


## Addendum — T03/T04/T05 y sandbox P0 (2026-11-30)

- T03 IN_PROGRESS: reproducción estática exacta de las comprobaciones del ledger: 172 tareas, 39 HUMAN-BLOCKED, 31 series, 10 invariantes; sin IDs duplicados, estados UNKNOWN, criterios ausentes o series vacías; tabla de fases coincide. No se ejecutó el script real; el PASS runtime queda pendiente. Cinco PRI 0: 31.1, 31.5, 31.8, 41.3, 42.1.
- T04 IN_PROGRESS: matriz D01–D15 ampliada con candidatos de IDs por búsqueda textual, expresamente no aprobados hasta revisar cada fila y su código.
- T05 PASS estático: workflow CI tiene cuatro jobs y guards PostgreSQL/docs/deps/backend/frontend/E2E/Android; su operatividad no está verificada.
- T06 BLOCKED: run exact-SHA 46480126672 para 36037f6 sigue queued, cuatro jobs queued, sin steps/logs observables.
- T17 IN_PROGRESS: threat model playground documentado. T18 BLOCKED P0: test de IDB/CacheStorage existe pero worker sigue same-origin; no se ha ejecutado. Issue #492 abierto y decisión supersedente ADR-10 requerida.


## Addendum — T09/T10 (2026-11-30)

T09 PASS como inventario: 34 dependencias Python direct-pinned pero sin lock transitivo; npm lock v3 con 389 paquetes y resolved/integrity/license en todos; 25 dependencies, 16 devDependencies y 1 optionalDependency. Auditorías de vulnerabilidades no ejecutadas.

T10 IN_PROGRESS: .env y *.local.env excluidos; paths rastreados limitados a .env.example y frontend/.env.production con VITE_* público; Dockerfile no copia frontend env. No se accedió a GitHub Secrets ni se ejecutó secret scanner. Véase el informe de dependencias/configuración.


## Addendum — T11 auth/privacy (2026-11-30)

T11 IN_PROGRESS: mapa read-only de 193 rutas (60 admin, 91 user, 42 public), sesiones/2FA/rate limit, exportación RGPD v4 y borrado. Tests de authz, 2FA, export y purge existen, no ejecutados. Borrado opera con 30 días de gracia y pseudonimización, no eliminación física total; backups/replicas/TTL de ciertos eventos y exclusiones antifraude siguen pendientes. La privacy matrix multi-jurisdicción está marcada NO FIABLE/DRAFT. Informe en `docs/WHETZY_AUTH_PRIVACY_STATIC_AUDIT_2026-11-30.md`.


## Addendum — T12 restore safety (2026-11-30)

T12 IN_PROGRESS. Se detectó y corrigió un falso éxito en `scripts/db_restore.sh`: `|| true` tragaba cualquier fallo de `pg_restore`. Ahora se filtra solo `transaction_timeout`, se preserva `PIPESTATUS[0]` y se propaga el error. Se añadió `scripts/test_db_restore_error_handling.sh` y un paso al job backend. Test escrito, no ejecutado; restore drill real, PITR y recuperación externa pendientes.


## Addendum — corte de continuidad (2026-11-30)

HEAD `5bdbb27520bea827cffe2076cc011d1c50f470c0`; run exact-SHA `46482381309` QUEUED (4 jobs, sin steps). T12 incluye fix de propagación de error en pg_restore, test stub y step CI; todo escrito/no ejecutado. T13/T14 siguen sin ejecución: hay test estático del grafo Alembic y 94 migraciones, expected head `20261130_admin_failure_audit`; falta prueba real del parser/Alembic/PostgreSQL. Continúan T03/T04, T10/T11, T17/T18 como arriba en el registro de tandas.


## Addendum — Track30 y corrección de modo de scripts (2026-11-30)

Track30 content gate permanece `NO_GO`: 32 lecciones/420 preguntas; 11 lecciones reescritas, 100 citas reemplazadas, 8 preguntas corregidas; segunda revisión independiente pendiente y aprobaciones null. Es un blocker de release, no debe confundirse con la tanda de ejecución T30. T12: ambos scripts de restore quedaron con modo 100755 tras corregir una regresión accidental de permisos; test escrito/no ejecutado. Run exact-SHA `46482904417` para HEAD `6a2f6e42f28c69245c41dfe7a9e95c6c18479538` sigue queued en cuatro jobs.


## Addendum — Track30 gate / playground / runner (2026-11-30)

- Track30: remediación de contenido incorporada; nuevo script offline `scripts/check_track30_release_gate.py` agregado a CI backend; ejecución pendiente.
- Gate de contenido sigue NO_GO; revisión independiente requerida y aprobación null.
- Playground: arquitectura de origen opaco implementada y E2E adversarial ampliado; test no ejecutado, issue #492 OPEN.
- Run exact-SHA `46490265214` del HEAD `f2e60c8180844aad3130ff791e2975f7e22be9e9`: los cuatro jobs siguen QUEUED sin runner/steps visibles.
