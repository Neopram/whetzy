# Whetzy — plan de desbloqueo y ejecución acelerada
**Fecha:** 2026-11-30  
**Repositorio:** `Neopram/whetzy` · **PR:** #489 · **Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**Corte observado antes de esta actualización:** `927061ee9188386f95dcc417d3512b5605270c51`  
**Workflow exact-SHA:** [46477449588](https://github.com/Neopram/whetzy/actions/runs/46477449588), run #3495, estado QUEUED al consultar.  
**Base:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.

> Este plan ordena la ejecución para reducir el tiempo total de entrega. No declara validaciones superadas, no crea una serie de ledger duplicada y no autoriza merge, deploy, cambios en producción, datos reales, precios, entitlements o activación de proveedores.

## 1. Decisión ejecutiva

La restricción dominante no es la falta de propuestas ni de código: es que el equipo no puede convertir cambios en evidencia reproducible con suficiente velocidad. Por ello, la primera inversión debe ser **restablecer un circuito de validación exact-SHA confiable**, mientras se remedia en paralelo el riesgo P0 de aislamiento del playground y se realizan auditorías read-only independientes.

Orden recomendado:

1. **P0-A — CI reproducible y diagnósticos:** resolver por qué los workflows quedan queued o fallan antes de ejecutar; conseguir runner, steps, logs y artefactos para cada job.
2. **P0-B — sandbox del playground:** cerrar el acceso same-origin a IndexedDB/CacheStorage y validar el aislamiento con pruebas adversariales y navegadores soportados.
3. **P0-C — integridad de datos y finanzas:** PostgreSQL concurrency, idempotencia, migraciones y conciliación de eventos de proveedores en sandbox.
4. **P0-D — privacidad, licencias y recuperación:** decisiones de retención, Track30 independiente, backup/restore y rollback.
5. **P1 — núcleo educativo:** WCE en modo offline/shadow, tutor evaluado, proyectos/escenarios y evidencia de competencias.
6. **P2/P3 — experiencia, comunidad y expansión comercial:** UX/accesibilidad, Atlas, carrera, BI, interoperabilidad y growth.

No empezar nuevas funcionalidades de D01–D15 mientras el trabajo existente no tenga estado verificable. D01–D15 y ADR-101 permanecen aprobados como alcance estratégico; no se convierten en 15 proyectos paralelos.

## 2. Estado operativo exacto

- PR #489 OPEN / DRAFT / unmerged.
- HEAD observado: `927061ee9188386f95dcc417d3512b5605270c51`.
- Run #3495 / `46477449588`: QUEUED; aún no hay steps ni resultado para este SHA.
- Los resultados de otros SHAs son históricos y no se heredan al HEAD actual.
- El ledger `docs/AUTONOMOUS_STATE.md` y `scripts/ledger.py` siguen siendo autoridad para tareas, dependencias y estados. Este documento no modifica estados del ledger.
- No se ejecutó ni se autoriza ninguna operación sobre producción.

## 3. Ejecución por workstreams paralelos

### WS-A — CI / test infrastructure (P0, bloqueante transversal)

**Objetivo:** que cada candidato tenga backend, frontend, E2E y Android ejecutados en un runner real, con steps, logs, artefactos y SHA asociado.

Acciones:
1. Inspeccionar workflow, configuración de Actions, permisos efectivos, concurrencia, dependencias, límites y eventos; separar queued, startup failure y test failure.
2. Inspeccionar el run #3495 y sus jobs; no disparar reintentos idénticos mientras no se conozca el motivo.
3. Probar un workflow mínimo independiente (checkout + versión runtime + echo + upload de diagnóstico) en la misma rama/permiso, sin secretos ni datos reales.
4. Si el runner GitHub-hosted está bloqueado por política/cuota/permisos, documentar la causa demostrada y seleccionar un runner alternativo autorizado o ejecución local reproducible. No almacenar secretos en logs ni abrir un runner público.
5. Estandarizar artefactos: junit/coverage, Playwright traces, APK debug, logs de migración, SBOM y resumen de SHA.
6. Ejecutar una matriz por carril; evitar que el workflow completo repita suites lentas por cambios exclusivamente documentales cuando el diseño de CI permita filtrado seguro. Los gates de release siguen ejecutando la matriz completa.

**Aceptación:** cuatro jobs con runner_id distinto de cero, steps/logs no vacíos, conclusión final, artefactos descargables y todos ligados al mismo SHA. La ejecución parcial se reporta por job; no se etiqueta como CI global PASS.

### WS-B — aislamiento del playground (P0)

**Objetivo:** demostrar que el código del alumno no puede leer/escribir datos del origen de la aplicación ni alcanzar recursos no autorizados.

Acciones:
1. Auditar el Worker actual, CSP, origen, MessagePort, almacenamiento, red, navegación, descargas y ciclo de vida.
2. Reproducir el escenario de acceso a IndexedDB/CacheStorage asociado al issue #492.
3. Seleccionar una arquitectura aislada compatible con los ADR vigentes; no aceptar Blob URL o Worker same-origin como sandbox seguro por sí solo.
4. Aplicar límites CPU/memoria/tiempo y capacidades explícitas; denegar red y acceso al origen por defecto.
5. Ejecutar pruebas adversariales de exfiltración, persistencia, navegación, acceso cruzado, mensajes falsificados y agotamiento de recursos.
6. Validar Chromium, Firefox y WebKit, además de regresión de Python/SQL/JS.

**Aceptación:** prueba adversarial reproducible que falla antes y pasa tras la corrección, E2E por navegador, CSP/contratos revisados y revisión de seguridad independiente. Hasta entonces W4 sigue BLOCKED y no se declara sandbox seguro.

### WS-C — auditorías paralelas read-only (P0/P1)

Dividir el inventario en lotes independientes, sin permitir escrituras concurrentes sobre archivos compartidos:

- Lote 1: auth, autorización, sesiones, privacidad, exportación/purga y retención.
- Lote 2: PostgreSQL, Alembic, concurrencia, jobs, idempotencia y transacciones.
- Lote 3: Paddle/Stripe/RevenueCat, webhooks, entitlements, wallet, refund y conciliación.
- Lote 4: contenido, fuentes/licencias, Track30, ES/EN y calidad de preguntas/lecciones.
- Lote 5: BKT/FSRS/Elo/IRT/CAT/EAP, tutor, cuotas, fallback y provenance.
- Lote 6: frontend, accesibilidad, mobile, visual regression y performance.
- Lote 7: observabilidad, backups, restore, rollback, staging y supply chain.

Cada lote entrega una matriz compacta: requisito/ADR → implementación existente → endpoint/model/schema → consumidores → tests existentes → ejecución exact-SHA → gap → riesgo → fila de ledger. La auditoría no debe crear tickets o módulos nuevos si ya existe un ID aplicable.

### WS-D — cierre integrado de datos y proveedores (P0)

1. Ejecutar fresh upgrade, downgrade, re-upgrade y comprobaciones de integridad en PostgreSQL desechable.
2. Ejecutar carreras multi-pool para replay HMAC, cuota LLM, claims de jobs, wallet, pagos y webhooks.
3. Resolver los hallazgos de conciliación de eventos y transferencias (incluidos issues #495/#496 si siguen abiertos).
4. Usar únicamente entornos sandbox de proveedores; verificar idempotencia, eventos duplicados/fuera de orden, refunds y estados huérfanos.
5. Mantener payouts y rails reales deshabilitados hasta reconciliación, revisión y autorización separada.

### WS-E — producto diferencial (P1, después de gates P0)

- WCE: C0/C1 y evaluación offline; después shadow evaluation. No alterar serving, parámetros ni fórmulas de BKT/FSRS/Elo/IRT hasta demostrar equivalencia, calibración y mejora.
- Tutor: evaluación por tarea/idioma, citas/fuentes, insuficiencia explícita, prompt-injection, cuota y fallback.
- Proyectos/escenarios: rúbricas, ejecución aislada, tests deterministas, exportación y evidencia verificable.
- Evidence Passport: procedencia, privacidad, revocación y verificación; estándares externos solo tras análisis de conformidad.

### WS-F — experiencia y expansión (P2/P3)

Ejecutar tras estabilizar el core: accesibilidad WCAG 2.2 AA, compatibilidad real, UX ES/EN, Atlas, colaboración opcional, Career Intelligence, unit economics, interoperabilidad, soporte y growth. No lanzar comunidad, LMS, credenciales externas, payouts ni proveedores nuevos sin decisiones específicas.

## 4. Método para reducir tiempo sin reducir calidad

- **Paralelizar análisis, no escrituras:** lotes read-only independientes; un integrador controla cambios y evita conflictos.
- **Un solo inventario de evidencia:** matriz normalizada ADR/ID → código → contrato → consumidor → prueba → SHA → resultado.
- **Change impact:** mapear archivos tocados a suites relevantes; ejecutar pruebas pequeñas durante iteración y suite completa en gates de release.
- **Test-first por riesgo:** reproducir primero el fallo; añadir regresión; corregir el mínimo; ejecutar el test focal y luego la matriz afectada.
- **Cache seguro:** reutilizar dependencias y artefactos solo con claves que incluyan lockfile, runtime, sistema y SHA relevante; nunca reutilizar resultados de tests como si fueran de otro SHA.
- **Lotes atómicos:** commits pequeños por dominio; no una mega-edición de cientos de archivos.
- **No retry ciego:** diagnosticar runner antes de repetir workflow; distinguir error de infraestructura de fallo funcional.
- **Score separado:** implementación, integración, tests escritos, tests ejecutados, revisión independiente y release acceptance son estados distintos.

## 5. Secuencia de oleadas y gates

| Orden | Oleadas | Enfoque | Gate para avanzar |
|---|---|---|---|
| 0 | W0 | exact-SHA, inventario, ledger, ADR y ownership | matriz trazable y corte coherente |
| 1 | W1 + W9 + W11 (infra) | CI, DB, seguridad, operaciones y aceptación | runners reales, suites, migraciones y evidencia |
| 2 | W4 + W8 | sandbox, privacidad, licencias y derechos | aislamiento adversarial, retención decidida y Track30 sign-off |
| 3 | W7 | billing, entitlements y administración | sandbox proveedor + concurrencia + conciliación |
| 4 | W2 + W6 | motor educativo y tutor | offline/shadow, evaluación, fallback y revisión pedagógica |
| 5 | W3 + W5 | UX, accesibilidad, Atlas y gamificación | E2E visual, accesibilidad y consistencia |
| 6 | W10 | growth, career, BI y soporte | métricas válidas, privacidad y economía verificable |
| 7 | W11 | aceptación final | staging, restore/rollback, seguridad, performance y Owner sign-off |

W1/W9/W11 contienen dependencias transversales; su auditoría puede correr en paralelo, pero su aceptación depende de los gates indicados. W4 y W8 se adelantan porque sandbox y licencias pueden invalidar funcionalidades ya construidas.

## 6. Reglas de cierre

- No marcar una oleada DONE por porcentaje de código, documentación o número de commits.
- No transferir PASS entre SHAs.
- No editar manualmente secciones generadas del ledger.
- Cada nueva fila requiere demostrar que no existe una fila equivalente y aprobación según el procedimiento canónico.
- Mantener Whetzy independiente de WI.
- No merge, deploy, master, producción, cambios de precio/entitlement, datos reales o rails financieros por este plan.

**Decisión recomendada:** empezar inmediatamente por WS-A y WS-B en paralelo; lanzar WS-C read-only en lotes independientes; después ejecutar WS-D. Esta combinación desbloquea el ritmo de ingeniería y reduce el mayor riesgo de producto sin añadir una nueva arquitectura innecesaria.
