# Protocolo final de ejecución — Whetzy + WI

**Corte documental:** 2026-11-29  
**Producto:** Whetzy — Adaptive Learning Engine  
**Autoridad:** Founder / Owner  
**Modo:** evolutivo, revisable, basado en evidencia  
**Estado:** norma de trabajo incorporada en la rama de la PR #489; no equivale a aceptación ni autorización de release.

Este documento operacionaliza la orden del Founder. No sustituye ADRs, el ledger, los contratos existentes ni el plan de transformación. Su función es impedir que dos agentes o dos sesiones interpreten de manera distinta el alcance, el riesgo o el significado de «terminado».

## 1. Jerarquía de autoridad y fuentes

Cuando dos fuentes parezcan contradecirse, no se reescribe la historia ni se elige la versión más optimista:

1. **Decisiones aprobadas:** `docs/DECISIONS.md` y ADRs. Una implementación no puede cambiar precios, entitlement, permisos, políticas de contenido o límites aprobados para obtener una apariencia de progreso.
2. **Trabajo pendiente y evidencia por tarea:** `docs/AUTONOMOUS_STATE.md`. El ledger es la fuente de verdad del estado del backlog; `scripts/ledger.py` lo parsea y verifica.
3. **Comportamiento implementado:** código y contratos en el SHA concreto de la rama. Una fila documental no prueba que exista el comportamiento.
4. **Prueba ejecutada:** log/artefacto reproducible, comando, entorno y SHA exacto. Un test escrito, un workflow configurado o un job sin steps no constituyen una prueba pasada.
5. **Operación real:** telemetría, migraciones, backups, restore, smoke tests y observación del entorno desplegado. Un preview no prueba producción.
6. **Referencias estratégicas:** `WHETZY_WORLD_CLASS_TRANSFORMATION_PLAN_2026-11-29.md`, `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` y los teardown/gap registers. Orientan el alcance; no crean por sí solos evidencia ni sustituyen el ledger.

Las notas históricas se conservan fechadas. Una afirmación antigua se marca como «por revalidar» hasta contrastarla con código, pruebas y operación actuales.

## 2. Principio de evolución no destructiva

**La opción por defecto es añadir, adaptar, versionar y migrar con compatibilidad; no eliminar ni sustituir a ciegas.**

- Trabajar sobre una rama de revisión y una PR. No enviar cambios a `master`, no fusionar, no cerrar PRs y no desplegar producción como parte de una oleada autónoma.
- No hacer force-push, reset destructivo, rebase que pierda trabajo, borrado masivo de archivos/ramas ni reemplazo integral de subsistemas.
- No fusionar ramas por nombre, antigüedad o similitud de commits. Antes de integrar una rama: identificar su SHA, base, commits exclusivos, archivos tocados, migraciones, tests, decisiones y si su cambio ya está en la rama canónica.
- Mantener la rama de backup como salvaguarda. No usarla como rama de release ni sobrescribirla.
- Mantener IDs estables, formatos de evidencia, contratos de API y datos históricos. Si un contrato cambia, versionarlo y mantener consumidores/fixtures coordinados.
- Las migraciones nuevas son aditivas. Un downgrade debe ser conservador y negarse a destruir evidencia/datos no reconstruibles. Nunca usar `create_all` para sustituir Alembic.
- Una capacidad se activa solo después de comprobar autorización, dependencias, seguridad, licencia, límites de recursos, reglas comerciales y aceptación operacional. La existencia de un feature flag no autoriza encenderlo.
- No añadir infraestructura, proveedores, bases, colas, SDKs o servicios de pago si la arquitectura actual puede resolverlo correctamente. Cualquier excepción requiere ADR y revisión de coste, seguridad, salida y datos transferidos.
- Si no puede probarse algo, dejarlo como PARCIAL/BLOCKED/UNKNOWN y explicar el siguiente paso exacto. No «cerrar» una deuda por cambiar su texto.

## 3. Estados normalizados

Cada capacidad puede tener varios estados simultáneos; no se compactan en un único porcentaje:

| Estado | Significado |
|---|---|
| `IMPLEMENTED` | Código presente y localizable en el SHA indicado. |
| `INTEGRATED` | Consumidor real y contrato conectados; no basta con una pantalla o mock. |
| `TESTS_WRITTEN` | Prueba añadida, aún no ejecutada. |
| `TESTED` | Comando ejecutado y resultado asociado al SHA, entorno y logs. |
| `SECURITY_REVIEWED` | Threat model y pruebas adversarias/revisión correspondientes al riesgo. |
| `VERIFIED` | Criterios funcionales y de seguridad aprobados con evidencia reproducible. |
| `DEPLOYED` | Despliegue confirmado en el entorno indicado y SHA identificable. |
| `OPERATIONALLY_VERIFIED` | Observado con health, métricas, alertas, restore/rollback cuando aplique. |
| `EXTERNAL_BLOCKER` | Depende de servicio, cuota, runner, datos o proveedor fuera del código. |
| `FOUNDER_AUTHORIZATION` | Requiere decisión o credencial del Owner. |
| `DEFERRED` | Diferido con motivo, dependencia y criterio de reactivación. |
| `DEPRECATED_WITH_REPLACEMENT` | Reemplazo aprobado y migración de consumidores comprobados. |

No usar «100%» sobre una capacidad hasta demostrar implementación, integración, pruebas ejecutadas, seguridad, documentación, comportamiento real, fallo/recuperación y estado de despliegue. Los criterios que no aplican deben justificarse, no omitirse.

## 4. Ficha de aceptación obligatoria

Toda oleada o capacidad debe registrar:

- ID del ledger o referencia existente; no crear IDs duplicados.
- Requisito y alcance aprobado.
- Estado anterior y evidencia que lo sustenta.
- SHA inicial y SHA final.
- Rutas de código, API, modelos, tablas y consumidores afectados.
- Invariantes y decisiones/ADRs que no pueden romperse.
- Riesgo, privacidad, licencias y coste.
- Prueba que fallaba antes (cuando sea razonable), comando ejecutado, entorno, versiones, total de casos, pass/fail/skip/xfail y artefactos.
- Resultado de accesibilidad y rendimiento cuando corresponda.
- Modo de fallo y recuperación.
- Documentos actualizados y limitaciones.
- Revisor independiente para seguridad, modelo académico, contenido o finanzas.
- Aprobación del Owner para merge, datos reales, secretos, migraciones productivas, pagos o despliegue.

Formato compacto recomendado:

```text
Capability ID:
Branch / exact SHA:
Implementation:
Integration:
Tests written:
Tests executed (command + environment + totals):
Security review:
Operational verification:
Deployment:
Evidence links:
Known limitations:
Owner action / next dependency:
```

## 5. Orden de ejecución integrado

### Gate 0 — preservación y verdad del repositorio
Inventariar PRs, ramas, commits, backups, workflows, documentos, migraciones y trabajo exclusivo. Identificar la rama de release y SHA real. No modificar antes de clasificar el riesgo.

### Gate 1 — entorno de verificación
Recuperar runner funcional o preparar un runner aislado autorizado. Fijar versiones, locks, variables no secretas y bases desechables. No alterar `runs-on` ni reintentar lo mismo sin evidencia de causa.

### Gate 2 — integridad, privacidad y reglas
Priorizar authz, pagos, export/purga, migraciones, evidencia adaptativa, aislamiento y fallos transaccionales. Los cambios de alto riesgo requieren revisión independiente.

### Gate 3 — producto y currículo
Reconciliar jornadas, contenido ES/EN, licencias, evaluaciones, tutor, entitlements y certificados contra reglas aprobadas. Corregir solo brechas demostradas.

### Gate 4 — experiencia y fiabilidad
Validar todos los journeys, accesibilidad, estados de espera/error/offline y rendimiento. Los timeouts no deben convertir un resultado incierto en éxito o fracaso inventado.

### Gate 5 — aceptación release
Candidate SHA limpio; suites reales; migraciones fresh/upgrade/downgrade/re-upgrade; staging; smoke/E2E; seguridad; backup/restore; rollback; observación y firma del Owner. Producción es un paso separado y explícitamente autorizado.

## 6. Fiabilidad: timeouts, reintentos y resultado incierto

El objetivo es que una espera termine en resultado, cancelación o error accionable. No prometer que una caída es imposible.

### 6.1 Timeouts y cancelación
- Cada llamada de red, proveedor, consulta, job y operación de larga duración debe tener un límite derivado de mediciones y del contrato del servicio.
- La cancelación iniciada por el usuario se propaga con `AbortSignal`; el cleanup de timers, listeners, tasks y conexiones ocurre también ante excepción.
- El frontend muestra error y recuperación accionables. Ningún loading queda abierto sin un límite o ruta de salida.
- Los límites temporales actuales de las superficies de producto en esta rama son: API común 30 s por defecto, 45 s para `/tutor/*` y 60 s para `/export/data`; flags de experimentos 8 s; API de Web Push 8 s de lectura y 12 s de mutación; operaciones del navegador Push 12 s (prompt de permiso 60 s); newsletter 12 s; telemetría de clic de campaña 1,5 s best-effort; health status 5 s. Son deadlines configurados en el código de la rama, no SLO medidos ni comportamiento desplegado. El API common helper mantiene el timer durante `response.json()`; un AbortError por deadline se propaga, mientras que un body vacío/no-JSON sin abort se trata como `data=null`.

### 6.2 Operaciones con resultado incierto
Un timeout después de enviar un POST no prueba que el servidor no haya confirmado la operación. Por tanto:
- No reintentar automáticamente mutaciones, respuestas de quiz, pagos, compra, entrega de certificado o cierre de sesión si el resultado puede haberse confirmado.
- El cliente debe distinguir `outcome=unknown` y pedir reconciliación/refresh antes de repetir.
- La cola offline solo recibe eventos que realmente no se han enviado/confirmado según el contrato; un timeout de respuesta no se registra como «guardado offline».
- Las mutaciones financieras y académicas críticas deben usar idempotency key/event ID server-side y restricciones/transacciones; el cliente no sustituye esa garantía.
- Los reintentos automáticos se reservan para operaciones idempotentes o protegidas por idempotencia, con límite, backoff y jitter. 4xx de negocio no se reintentan.

### 6.3 Degradación
- El proveedor AI puede agotarse o fallar sin congelar el resto de Whetzy.
- Un fallo de refresh transitorio no debe cerrar la sesión si no demuestra que la credencial es inválida.
- El worker debe cancelar/esperar sus tasks al cerrar, limitar concurrencia y recursos, registrar estados terminales y permitir recuperación idempotente.
- La base debe tener pool/query/statement limits coherentes; los jobs deben tener límite temporal y terminal state explícito.
- Backup sin restore probado no es recuperación verificada.

### 6.4 Estado actual del cliente API
En PR #489 se añadió:
- timeouts para llamadas API (30/45/60 s según ruta);
- timeout que cubre recepción de headers y lectura del cuerpo JSON, incluidos cuerpos de error HTTP y refresh/login;
- `isRequestTimeout` con `outcome: unknown`;
- refresh de sesión que conserva la sesión ante fallos transitorios;
- respuesta de quiz con timeout que no se encola offline y pide actualizar/reconciliar;
- flags, push, newsletter, telemetría y health status con budgets específicos; newsletter distingue `uncertain`, push conserva la suscripción local si el DELETE remoto no confirma, y analytics no bloquea la navegación más de 1,5 s;
- tests de fetch colgado, cuerpo colgado y refresh que expira.

**Estado:** IMPLEMENTED en la rama + TESTS_WRITTEN. No hay ejecución de Vitest/typecheck ni despliegue acreditados para el SHA actual. La idempotencia server-side y la reconciliación completa deben verificarse por cada mutación crítica.

## 7. Calidad pedagógica y motor adaptativo

- BKT, FSRS, Elo e IRT/EAP no se cambian por intuición. Cada alteración requiere baseline, dataset trazable, split por usuario, comparación fuera de muestra, versión, análisis de incertidumbre y revisión científica.
- Distinguir evidencia observada, estimación de dominio y predicción; no presentar una estimación como garantía.
- Nunca inferir «no usó tutor/hint/solution» por ausencia de logs. Solo un evento server-owned y cobertura explícita puede sustentar esa conclusión.
- El replay histórico valida coherencia con snapshots congelados, no no-repudio ni exhaustividad de una consulta externa si no conserva pruebas de ello.
- El tiempo reportado por el cliente no se trata como verdad psicométrica o antifraude autoritativa.
- Una cohorte sintética prueba el procedimiento en datos sintéticos, no demuestra calibración de alumnos reales ni superioridad pedagógica.
- El progreso y las credenciales se desbloquean desde el backend con evidencia y reglas vigentes; no desde contadores o estado local.

## 8. Contenido, propiedad intelectual y equivalencia ES/EN

Cada lote debe validar estructura, clave correcta, explicación, distractores, dificultad, mapping skill, objetivo, fuentes/licencia y equivalencia lingüística. Las preguntas de práctica no se anuncian como preguntas reales de certificación. No publicar contenido generado sin revisión y fuente/licencia compatible con ADR-11. El checker estructural no sustituye revisión editorial, pedagógica o legal.

## 9. Seguridad, privacidad y operaciones comerciales

- Autorización en backend; no asumir que ocultar un botón protege un endpoint.
- No exponer claves, datos personales ni texto privado en logs, exportaciones, telemetría o docs.
- Exportar/purgar a partir de clasificación exhaustiva de tablas y relaciones; pruebas con datos no vacíos y usuarios terceros.
- Los webhooks y pagos deben validar firma/origen, procesar de forma idempotente, mantener ledger coherente y tener reconciliación/compensación.
- Los entitlements proceden de hechos verificados del proveedor y del estado persistido, nunca de eventos client-side.
- No cambiar precios, planes, límites o promesas de producto sin ADR/decisión del Owner.
- No activar pagos, payouts o integraciones nuevas para «desbloquear» sin credenciales y gate aprobado.

## 10. Whetzy + WI — boundary contractual

| Whetzy | WI |
|---|---|
| Producto comercial de aprendizaje adaptativo. | Plataforma privada de inteligencia/orquestación institucional. |
| Funciona y se despliega sin WI. | Puede analizar, coordinar y supervisar, no ser dependencia de runtime de Whetzy. |
| Es dueño de sus datos de alumno, pagos, contenido y evidencia. | Recibe como máximo datos agregados y aprobados; no credenciales de Owner ni PII por defecto. |
| Mantiene su propio repo, CI, despliegue, backup y recuperación. | Mantiene su propio repo, CI, despliegue, backup y recuperación. |

Reglas comunes:
- Sin librerías, tablas, esquema, servicio o ciclo de deploy compartido que cree dependencia circular.
- Reutilizar estándares, formatos de evidencia y prácticas operativas; no acoplar runtimes.
- La integración inicial es read-only, agregado, opt-in y con minimización de datos.
- Cambios en un repo no autorizan cambios en el otro.
- No transmitir secretos ni permisos de despliegue entre agentes.
- El Founder mantiene la aceptación final en ambos sistemas.
- Un sistema debe seguir prestando servicio si el otro está caído o desconectado.

## 11. Gate de release y autoridad del Owner

No fusionar a `master`, activar deploy, aplicar migraciones a producción, cambiar credenciales, realizar pagos/payouts ni tocar datos reales sin aprobación explícita del Owner.

La PR puede estar mergeable y seguir sin estar aprobada. Un CI sin steps no es verde ni rojo funcional. Un preview no es producción. Un despliegue no es estabilidad.

La aceptación final se desglosa siempre en: implementación, integración, pruebas, seguridad, operación y despliegue. No se promedian dominios incomparables ni se inventa un porcentaje global.

## 12. Próxima dependencia operativa

1. Owner: revisar GitHub Actions > General y Billing and licensing > Actions para encontrar la causa del fallo pre-runner, o autorizar runner aislado.
2. Agente: ejecutar suites exactas contra el HEAD vigente una vez haya runner; guardar logs y totales.
3. Agente revisor: validar independientemente API timeout, idempotencia, migraciones y privacidad.
4. Owner: aceptar, rechazar o aplazar release tras informe con evidencias.

Este protocolo no amplía automáticamente el alcance comercial ni autoriza nuevas decisiones ADR.

### Job queue: legacy disabled types and worker recovery boundary

The current application contains no internal producer of Job rows. Email already uses direct transactional mail services; there is no approved CSV-export job contract/producer; DKT retraining remains offline-only. The legacy names `send_email`, `export_csv`, and `dkt_retrain` are therefore removed from the executable registry and classified by `DisabledJobTypeError`. If a legacy row exists, the worker records a terminal `failed` result with `job_type_disabled`, never a fake `done` and never an automatic retry. Unknown types fail with `unknown_job_type`.

Tests were added for all three disabled types and their terminal failed state; not executed.

This does **not** close the worker-resilience gate. A process crash after a row becomes `running` can still leave it without a lease/recovery protocol; active job types have no per-type timeout/attempt ledger/dead-letter contract. Do not blindly requeue stale rows: a side effect may have completed before the status write. A future implementation needs job-specific idempotency, explicit outcome-unknown state/reconciliation, lease expiry, retry cap/backoff, and PostgreSQL concurrency/crash tests. Do not add a generic producer or use fake handlers to satisfy 22.6.

### 6.5 Rutas de producto fuera del cliente API común

Las superficies que necesitan rutas no estándar usan fetchJsonWithTimeout(), que comparte el deadline, pasa AbortSignal y conserva el timeout durante el parseo JSON:

| Superficie | Deadline | Semántica de fallo |
|---|---:|---|
| Flags de experimentos | 8 s | Fallback vacío; loading termina; cancelar al desmontar |
| Web Push VAPID read | 8 s | No solicitar permiso si no llega la clave |
| Web Push subscribe/delete | 12 s | Timeout se trata como resultado incierto; no reintentar a ciegas |
| APIs del navegador Push | 12 s | Error recuperable y sin espera infinita |
| Prompt de permiso Push | 60 s | Si no se resuelve, no cambiar estado de éxito |
| Newsletter subscribe | 12 s | Estado uncertain; comprobar correo antes de volver a enviar |
| Campaign click telemetry | 1,5 s | Best-effort; nunca bloquear navegación indefinidamente |
| Health status | 5 s | Marca el estado como down/degraded; no deja el panel cargando |

Para Push, una baja solo actualiza el estado local tras confirmar el DELETE remoto (o 404 idempotente) y la baja local del navegador. Si el DELETE remoto falla, la preferencia del perfil no se apaga, para conservar una ruta de reintento. Los errores de cancelación causados por el caller no se convierten en timeouts artificiales.

Estos valores son presupuestos iniciales de la rama; deben medirse en dispositivos, redes y regiones reales antes de fijar SLO. No prueban timeouts de DB, worker, AI provider o CDN.

### Cancelled claim vs. successor worker

When a claim commit is interrupted before any handler starts, the worker may release the unstarted rows back to queued. The update must be conditional on the row still being running with the exact original started_at claim timestamp. If a successor worker has already claimed the row and changed that timestamp, the cancelled worker must not overwrite it. This timestamp guard is a race safeguard, not a fencing token, lease, heartbeat or crash-recovery mechanism.

When cancellation happens during handler execution, roll back uncommitted database work first, persist failed/outcome_unknown, and never retry automatically. External side effects still require manual reconciliation.
