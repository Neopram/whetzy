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
