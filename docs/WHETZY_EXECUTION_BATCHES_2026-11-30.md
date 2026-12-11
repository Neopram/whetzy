# Whetzy — ejecución por tandas, de menor a mayor complejidad
**Fecha de planificación:** 2026-11-30  
**Repositorio único:** `Neopram/whetzy` · **PR:** #489 · **Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**HEAD base de esta planificación:** `87975c5609e1fb11821f4a57970c6f63763d149e`  
**Estado PR:** OPEN · DRAFT · unmerged. **WI excluido.**

## Propósito y reglas

Ejecutar el programa en el mayor número razonable de tandas pequeñas, ordenadas desde tareas fáciles/reversibles hasta cambios complejos/riesgosos. Cada tanda debe producir un resultado verificable, actualizar su registro de sesión y dejar el repositorio en estado coherente.

- Las ocho macro-oleadas son agrupaciones de ejecución; W0–W11 siguen siendo las oleadas canónicas.
- No se crea otra numeración de ledger. Los IDs existentes en `docs/AUTONOMOUS_STATE.md` y el mecanismo `scripts/ledger.py` son autoridad.
- Auditorías read-only pueden correr en paralelo; escrituras sobre archivos compartidos se serializan por un integrador.
- No confundir propuesta, implementación, test escrito, test ejecutado, revisión y aceptación.
- Todo resultado de test debe indicar SHA, comando, entorno, resultado y artefacto/log.
- No heredar PASS entre SHAs.
- No introducir frameworks, servicios o dependencias por conveniencia; requerir evidencia y ADR si cambia arquitectura.
- No tocar WI, master, producción, datos reales, precios, entitlements, payouts o rails financieros. No merge ni deploy.
- Si una tanda descubre un bloqueo, detener solo la ruta dependiente, registrar el hallazgo y continuar con tandas independientes seguras.

## Ocho macro-oleadas y 32 tandas

### Macro-oleada 1 — higiene, mapa y documentación (más fácil; W0)
Objetivo: reducir incertidumbre sin cambiar comportamiento.
1. **T01 — Snapshot y consistencia documental.** Confirmar PR/branch/HEAD/base; detectar documentos duplicados, fechas/SHAs obsoletos, enlaces rotos y afirmaciones sin evidencia. Entregable: informe de consistencia.
2. **T02 — Mapa del repositorio.** Inventariar workflows, scripts, apps, servicios, migraciones, tests y propietarios. Entregable: mapa navegable.
3. **T03 — Reconciliación del ledger.** Relacionar tareas existentes con W0–W11 y ADR-101; detectar duplicados y estados contradictorios; no editar secciones generadas a mano.
4. **T04 — Matriz de trazabilidad.** ADR/ID → código → esquema/API → consumidores → tests → ejecución → SHA → gap. Entregable: matriz base.

### Macro-oleada 2 — automatización y pruebas de bajo riesgo (W0/W1/W9/W11)
5. **T05 — Inventario CI.** Leer workflows, triggers, permisos, concurrency, runners y dependencias; clasificar queued/startup/test failures.
6. **T06 — Diagnóstico runner.** Inspeccionar run/jobs/logs y límites/permisos observables; no reintentar a ciegas.
7. **T07 — Smoke workflow mínimo.** Solo si el diagnóstico lo permite: checkout/runtime/echo/artifact sin secretos ni datos reales. Validar que se ejecuta en runner real.
8. **T08 — Contrato de evidencia CI.** Normalizar artefactos, nombres, retención y resumen exact-SHA; definir gates por carril.

### Macro-oleada 3 — calidad, seguridad de bajo impacto y supply chain (W1/W8/W9)
9. **T09 — Inventario de dependencias.** Lockfiles, licencias, versiones, vulnerabilidades reportadas y componentes abandonados; no actualizar masivamente.
10. **T10 — Secretos y configuración.** Buscar patrones de secretos, exposición en logs, defaults inseguros y configuración por entorno sin imprimir credenciales.
11. **T11 — Auth/privacy read-only.** Mapear autenticación, autorización, sesiones, exportación, purga, retención y audit log.
12. **T12 — Observabilidad y backup docs.** Verificar SLI/SLO, logging, alertas, backups, restore runbooks y brechas de evidencia.

### Macro-oleada 4 — integridad de datos y servicios comerciales (W1/W7/W9)
13. **T13 — Mapa de datos.** Modelos, constraints, índices, transacciones, ownership y flujos críticos.
14. **T14 — Migraciones desechables.** Fresh/upgrade/downgrade/re-upgrade SQLite y PostgreSQL aislados; nunca bases reales.
15. **T15 — Concurrencia e idempotencia.** Pruebas multi-pool para wallet, cuotas, jobs, replay, pagos y webhooks.
16. **T16 — Proveedores sandbox y conciliación.** Eventos duplicados/fuera de orden, refunds, estados huérfanos y reconciliación; rails reales apagados.

### Macro-oleada 5 — sandbox y seguridad de ejecución (W4/W1/W8)
17. **T17 — Threat model playground.** Orígenes, Worker, CSP, MessagePort, storage, red, navegación, descargas y recursos.
18. **T18 — Reproducción de bypass.** Reproducir acceso a IndexedDB/CacheStorage y amenazas relacionadas; guardar test de regresión.
19. **T19 — Remediación mínima aislada.** Implementar arquitectura/controles acordes a ADR, límites y denegación por defecto; no aceptar Worker same-origin como aislamiento suficiente.
20. **T20 — Validación adversarial cross-browser.** Exfiltración, persistencia, mensajes falsificados, navegación, agotamiento de recursos y E2E Chromium/Firefox/WebKit.

### Macro-oleada 6 — núcleo educativo y tutor (W2/W6)
21. **T21 — Inventario y baseline de motores.** BKT/FSRS/Elo/IRT/CAT/EAP, snapshots, parámetros, provenance y contratos.
22. **T22 — Evaluación offline/shadow WCE.** Datasets controlados, calibración, incertidumbre, sesgos, retención y transferencia; no modificar serving productivo.
23. **T23 — Tutor IA.** Evaluación por tarea/idioma, citas, prompt injection, límites, cuotas, fallback y coste/latencia.
24. **T24 — Proyectos y escenarios.** Rúbricas, ejecución segura, tests deterministas, exportación y evidencia de competencias.

### Macro-oleada 7 — experiencia, accesibilidad y ecosistema (W3/W5/W10)
25. **T25 — UX ES/EN y journeys.** Flujos críticos, consistencia, estados vacíos/error y regresión visual.
26. **T26 — Accesibilidad.** Auditoría WCAG 2.2 AA, teclado, foco, lector de pantalla, contraste, zoom/reflow, subtítulos y temporizadores.
27. **T27 — Atlas, gamificación y comunidad.** Integridad de progreso/recompensas, moderación y privacidad; comunidad opcional y diferida hasta controles.
28. **T28 — Career, BI y growth.** Fuentes, métricas unit economics, cohortes, CAC/LTV/churn y privacidad; no publicar claims no demostrados.

### Macro-oleada 8 — integración y aceptación (W11)
29. **T29 — Regresión integrada.** Ejecutar suites backend/frontend/E2E/Android y migraciones en SHA candidato.
30. **T30 — Seguridad, privacidad y licencias.** Revisión independiente de hallazgos críticos y Track30; cerrar retención y derechos.
31. **T31 — Staging, restore y rollback.** Ensayo completo, SLO, performance, capacidad, backup/restore y rollback en entorno no productivo.
32. **T32 — Owner acceptance / release decision.** Dossier de evidencia, riesgos residuales, matriz de cobertura y decisión explícita. No auto-merge/deploy.

## Política de paralelización

- T01–T04: una auditoría de documentación/ledger y una de inventario de código pueden avanzar en paralelo, pero la consolidación es serial.
- T05–T12: inventario CI, dependencias, auth/privacy y operaciones pueden auditarse en paralelo (solo lectura).
- T13–T16: modelo/migraciones/proveedores pueden auditarse en paralelo; pruebas de escritura en DB sandbox se coordinan.
- T17–T20: threat model y revisión de implementación pueden paralelizarse; remediación y validación se serializan.
- T21–T24: motores, tutor y proyectos se auditan en paralelo; cambios en contratos compartidos requieren integrador.
- T25–T28: UX, accesibilidad y métricas se auditan en paralelo.
- T29–T32: aceptación integrada secuencial y por SHA inmutable.

## Registro de ejecución por tanda

Cada entrada futura debe usar este formato:
- Tanda / macro-oleada:
- Fecha y SHA:
- Alcance y rutas examinadas:
- Cambios realizados (o “solo lectura”):
- Comandos/tests ejecutados y entorno:
- Evidencia / artefactos:
- Hallazgos y severidad:
- IDs de ledger existentes relacionados:
- Estado: NOT_STARTED / IN_PROGRESS / BLOCKED / PASS / FAIL / DEFERRED:
- Próxima tanda habilitada:

## Estado inicial de este programa

- T01: IN_PROGRESS — se confirmó PR #489, rama, HEAD, base, estado OPEN/DRAFT y que los runs recientes están queued.
- T02–T32: NOT_STARTED.
- No se ha afirmado que CI se haya ejecutado ni que ninguna suite esté verde.
- Run exact-HEAD más reciente observado: `46478429801`, SHA `87975c5609e1fb11821f4a57970c6f63763d149e`, QUEUED; jobs e2e/frontend/backend/android en queued, sin steps ni runner evidence.
- Los runs `46478413282`, `46478397760`, `46477449588` y anteriores pertenecen a SHAs anteriores y no validan este HEAD.

## Registro de sesiones

### Sesión 2026-11-30 — inicio y planificación
- Se consultó PR #489 directamente y se confirmó HEAD `87975c5609e1fb11821f4a57970c6f63763d149e`, base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`, OPEN/DRAFT.
- Se inspeccionó el árbol completo (5.510 entradas; no truncado) para confirmar los documentos canónicos de oleadas, release, ledger y plan.
- Se inspeccionaron los últimos cinco workflow runs: permanecen queued; el run #46478429801 apunta al HEAD actual.
- Se definieron 8 macro-oleadas / 32 tandas, ordenadas por complejidad y riesgo.
- Cambios de código funcional: ninguno. Merge/deploy/producción: ninguno.


### Sesión 2026-11-30 — cierre parcial T01 y comienzo T02
- **SHA de entrada:** `87975c5609e1fb11821f4a57970c6f63763d149e`; **SHA de salida de la planificación:** `527699700d565818d69f29a4439b15bdbadd7e03`; el nuevo HEAD de esta sesión se registra en la cabecera del próximo corte.
- **T01 — PASS (alcance documental acotado):** se revisaron los siete documentos de planificación/estado afectados. Los enlaces Markdown locales encontrados resolvieron contra el árbol del repositorio (0 enlaces locales rotos). Se identificaron SHAs antiguos en los documentos de historial; se conservan como referencias históricas, no se reescriben a ciegas. El plan de tandas ahora es documento indexado en INVENTARIO_DOCS.
- **T02 — IN_PROGRESS:** inventario read-only del árbol completo, no truncado, con 5.511 entradas. Top-level: backend, frontend, content, docs, scripts, infra, marketing, design, tests, .github. Conteos iniciales: 521 rutas bajo scripts/, 637 bajo backend/, 1.489 bajo frontend/, 1.025 bajo docs/, 1.572 bajo content/; 94 migraciones Alembic; 301 archivos bajo backend/tests/; 364 archivos frontend con patrón test/spec. Existe un único workflow `.github/workflows/ci.yml` con jobs backend, frontend, e2e y android; Android vive bajo `frontend/android`, no en una carpeta raíz.
- **CI exact-HEAD:** run `46479435401`, SHA `527699700d565818d69f29a4439b15bdbadd7e03`, estado `queued`; los cuatro jobs aparecen QUEUED, sin runner/steps observables. Esto es bloqueo de infraestructura, no resultado funcional.
- **Limitaciones:** T01 no sustituye `scripts/check_docs.py` ni `scripts/ledger.py check`; no se ejecutaron localmente porque no hay checkout/runtime del repositorio en esta sesión. T02 es un mapa estructural inicial, no auditoría de contenido de cada subsistema.
- **Siguiente paso:** terminar T02 con mapa por subárbol y puntos de entrada; luego T03, inspección de ledger y detección de prioridades/duplicados sin editar secciones generadas.


### Sesión 2026-11-30 — cierre T02 e inicio T03
- **SHA de entrada:** `aa7c20a123f97e67db20ced1884bdb083c53a5b0`. **Run exact-SHA:** 46479701298 (`queued`); cuatro jobs queued, sin steps ni runner_id observables.
- **T02 — PASS (inventario estructural, no funcional):** árbol completo de 5.511 entradas, sin truncamiento. Componentes observados: backend (637 rutas), frontend (1.489), content (1.572), docs (1.025), scripts (521), Android nativo en `frontend/android` (56 archivos), iOS en `frontend/ios` (21). Subárboles destacados: `backend/app` 199, `backend/alembic` 96 (94 migraciones Python + estructura), `backend/tests` 301, `frontend/src` 654, `frontend/e2e` 355, frontend test/spec 364, `content/lessons` 963, `content/questions` 431, `scripts/content_qa` 429. Un workflow `.github/workflows/ci.yml` define backend, frontend, e2e y android.
- **Hallazgo documental:** mapas técnicos principales `WHETZY_ARCHITECTURE.md`, `WHETZY_BACKEND_MAP.md`, `WHETZY_FRONTEND_MAP.md` y `WHETZY_TESTING_AND_QUALITY.md` se declaran generados 2026-11-02 sobre un SHA de master anterior (`7b145b8f`); algunos datos ya no representan este branch (p.ej. el mapa de arquitectura declara 76 migraciones mientras el árbol actual contiene 94). Se clasifican como snapshots históricos pendientes de reconciliación; no se reescriben en bloque.
- **T03 — IN_PROGRESS:** revisión read-only del ledger autónomo. Confirmado que `docs/AUTONOMOUS_STATE.md` se declara fuente de verdad y `scripts/ledger.py` es parser/CLI; no crear IDs paralelos ni editar tablas generadas manualmente. Próximo: inspeccionar filas PRI 0/1 y cruces ADR-101↔W0–W11, identificar duplicados concretos y registrar únicamente gaps probados.
- **Siguiente paso:** completar T03 con referencias exactas de IDs/filas y verificar la salida esperada de `ledger.py check/next/fases` cuando exista runner local/CI ejecutable.


### Sesión 2026-11-30 — T03 en curso / T04 iniciado
- **SHA de entrada:** `84f3f152192ea1c60f6b3da6c0e8d9b75ce85ff2`; run exact-HEAD 46479864983 estado `queued`.
- **T03 — IN_PROGRESS:** inspección estática del ledger (735 líneas; 203 filas de tabla con forma de ID; escaneo básico sin IDs repetidos). Se localizaron cinco PRI 0: 31.1, 31.5, 31.8, 41.3 y 42.1. No se modificaron prioridades ni estados. El ledger no contiene referencias textuales a ADR-101 ni D01–D15, aunque ADR-101 sí está en DECISIONS.md y tiene crosswalk en el documento de aprobación. No se ejecutó `ledger.py check/next` ni se afirma que el parseo sea válido.
- **T04 — IN_PROGRESS:** creada `docs/WHETZY_DOMAIN_RECONCILIATION_MATRIX_2026-11-30.md` con los 15 dominios, oleadas canónicas y referencias explícitas de ledger que aparecen en el catálogo (D01: 55.11/55.14/32.5/32.6/51.4; D06: 32.2/55.13/55.15). Las demás referencias quedan expresamente como no identificadas, no se inventan. Aún faltan paths, contratos, consumidores y evidencia de tests.
- **Siguiente:** terminar T03 mediante ejecución del parser en runner; ampliar T04 por dominios, comenzando D01/D06 que ya tienen referencias de ledger explícitas.


### Sesión 2026-11-30 — T03/T04/T05 y sandbox P0
- **SHA de entrada:** `36037f6a3e941fa8ed4bb9e4f36ae98a98fc324e`; run exact-HEAD `46480126672` (pull_request) QUEUED; backend/frontend/e2e/android queued, sin steps ni inicio observable. No se hizo dispatch ni rerun.
- **T03 — IN_PROGRESS (análisis estático profundo):** se reprodujo en JavaScript la lógica de `scripts/ledger.py` sobre el contenido exacto del ledger: 172 filas operativas, 39 entradas HUMAN-BLOCKED, 31 series, 10 invariantes; 0 IDs duplicados, 0 estados UNKNOWN, 0 criterios ausentes en tareas ejecutables, 0 series vacías. La tabla generada de fases coincide línea por línea con la tabla actual (33 líneas). Cinco PRI 0 confirmadas: 31.1 HUMAN-BLOCKED, 31.5 DOING, 31.8 PARCIAL, 41.3 PARCIAL, 42.1 PARCIAL. Esto predice que `ledger.py check` debería pasar según las comprobaciones reproducidas, pero **no es ejecución del script**; queda pendiente runner real.
- **Corrección de conteo:** el registro anterior de 203 filas provenía de un regex amplio que mezclaba filas operativas y de otras secciones. El parser reproducido cuenta 172 tareas + 39 bloqueos humanos. Se conserva la nota histórica y se corrige aquí de forma explícita.
- **T04 — IN_PROGRESS:** la matriz D01–D15 ahora incluye candidatos de IDs de ledger detectados por búsqueda textual. Son candidatos, no mappings aprobados. Faltan `show`, inspección de código/contratos/consumidores y evidencia por SHA.
- **T05 — PASS (auditoría estática del workflow):** un workflow, cuatro jobs y sus gates se documentan en `docs/WHETZY_CI_STATIC_AUDIT_2026-11-30.md`. El pipeline cubre PostgreSQL, docs/ledger/licencias, auditorías de dependencias, backend/frontend/E2E/Android. No se declara operatividad; el run sigue queued.
- **T06 — BLOCKED:** no se dispone de steps/logs ni de una acción de dispatch en la conexión actual; no se reintenta a ciegas. Se necesita un run que asigne runner y publique logs.
- **T17 — IN_PROGRESS (read-only):** se documentó threat model del playground. ADR-10 seleccionó Worker y la enmienda actual usa Dedicated Worker same-origin; la CSP de red no revoca IndexedDB/CacheStorage.
- **T18 — BLOCKED / P0:** `sandbox.spec.ts` ya contiene sonda E2E de IndexedDB y CacheStorage con expectativa de bloqueo, pero `js-worker.js` continúa same-origin. La prueba parece diseñada para exponer el acceso y debe ejecutarse; no se afirma FAIL sin navegador. Issue #492 sigue abierto. No se cambia arquitectura porque ADR-10 requiere decisión supersedente del dueño.
- **Nuevos documentos:** `WHETZY_CI_STATIC_AUDIT_2026-11-30.md` y `WHETZY_PLAYGROUND_THREAT_MODEL_2026-11-30.md`.
- **Siguiente:** runtime ledger/docs guards cuando CI arranque; revisar IDs candidatos T04; obtener decisión de arquitectura para #492; no abrir remediación hasta ADR.


### Sesión 2026-11-30 — T09 y T10
- **SHA de entrada:** `e6b7f6e896cd886e36532fb2739946b92d470a69`.
- **T09 — PASS (inventario estático):** requirements Python tiene 34 entradas activas, todas con pin exacto `==`; no se encontró lock Python transitivo. Frontend declara 25 dependencies, 16 devDependencies, 1 optionalDependency; package-lock v3 contiene 389 paquetes, todos con `resolved`, `integrity` y `license`. No se ejecutaron pip-audit ni npm audit porque CI no arranca.
- **T10 — IN_PROGRESS:** .gitignore/.dockerignore excluyen .env y *.local.env; únicos paths env rastreados: .env.example y frontend/.env.production (VITE_* público). Dockerfile no copia frontend env al backend image. No se leyeron GitHub Secrets ni se ejecutó scanner de secretos/historial.
- **Hallazgos:** falta lock transitivo Python; Actions usan tags mayores y no SHA inmutables; npm lock presenta integridad y metadatos de licencia, que no equivalen a revisión legal.
- **Nuevo documento:** `docs/WHETZY_DEPENDENCY_AND_CONFIG_AUDIT_2026-11-30.md`.
- **Siguiente:** cerrar T10 con scanner/historial cuando haya runner autorizado; iniciar T11 auth/privacy read-only.


### Sesión 2026-11-30 — T11 auth/privacy
- **SHA de entrada:** `d543e4ef704ede471991d9d3f4669af7056141cf`.
- **T11 — IN_PROGRESS:** revisión read-only de auth, authz, sesiones, 2FA, rate limit, exportación, borrado, lifecycle y retención. Matriz de autorización con 193 rutas (60 admin/91 user/42 public); existen tests específicos para matriz, 2FA, sesiones, export y purge. Ninguna suite se ejecutó.
- **Hallazgos:** export v4 clasifica tablas y excluye secretos/ciertos datos de terceros; dos tablas antifraude están EXCLUDED por decisión pendiente. Borrado = 30 días de gracia + purga de aprendizaje + pseudonimización, no borrado físico total; retención de backups/replicas/TTL provider-events sigue abierta. La privacy matrix multi-jurisdicción está marcada NO FIABLE/DRAFT.
- **Nuevo documento:** `docs/WHETZY_AUTH_PRIVACY_STATIC_AUDIT_2026-11-30.md`.
- **Siguiente:** cerrar mapa de controles con matriz de retención y pruebas exactas; verificar tests al recuperar runner; no modificar claims legales sin decisión/revisión.


### Sesión 2026-11-30 — T12 restore safety
- **SHA de entrada:** `df05bb16aee820dcb4438683f67c6c0d06db2a3e`.
- **Hallazgo T12:** `scripts/db_restore.sh` ejecutaba `pg_restore | grep -v ... || true`. El `|| true` ocultaba cualquier exit code no cero de pg_restore, contradiciendo el comentario «all real errors still propagate». Después solo consultaba `users`, por lo que un restore parcial podía reportarse como exitoso si esa tabla existía.
- **Corrección aplicada:** filtrar únicamente la línea de compatibilidad `transaction_timeout` con sed, capturar `PIPESTATUS[0]` y propagar el exit code original antes de verificar `users`.
- **Regresión añadida:** `scripts/test_db_restore_error_handling.sh` usa stubs, sin DB ni credenciales: verifica que el warning inocuo no bloquea el éxito y que un pg_restore exit 2 se propaga y no ejecuta psql. Se añadió al job backend del workflow.
- **Estado:** código/test/CI step escritos; no ejecutados porque Actions no asigna runner. El restore drill real y backup desde fuente PostgreSQL siguen pendientes; no se ha tocado ningún backup real.
- **T12 — IN_PROGRESS:** la corrección puntual no demuestra restore completo, integridad de todas las tablas, PITR ni recuperación de backups externos.


### Sesión 2026-11-30 — corte de continuidad tras T12
- **HEAD verificado:** `5bdbb27520bea827cffe2076cc011d1c50f470c0`; PR #489 OPEN/DRAFT/unmerged; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- **Run exact-SHA:** `46482381309` para este HEAD; status QUEUED; backend/frontend/e2e/android QUEUED; sin runner, steps, logs o conclusión observables.
- **Commits incorporados durante la continuación:** `e6b7f6e896cd886e36532fb2739946b92d470a69` (CI/playground/ledger docs), `d543e4ef704ede471991d9d3f4669af7056141cf` (deps/config), `df05bb16aee820dcb4438683f67c6c0d06db2a3e` (auth/privacy), `5bdbb27520bea827cffe2076cc011d1c50f470c0` (restore fix + test + CI step).
- **Estado de tandas al corte:** T01 PASS limitado; T02 PASS estructural; T03 IN_PROGRESS (análisis estático reproducido, ejecución real pendiente); T04 IN_PROGRESS; T05 PASS estático; T06 BLOCKED por queued; T09 PASS inventario; T10 IN_PROGRESS; T11 IN_PROGRESS; T12 IN_PROGRESS con corrección de código y test escrito; T17 IN_PROGRESS read-only; T18 BLOCKED P0 por decisión ADR y runner. Resto T07–T08, T13–T16, T19–T32 NOT_STARTED salvo dependencias descritas.
- **T13/T14 observación:** el RUNBOOK declara 94 migraciones y head esperado `20261130_admin_failure_audit`; existe `backend/tests/test_alembic_revision_graph.py` que comprueba unicidad, padres presentes, un solo head, aciclicidad y coincidencia con Alembic ScriptDirectory. El test existe, pero no se ejecutó; PostgreSQL fresh/downgrade/re-upgrade sigue sin evidencia.
- **Cambios de runtime realizados:** solo corrección de propagación de error en `scripts/db_restore.sh`; no se tocaron datos, DB, producción, master, precios, pagos ni WI.
- **Próxima sesión:** recuperar runner/logs exact-SHA; ejecutar guards y nueva regresión restore; completar T03/T04; resolver ADR-10/#492; luego auditoría de datos/migraciones.


### Sesión 2026-11-30 — corte adicional / Track30 / restore modes
- **HEAD verificado antes de este checkpoint:** `6a2f6e42f28c69245c41dfe7a9e95c6c18479538`; PR #489 OPEN/DRAFT/unmerged; base `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- **Run exact-SHA:** `46482904417`, QUEUED; backend/frontend/e2e/android queued, sin steps/logs/conclusión. No hay PASS ni FAIL de suites.
- **T12 modo de archivos:** se detectó que el primer commit del fix de restore había cambiado accidentalmente el modo ejecutable de `scripts/db_restore.sh` de 100755 a 100644. Se corrigió; ambos `scripts/db_restore.sh` y `scripts/test_db_restore_error_handling.sh` están ahora 100755. El test se invoca explícitamente con `bash` desde CI. No se ejecutó localmente ni en CI.
- **Track30 (gate de contenido, no confundir con tanda T30):** `content/release_gates.json` confirma `status=NO_GO`, 32 lecciones/420 preguntas, 11 lecciones reescritas, 100 citas sustituidas, 8 preguntas corregidas; segunda revisión independiente y sign-offs siguen pendientes, `approved_at/by=null`. No se altera el gate. Debe añadirse como blocker explícito de release y completarse antes de promoción.
- **T13/T14:** RUNBOOK declara 94 revisiones y expected head `20261130_admin_failure_audit`; existe test estático `backend/tests/test_alembic_revision_graph.py` para un solo head, padres presentes, unicidad, aciclicidad y ScriptDirectory. No ejecutado; PostgreSQL fresh/downgrade/re-upgrade sigue sin evidencia.
- **Checkpoint externo de continuidad:** `docs/WHETZY_EXACT_HEAD_CONTINUATION_AUDIT_2026-11-30.md` es un snapshot histórico del SHA `df05bb16...`; conservarlo, pero no tratarlo como estado actual. Esta sesión releyó el live HEAD antes de continuar.


### Sesión 2026-11-30 — Track30 gate y corte de CI
- **SHA de entrada:** `f2e60c8180844aad3130ff791e2975f7e22be9e9`; PR #489 OPEN/DRAFT/unmerged.
- **Track30 questions:** cinco módulos 3001–3005 actualizados; las 300 preguntas de esos módulos tienen citas temáticas específicas. Se corrigieron conceptos de Scrum 2020, Nexus, SAFe, Kanban, Kano/RICE, velocidad/throughput y deuda técnica; se retiraron afirmaciones no respaldadas sobre refinement y potencialmente entregable.
- **Lecciones:** nueve lecciones únicas corregidas/afinadas: 300201–204, 300402, 300403, 300501, 300502 y 300504.
- **Track30 guard:** añadido `scripts/check_track30_release_gate.py` y step offline al job backend. Comprueba 8 módulos y sus recuentos, 32 lecciones/32 skills, estructura ES/EN, cuatro opciones, clave correcta, duplicados ID/stem y URL HTTPS específica. **No se ha ejecutado.**
- **Release gate:** `content/release_gates.json` continúa NO_GO, remediation `IMPLEMENTED_PENDING_VALIDATION`, revisión independiente pendiente y aprobaciones null.
- **Playground:** arquitectura opaca implementada en la rama con iframe sandbox, Blob Worker, MessagePort y watchdog interno; la E2E cubre origen opaco/storage/red/imports/nested workers/timeout/recovery. **No se ha ejecutado.** Issue #492 permanece abierta.
- **CI exact-SHA:** run `46490265214` para el HEAD `f2e60c8180844aad3130ff791e2975f7e22be9e9`: backend/frontend/e2e/android QUEUED, sin steps/logs ni runner observable. No PASS ni FAIL de suites.
- **Próximo:** corregir si el gate detecta problemas; obtener runner real y ejecutar E2E Chromium; preparar cobertura Firefox/WebKit; completar revisión independiente de 32/420 antes de cambiar NO_GO.


### Sesión 2026-12-01 — recuperación de runner y remediación del primer CI real

- **SHA base inspeccionado:** `3d5d4ce24eaad00dce0d060fc0e3b08ab4848fc3`; PR #489 sigue OPEN/DRAFT/unmerged.
- **Run exact-SHA:** [46490643616](https://github.com/Neopram/whetzy/actions/runs/46490643616). Los cuatro jobs tuvieron runner y pasos visibles. Android terminó SUCCESS (build debug no firmado). Backend, frontend y E2E ejecutaron y revelaron fallos funcionales; no fueron fallos pre-runner.
- **T06 — PASS operativo limitado:** el criterio observable de asignación/steps ya se cumple. Issue #491 se cerró con el resultado y la reserva de que la causa histórica de runner_id=0 no quedó probada; monitorizar recurrencia. Esto no aprueba los tests.
- **T17 — IN_PROGRESS:** la decisión de aislamiento de origen opaco está registrada en ADR-10B. El run real detectó que `X-Frame-Options: SAMEORIGIN` impedía la respuesta de la ruta del iframe opaco; se eliminó esa cabecera para esa ruta y se conserva `frame-ancestors 'self'`, sandbox sin `allow-same-origin`, CSP de red, bootstrap fijado y MessagePort privado.
- **T18 — IN_PROGRESS / validación pendiente:** la regresión real del sandbox no respondió al host en el baseline. Se corrigió la política XFO y los E2E siguen siendo pruebas reales Chromium; falta demostrar PASS exact-SHA y completar Firefox/WebKit.
- **Track30 gate:** el primer run informó tres stems duplicados en dos preguntas. Se reescribieron `q300203_007` (disponibilidad anticipada del Incremento usable) y `q300204_015` (Definición de Hecho común a múltiples equipos) con referencia Scrum Guide 2020. La estructura debe reejecutarse en el SHA actualizado. **Track30 sigue NO_GO** hasta revisión independiente de 32 lecciones/420 preguntas, licencias y pedagogía ES/EN.
- **Frontend unit:** 2 fallos de jsdom provenían de que el test esperaba navegar iframe real; el test ahora simula solo el contrato host/MessagePort. La seguridad sigue dependiendo de E2E real, no del mock.
- **Hallazgos adicionales pendientes:** 18 E2E fallaron en el baseline (tutor, landing, CLS/esqueletos, admin billing, examen certificador y sandbox). No se relajan thresholds ni selectores sin diagnóstico.
- **T03/T04:** siguen IN_PROGRESS; la recuperación del runner permite ejecutar el parser y consolidar la trazabilidad, pero este run no completó `ledger.py check` porque el backend se detuvo en el gate Track30.
- **T05:** PASS como inventario estático del pipeline; la ejecución real ya permite diferenciar gate-fail de runner-fail.
- **Documentación de continuidad:** `docs/CONTINUITY_2026-12-01_CI_AND_P0.md` contiene jobs, IDs, límites, cambios y próximo trabajo exact-SHA.
- **Commits de remediación posteriores al baseline:** `1e445779`, `3aea06c0`, `4bea08f6`, `8bb0b1ca`, `f6566a02`, `d35bf5cc`. El estado de validación no se hereda de SHA anterior; consultar la siguiente ejecución para el nuevo HEAD.
- **Siguiente:** examinar el próximo run del HEAD actual; corregir nuevos fallos reproducibles; ejecutar PostgreSQL lifecycle y resto del backend una vez pase Track30; después continuar T03/T04 y las tandas siguientes. Sin merge ni deploy.


### Sesión 2026-12-01 — T03/T04/T05 y reconciliación documental

**Corte de código inspeccionado:** `edde848e08a9aa976533e390902295721d651b72` (antes de estos commits de documentación).

| Tanda | Resultado actual | Evidencia y límite |
|---|---|---|
| T03 — Ledger | STATIC PASS / EXECUTION PENDING | Reproducción del parser de `scripts/ledger.py` sobre `docs/AUTONOMOUS_STATE.md`: 172 tareas, 39 entradas HUMAN-BLOCKED, 31 series, 10 invariantes; 0 IDs duplicados, 0 estados UNKNOWN, 0 tareas ejecutables sin criterio; tabla de fases generada coincide línea por línea. Aún requiere ejecutar `python scripts/ledger.py check` en CI. |
| T04 — D01–D15 | RECONCILED-STATIC / VALIDATION PENDING | La matriz ahora cita paths de backend, frontend, migraciones y tests existentes desde el árbol Git completo (5.115 blobs); D08 y D14 se marcan como gaps, no se rellenan con coincidencias semánticas. Los paths existen, pero no se presume que sus tests hayan pasado. |
| T05 — CI / supply chain | STATIC PASS / EXACT-HEAD VALIDATION PENDING | Actions checkout/setup-python/setup-node/setup-java/upload-artifact fijadas a commits upstream inmutables; permisos de workflow reducidos a `contents: read`; concurrencia por PR con cancelación de runs anteriores. Necesita ejecutar el nuevo workflow para confirmar que no rompe CI. |
| T06 — Runner | OPERATIONALLY UNBLOCKED / MONITOR | Run 46490643616 tuvo runner/steps para los 4 jobs; Issue #491 cerrado por criterio operativo limitado. La causa histórica del runner_id=0 no quedó probada. |
| T17/T18 — Playground | IMPLEMENTATION AMENDED / SECURITY PENDING | XFO incompatible retirado para el iframe opaco; CSP frame-ancestors y sandbox sin allow-same-origin conservados. Issue #492 sigue OPEN hasta E2E Chromium adversarial exact-SHA y matriz Firefox/WebKit. |

**Inventario documental:** se corrigió `docs/INVENTARIO_DOCS.md`. Verificación estática exacta: 293 filas, 293 paths únicos, 0 duplicados, 0 documentos Markdown vivos ausentes; las 9 clases y el total coinciden con el resumen. Este resultado valida los checks de inventario/indexado por comparación estática, no sustituye la ejecución de `scripts/check_docs.py`.

**Track30:** 420 preguntas estructuralmente coherentes, fuentes todas indexadas, correcciones de ocho lecciones y dos stems duplicados; la integridad estructural está aprobada internamente. `content/release_gates.json` continúa en NO_GO por revisión factual, pedagógica, originalidad y legal independiente pendiente. No rellenar `approved_by` ni `approved_at`.

**Próximo orden:** inspeccionar primero el run del HEAD más reciente; resolver errores exactos de `check_docs.py` y `ledger.py check`; después cuestionario/loader/licencias; después tests de backend por dominio y E2E de seguridad. No crear commits correctivos sin evidencia de fallo; no merge ni deploy.
