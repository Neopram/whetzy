# Whetzy — matriz inicial de reconciliación D01–D15
**Fecha:** 2026-11-30 · **PR:** #489 · **Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA de referencia al crear:** `84f3f152192ea1c60f6b3da6c0e8d9b75ce85ff2`

## Alcance y cautela

Esta matriz es el arranque de T04. El crosswalk estratégico de ADR-101 se toma de `docs/WHETZY_EXPANSION_SCOPE_APPROVAL_2026-11-30.md` §7. Las referencias de ledger se toman únicamente de las notas explícitas de integración en `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`. **No es una auditoría de implementación**: no se afirma que un dominio esté construido, probado o aceptado. Los paths, contratos, consumidores y ejecuciones exact-SHA se completarán con inspección de código y pruebas.

| Dominio | Oleadas canónicas | Referencias de ledger explícitas en catálogo | Estado de reconciliación |
|---|---|---|---|
| D01 Cognitive Digital Twin | W0, W1, W2, W4, W5, W6, W11 (transversal) | 55.11, 55.14, 32.5, 32.6, 51.4 | INCOMPLETE — mapear código/provenance/evidencia |
| D02 Autonomous Curriculum Intelligence | W0, W2, W11 | Series de contenido existentes, sin IDs concretos en nota de integración | INCOMPLETE — localizar filas exactas |
| D03 Professional Engineering Simulator | W4 | No se cita ID concreto; conservar Monaco/Pyodide/sql.js/Worker como baseline | INCOMPLETE — revisar runtime y aislamiento |
| D04 Real-World Scenario Engine | W4, W2 | No se cita ID concreto | INCOMPLETE — proyectos/escenarios/rúbricas |
| D05 Evidence & Competency Passport | W1, W4, W7, W8, W11 | No se cita ID concreto | INCOMPLETE — credenciales, privacidad y verificación |
| D06 Scientific Learning Intelligence | W2, W9, W11 | 32.2, 55.13, 55.15 | INCOMPLETE — evaluación offline/shadow y cohortes |
| D07 Social Learning & Community Intelligence | W5, W8, W10 | No se cita ID concreto | INCOMPLETE — validar necesidad, moderación y privacidad |
| D08 Career & Workforce Intelligence | W7, W8, W10 | No se cita ID concreto | INCOMPLETE — perfiles, skills y fuentes laborales |
| D09 AI Governance & Model Intelligence | W1, W6, W9, W11 | No se cita ID concreto | INCOMPLETE — inventario de modelos, prompts, costes y fallback |
| D10 Global Platform & Interoperability | W0, W3, W8, W9, W11 | No se cita ID concreto | INCOMPLETE — APIs, estándares y compatibilidad |
| D11 Business Intelligence & Unit Economics | W7, W9, W10 | No se cita ID concreto | INCOMPLETE — definiciones, fuentes y conciliación |
| D12 Reliability & Resilience Engineering | W0, W1, W9, W11 | No se cita ID concreto | INCOMPLETE — SLO, backups, restore y DR |
| D13 Trust, Integrity & Anti-Abuse | W1, W4, W5, W8, W11 | No se cita ID concreto | INCOMPLETE — controles, falsos positivos y apelaciones |
| D14 Universal Learning Accessibility | W3, W6, W11 | No se cita ID concreto | INCOMPLETE — WCAG, auditoría manual y automática |
| D15 Product Intelligence & Continuous Discovery | W0, W3, W7, W10, W11 | No se cita ID concreto | INCOMPLETE — eventos, feedback y privacidad |

## Hallazgos iniciales del ledger

- `docs/AUTONOMOUS_STATE.md` no contiene referencias textuales a ADR-101 ni a D01–D15; por tanto, el crosswalk estratégico existe en documentos de aprobación, pero todavía no está expresado como trazabilidad directa en las filas del ledger.
- En la inspección estática se localizaron cinco filas con PRI 0: 31.1, 31.5, 31.8, 41.3 y 42.1. No se altera su prioridad ni su estado; requieren interpretación del protocolo y validación mediante `scripts/ledger.py next/check`.
- El escaneo simple de la tabla identificó 203 filas con forma de ID y ningún ID repetido en ese conjunto; esto no sustituye al parser canónico.
- `scripts/ledger.py` documenta `next`, `show`, `series`, `blocked`, `inv`, `stats`, `check`, `fases` y `cost`; no se ejecutó en un checkout local durante esta sesión.

## Siguiente trabajo

Para cada dominio, completar columnas adicionales: paths exactos; modelo/schema/API/migración; consumidores; tests; comando/entorno; SHA y artefacto; gaps confirmados; IDs de ledger existentes; riesgo; aceptación. Crear tareas nuevas solo después de demostrar que no existe una fila equivalente y siguiendo el proceso del ledger. 


## Reconciliación adicional — candidatos de ledger por dominio (búsqueda textual)

Los IDs siguientes son **candidatos de trazabilidad**, no asignaciones aprobadas ni prueba de que el dominio esté implementado. Se obtuvieron buscando términos en títulos/filas del ledger; cada fila debe abrirse con `ledger.py show ID` y verificarse contra código, contratos, consumidores y criterios antes de cerrar el crosswalk.

| Dominio | IDs candidatos encontrados | Nota de cautela |
|---|---|---|
| D01 Cognitive Digital Twin | 24.4, 32.2, 32.5, 32.6, 42.1, 51.4, 55.11, 55.14 | Motores y evidencia cognitiva; 32.2/42.1 tienen bloqueos de datos/decisión; 55.11/55.14 aún abiertos |
| D02 Autonomous Curriculum Intelligence | 14.13, 17.5, 18.10, 37.1, 37.6, 37.7, 37.8, 37.9, 37.11, 37.15 | Contenido, cobertura, fuentes y proyectos; no todos son trabajo de currículo autónomo |
| D03 Professional Engineering Simulator | 40.2, 40.4, 40.10, 40.11, 40.12, 53.11 | Widgets, ejecución y playground; 40.2 parcial y 40.4 depende de 40.2 |
| D04 Real-World Scenario Engine | 37.11, 40.8, 43.6, 50.3, 50.4 | Proyectos y colaboración; verificar si las filas cubren escenarios empresariales y rúbricas |
| D05 Evidence & Competency Passport | 14.7, 37.10, 37.13, 55.14, 55.17 | Certificaciones, evidencia y contratos; 55.14/55.17 siguen abiertos |
| D06 Scientific Learning Intelligence | 11.8, 14.10, 24.4, 32.2, 42.1, 51.4, 55.13, 55.15 | Psicometría/calibración; 11.8 HUMAN-BLOCKED, 14.10 bloqueado por datos, 55.15 por H.10 |
| D07 Social Learning & Community Intelligence | 40.7, 52.4, 53.9 | Comunidad y capa social; no abrir funciones hasta validar moderación y privacidad |
| D08 Career & Workforce Intelligence | 26.4, 27.7, 37.12, 55.12 | Career-switcher, competencia laboral y taxonomía de skills; requiere validar fuentes y utilidad |
| D09 AI Governance & Model Intelligence | 21.5, 37.4, 40.5, 40.6, 50.4, 55.9, 55.14, 55.15 | Tutor, governance, fuentes y coste; 55.9/55.15 bloqueadas |
| D10 Global Platform & Interoperability | 23.3, 26.9, 28.1, 39.10, 40.2, 50.2, 52.7, 53.15 | i18n, API, UX y landing; falta identificar estándares/interoperabilidad externa |
| D11 Business Intelligence & Unit Economics | 17.14, 19.3, 24.6, 55.3, 55.4, 55.10 | Billing, wallet y economía; 55.10 bloqueada por H.29; pagos/payouts apagados |
| D12 Reliability & Resilience Engineering | 31.1, 42.3, 54.6, 55.2, 55.8 | Staging, E2E, observabilidad; 31.1 HUMAN-BLOCKED y 54.6 HUMAN-BLOCKED |
| D13 Trust, Integrity & Anti-Abuse | 34.4, 39.26, 42.3, 52.5 | Auth, seguridad y flujos sensibles; búsqueda textual incompleta para threat model/antiabuso |
| D14 Universal Learning Accessibility | 24.2, 39.10, 52.2 | Evidencia a11y parcial en landing; no aparece un programa WCAG completo por búsqueda textual |
| D15 Product Intelligence & Continuous Discovery | 31.5, 31.6, 42.3, 54.5, 55.3, 55.13 | Analítica/experimentos; decisiones de dueño pendientes, datos de experimento limitados |

**Criterio de aceptación T04:** cada dominio tendrá al menos una fila canónica o una decisión documentada de que no existe; no se crean filas nuevas por similitud semántica. Los candidatos anteriores se deben revisar y deduplicar antes de considerarlos vinculaciones finales.


## Reconciliación T04 v0.2 — rutas reales, pruebas y decisión de cobertura (2026-12-01)

**Inventario Git verificado:** árbol recursivo completo de GitHub en `71f829a312219c95ca64f474b5b1e7eba6bccca8` (`truncated=false`, 5.115 blobs). Los paths siguientes existen en ese árbol. La existencia de un archivo o test no implica que haya pasado ni que el dominio esté completo. Los estados de ledger se han cotejado contra el parser estático de `docs/AUTONOMOUS_STATE.md`, no por búsqueda de palabras.

| Dominio | Código / contratos localizados | Pruebas localizadas | Ledger existente y estado actual | Decisión de reconciliación / gap |
|---|---|---|---|---|
| D01 Cognitive Digital Twin | `backend/app/services/engine/{bkt,elo,fsrs,placement_replay}.py`; `engine_transition_replay.py`; `backend/app/ml/irt_calibration.py`; migraciones `20261116_skill_bkt_params`, `20261130_bkt_parameter_provenance`, `20261130_engine_transition_snapshots` | `test_engine_bkt.py`, `test_engine_elo.py`, `test_engine_fsrs.py`, `test_placement_replay.py`, `test_quiz_engine_transition.py` | 24.4 PARCIAL; 32.5 PARCIAL; 32.6 TODO; 42.1 PRI 0 PARCIAL; 51.4 DOING; 55.11 TODO; 55.14 TODO | Hay subsistemas cognitivos y replay versionado, pero no queda demostrado un Digital Twin integrado con identidad, trazabilidad longitudinal y validación de resultados. Mantener el dominio abierto; no equiparar BKT/Elo/FSRS/IRT a un gemelo completo. |
| D02 Autonomous Curriculum Intelligence | `content/curriculum/tracks.json`; `backend/app/services/content_loader.py`; `backend/app/services/track_exam.py`; `backend/tests/content/test_audit_tracks.py` | `test_content_loader.py`, `test_content_tracks.py`, `test_content_loader_version.py` | 14.13 TODO; 17.5 PARCIAL; 18.10 PARCIAL; 37.1 PARCIAL; 37.6 PARCIAL; 37.7 TODO; 37.8 TODO; 37.9 TODO; 37.15 PARCIAL | Existe catálogo/carga y auditoría; no existe evidencia de un planificador autónomo de currículo que decida rutas con validación causal o experimental. Reutilizar 37.x; no crear ID duplicado. |
| D03 Professional Engineering Simulator | `frontend/src/hooks/useRuntime.ts`, `usePyodide.ts`, `useSqlRuntime.ts`; `frontend/public/js-sandbox-frame.html`; `frontend/src/pages/PlaygroundScreen.tsx`; `backend/app/services/sql_sandbox.py` | `frontend/e2e/sandbox.spec.ts`, `js_exec.spec.ts`, `pyodide.spec.ts`, `sql-exec.spec.ts`; `backend/tests/integration/test_playground_contextual.py` | 40.2 PARCIAL; 40.4 TODO; 40.10 TODO; 40.11 TODO; 40.12 TODO; 42.3 PARCIAL; 53.11 TODO | El playground y los runtimes existen. La frontera de aislamiento JS sigue P0: la prueba unitaria no sustituye al E2E adversarial real; Issue #492 sigue OPEN. TypeScript/Java y simulador de ingeniería completo no están demostrados. |
| D04 Real-World Scenario Engine | `backend/app/api/v1/endpoints/project.py`; `backend/app/models/project.py`; `backend/app/schemas/project.py`; `frontend/src/pages/ProjectScreen.tsx`; migraciones `20260926_projects`, `20261017_project_progress`, `20261027_project_sub_unique` | `backend/tests/test_project_endpoints.py`; `frontend/src/test/tracksScreen.projects.test.tsx` | 37.11 BLOCKED; 40.8 TODO; 43.6 PARCIAL; 50.3 TODO; 50.4 TODO | Hay CRUD/progreso de proyectos, pero no 10 escenarios empresariales ejecutables por track, rúbricas multi-etapa y evaluación robusta. No declarar el motor de escenarios terminado. |
| D05 Evidence & Competency Passport | `backend/app/services/certification.py`, `backend/app/services/open_badges.py`, `backend/app/services/engine/evidence_policy.py`; `frontend/src/pages/EvidenceScreen.tsx`, `CertificateScreen.tsx`; migración `20261022_evidence_por_fuente` | `test_open_badges.py`, `test_evidence_policy.py`, `test_certification_readiness.py`, `evidenceBand.paridad.test.ts` | 14.7 TODO; 37.10 PARCIAL; 55.14 TODO; 55.17 TODO | Existen certificación, marcas y políticas de evidencia. No se demuestra aún un pasaporte integral de competencias con ciclo de emisión, verificación externa, revocación/caducidad y API contractual completo. |
| D06 Scientific Learning Intelligence | `backend/app/models/experiment.py`; `backend/app/services/experiments.py`; `backend/app/api/v1/endpoints/experiments.py`; `backend/app/ml/irt_calibration.py`; `backend/app/services/engine/bkt_calibration.py` | `test_experiments.py`, `test_irt_calibration.py`, `test_power_analysis_bkt_vs_dkt.py`, `test_bkt_calibration.py` | 11.8 HUMAN-BLOCKED; 14.10 BLOCKED; 32.2 BLOCKED; 42.1 PARCIAL; 55.13 PARCIAL; 55.15 BLOCKED | Los mecanismos de calibración/experimentos existen, pero muestra real, potencia, revisión de cohortes y resultados longitudinales siguen bloqueados o parciales. Los tests de simulación no prueban efecto educativo real. |
| D07 Social Learning & Community Intelligence | `backend/app/api/v1/endpoints/social.py`, `duels.py`, `moderation.py`; modelos `duel.py`, `moderation.py`; componentes frontend `ReportUserSheet.tsx`, `DuelScreen.tsx` | `test_duels.py`, `test_moderation.py`, `test_admin_moderation.py`, `duel.spec.ts` | 40.7 TODO; 40.8 TODO; 53.9 TODO | Hay duelos, social y moderación, no una comunidad completa con hilos/contexto, reputación, moderación a escala y apelaciones demostradas. Mantener 40.7/53.9 como trabajo futuro. |
| D08 Career & Workforce Intelligence | `frontend/src/pages/marketing/CareerPage.tsx` (landing); existen `backend/app/models/job.py` y `job_worker.py`, pero son infraestructura de trabajos en segundo plano, no matching laboral | `careerPage.notFound.test.tsx`; tests de job worker/leases, no de recomendaciones de carrera | 26.4 TODO; 27.7 TODO; 37.12 TODO; 55.12 TODO | GAP explícito: no se encontró un backend de ocupaciones, perfiles de mercado laboral, matching de competencias o recomendación de carrera. No confundir la página Career ni la cola Job con Workforce Intelligence. |
| D09 AI Governance & Model Intelligence | `backend/app/api/v1/endpoints/tutor.py`; `backend/app/services/ai/{provider,tutor,llm_prices}.py`; `backend/app/services/tutor_quota.py`; modelos `llm_call.py`, `tutor_usage.py`; `backend/app/data/llm_prices.json` | `test_llm_wiring.py`, `test_tutor_quota.py`, `test_llm_telemetry.py`, `test_llm_prices.py` | 21.5 PARCIAL; 37.4 PARCIAL; 40.5 TODO; 50.4 TODO; 55.9 BLOCKED; 55.15 BLOCKED | Tutor, cuota, provider y telemetría existen; faltan inventario/gobernanza integral de modelos y prompts, fallback/coste validado por cohorte y límites de observabilidad causal. |
| D10 Global Platform & Interoperability | `backend/app/api/v1/router.py`; endpoints OAuth/webhooks; modelos `oauth.py`; API contracts y catálogo de eventos; migraciones `20260918_1000_t0u1v2w3x4y5_oauth_accounts`, `20261010_oauth_pkce` | `test_oauth.py`, `test_oauth_apple.py`, `test_cors_security.py`, `test_billing_contracts.py` | 23.3 PARCIAL; 26.9 PARCIAL; 28.1 PARCIAL; 39.10 TODO; 50.2 TODO | Hay APIs/OAuth/webhooks/i18n. GAP: no se encontró evidencia suficiente de interoperabilidad educativa externa (p. ej. LTI/xAPI/SCORM) ni contratos globales certificados. |
| D11 Business Intelligence & Unit Economics | `backend/app/api/v1/endpoints/{analytics,billing}.py`; `backend/app/services/{analytics,payment_service,paddle_billing,revenuecat_service}.py`; wallet frontend; migración `20261129_credit_ledger_lot_idx` | `test_analytics.py`, `test_billing.py`, `test_paddle_orden_race_pg.py`, `test_instructor_payout_concurrency_pg.py` | 17.14 PARCIAL; 19.3 TODO; 24.6 PARCIAL; 55.3 TODO; 55.4 PARCIAL; 55.10 BLOCKED | Analytics y rails de pago existen en código; conciliación/MRR/coste por usuario no están cerrados. Los payouts siguen apagados y no se activan desde esta PR. |
| D12 Reliability & Resilience Engineering | `scripts/db_backup.sh`, `db_restore.sh`, `db_restore_test.sh`; `backend/app/services/job_worker.py`; `backend/app/core/logging.py`; migraciones admin/provider/job | `test_db_restore_error_handling.sh`, `test_job_leases.py`, `test_migrations_integrity.py`, `test_provider_event_migration.py` | 31.1 HUMAN-BLOCKED; 42.3 PARCIAL; 54.6 HUMAN-BLOCKED; 55.2 PARCIAL; 55.8 TODO | Hay backup/restore scripts, job leases y audit logs. No se ejecutó restore de un backup real de producción ni DR drill; staging sigue siendo decisión/bloqueo humano. |
| D13 Trust, Integrity & Anti-Abuse | `backend/app/core/{authz,security,security_middleware,admin_failure_audit}.py`; endpoints `auth.py`, `privacy.py`; `backend/app/services/antifraud.py`; migración `20261130_admin_failure_audit` | `test_authz_matrix.py`, `test_auth_hardening.py`, `test_admin_failure_audit.py`, `test_privacy_endpoints.py` | 34.4 PARCIAL; 39.26 TODO; 42.3 PARCIAL; 52.5 TODO; 55.2 PARCIAL | Existe una base de controles/auth/privacy/auditoría/antifraude. No está demostrada la política integral de falsos positivos, apelación y revisión de decisiones antiabuso; no certificar el dominio completo. |
| D14 Universal Learning Accessibility | `frontend/e2e/accessibility.spec.ts`, `editor-contraste.spec.ts`; tests `a11y.*`, contraste de tokens/Monaco | Tests automáticos localizados; no se encontró evidencia de un informe manual completo con lector de pantalla, teclado, zoom/reflow y WCAG por flujo | No hay una fila ledger canónica inequívoca para auditoría WCAG integral; 24.2 PARCIAL mide Lighthouse de landing, 52.2 DOING es un kit UI y no equivale a accesibilidad | GAP de trazabilidad: no vincular 52.2/52.5 como si fueran auditoría WCAG. Decisión: sin fila canónica dedicada confirmada en esta reconciliación; no crear una nueva sin seguir el protocolo del dueño. |
| D15 Product Intelligence & Continuous Discovery | `backend/app/api/v1/endpoints/{analytics,experiments}.py`; `backend/app/services/{analytics,experiments}.py`; `backend/app/schemas/client_events.py`; feedback frontend | `test_analytics.py`, `test_experiments.py`, `test_product_metrics.py`, `test_client_fx_events.py` | 31.5 DOING; 31.6 PARCIAL; 42.3 PARCIAL; 54.5 HUMAN-BLOCKED; 55.3 TODO; 55.13 PARCIAL | Hay instrumentación y experimentos. Siguen pendientes definiciones de eventos/KPI, aprobación del dueño para resultados y experimentación con cohortes válidas; no afirmar discovery continuo cerrado. |

### Resultado T04

- Los 15 dominios ya tienen paths de código o una declaración explícita de gap; las pruebas nombradas existen en el árbol, no se presume su PASS.
- Se han asociado estados actuales a los IDs candidatos cuando hay correspondencia razonable; los IDs no se duplican ni se cambian prioridades.
- D08 y D14 se registran como gaps claros de implementación/trazabilidad, no se rellenan con coincidencias superficiales.
- **T04 pasa únicamente a RECONCILED-STATIC / VALIDATION-PENDING**, no a PASS completo. Falta ejecutar tests por dominio, comprobar consumidores/contratos dinámicamente y obtener artefactos exact-SHA.
- No se ha añadido ninguna fila nueva al ledger ni se ha cambiado un estado HUMAN-BLOCKED/NO_GO.
