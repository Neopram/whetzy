# Continuidad técnica — 2026-11-29 — timeout de body y jobs fail-closed

**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**SHA de implementación al redactar:** `546ca0237f30bf9fcd8e0d35cea85013740e0f9f`  
**PR:** #489 — abierta, Draft  
**Base:** `master`  
**Estado de esta nota:** evidencia de código y pruebas escritas; ejecución pendiente.

## 1. Corrección incremental del timeout JSON

La revisión de `frontend/src/services/api.ts` encontró que `fetchJsonWithTimeout()` capturaba cualquier excepción de `response.json()` y la convertía en `data = null`. Si el AbortSignal se disparaba mientras se leía el body, el `AbortError` podía quedar absorbido y el wrapper exterior no recibía el timeout.

Corrección aplicada:
- Los errores de parseo no relacionados con cancelación siguen tolerándose como body vacío/no JSON.
- Si el signal de la operación ya está abortado, se propaga el error.
- `withRequestTimeout()` puede convertir entonces el timeout de deadline en `ApiError(408)` con `outcome=unknown`.
- Una cancelación iniciada por el caller sigue siendo cancelación; no se presenta como timeout de servidor.
- No se reintenta automáticamente ninguna mutación con resultado ambiguo.

Prueba añadida en `frontend/src/test/services.api.test.ts`: body JSON que queda pendiente, deadline de 8 segundos, signal abortado, error 408 `request_timeout` y una sola llamada fetch.

Commits:
- `b4810e22e63b4c9245890be7c2bfb510d3e1e44a` — corrección de propagación AbortError.
- `546ca0237f30bf9fcd8e0d35cea85013740e0f9f` — regresión del body JSON bloqueado.

**No afirmar TESTED:** la prueba está escrita, pero no se ha ejecutado en runner.

## 2. Estado de jobs

En `backend/app/services/job_worker.py`:
- `send_email`, `export_csv` y `dkt_retrain` se mantienen fuera del registry ejecutable.
- Las filas legacy de esos tipos fallan con `job_type_disabled`, motivo explícito y estado terminal `failed`.
- Los tipos desconocidos fallan con `unknown_job_type`.
- Los nombres legacy conservan wrappers importables para no romper imports antiguos, pero no se registran como handlers activos.
- Corrección posterior: solo `run_payouts` permanece registrado como handler aprobado. `reactivation_check` se deshabilitó en la cola porque el email usa dispatch fire-and-forget y no permite confirmar entrega; el servicio periódico sigue existiendo fuera de la cola.
- El claim vigente usa `FOR UPDATE SKIP LOCKED` para reclamar exactamente una fila por ciclo; los lotes mayores que uno se rechazan antes de consultar la base.

Tests escritos en `backend/tests/test_background.py` cubren el ciclo de vida de tareas, logging de errores, tipos legacy y tipo desconocido. No se han ejecutado.

Pendiente, sin ocultarlo:
- lease/visibility timeout y recuperación de filas `running` tras caída;
- límites de ejecución por tipo de job;
- retry/backoff persistente solo para operaciones con idempotencia demostrada;
- dead-letter y observabilidad de terminal states;
- reconciliación de side effects externos antes de reintentar;
- pruebas PostgreSQL multi-worker, crash/restart y shutdown.

No se inventan productores ni contratos para reactivar handlers deshabilitados.

## 3. CI — evidencia y límite

El commit `32aec4556cf6d2cbffa9ab53849ca1514d399881` tuvo el run `46270465241`. Los jobs backend, frontend, E2E y Android terminaron en `failure`; la consulta de jobs devuelve `steps=null` y no expone ejecución de comandos. Esto no es PASS ni demuestra un defecto funcional.

Los commits de corrección posteriores aún requieren un run asociado a su SHA exacto y jobs con steps/logs reales. No se repiten retries idénticos sin causa nueva.

## 4. Invariantes preservadas

- No se modificó `master`, no hubo merge ni despliegue.
- No se aplicaron migraciones ni se tocaron datos de alumnos.
- No se activaron feature flags, pagos, proveedores ni jobs nuevos.
- No se cambió el contrato comercial, las reglas académicas ni la política de privacidad.
- El timeout en una mutación se representa como resultado incierto; el usuario debe reconciliar estado antes de repetir.
- La ausencia de pruebas ejecutadas permanece explícita.

## 5. Aceptación siguiente

1. Ejecutar Vitest para `services.api.test.ts` y `hooks.useExperiment.test.tsx` en el SHA final.
2. Ejecutar typecheck, lint y build del frontend.
3. Ejecutar `backend/tests/test_background.py` y suite backend.
4. Probar PostgreSQL con dos workers, bloqueo `SKIP LOCKED`, caída tras claim y recuperación controlada.
5. Definir política de lease y reintentos por tipo, con Owner approval cuando existan side effects.
6. Asociar logs y resultados a SHA, entorno y comando; actualizar el ledger sin alterar estados DONE no demostrados.


## Segunda revisión del mismo límite — propagación en todos los caminos JSON

La búsqueda de todos los `response.json()` del cliente encontró tres catches adicionales que podían absorber aborts:
- refresh de sesión (`doRefresh()`);
- body de respuestas HTTP no exitosas en el cliente común;
- body de error de login.

Se actualizaron para tolerar body inválido/vacío solo cuando la operación no fue abortada. Si el signal está abortado, propagan el error al wrapper de deadline. En refresh, el timeout queda clasificado como `unavailable`, nunca como refresh exitoso ni como sesión inválida.

Regresiones añadidas:
- timeout durante el body de una respuesta no-2xx;
- timeout durante el body del refresh 200, sin declarar sesión renovada ni expirar la sesión;
- la regresión anterior de `fetchJsonWithTimeout()` con body pendiente.

Commits adicionales:
- `a239db7cb9fc2639372f5ff9f6e5528d0a09295d` — propagación de abort en refresh, errores HTTP y login.
- `c939dd21493b1d2a528e978cb7c13e430e36e997` — pruebas de body no-2xx y refresh bloqueado.

Estas pruebas siguen siendo TESTS_WRITTEN, no TESTED. No hay runner local ni remoto acreditado en esta intervención.


## Corte GitHub tras esta oleada

Consulta del 2026-11-29:
- PR #489: OPEN / DRAFT; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- HEAD antes de este último commit documental: `5b93c6434a4ad880ec405f8da395415ddee3d21e`.
- Compare contra master: 1.130 commits ahead, 0 behind, 300 paths en el diff.
- La API de PR devolvió `mergeable=true` en la consulta más reciente; otra lectura intermedia devolvió false. Es un metadato recalculable, no un gate de aceptación ni autorización.
- No aparece un workflow run asociado a `5b93c6434a4ad880ec405f8da395415ddee3d21e` en la consulta de runs de PR.
- El run anterior `46270465241`, para `32aec4556cf6d2cbffa9ab53849ca1514d399881`, tiene cuatro jobs failure sin steps; no demuestra ejecución ni fallo de tests.
- El comentario automático de Cloudflare indicaba build de preview en progreso para el commit `5b93c64`; no se inició un despliegue de producción desde esta sesión.

La PR #490 sigue separada, OPEN / DRAFT, en la rama documental `docs/horas-trabajo-2026-11-29`. No se fusiona ni se rebasea dentro de #489 sin reconciliación explícita.


### Reconciliación final del snapshot — 2026-11-29

Una nueva lectura de GitHub después de los commits documentales devuelve:
- HEAD pre-snapshot: `9c1dc525d70d39982b6fbe68aa9a32f9e4039aca`.
- 1.131 commits ahead, 0 behind, 300 paths respecto a master.
- PR #489 sigue OPEN / DRAFT. El campo `mergeable` alternó entre true y false en lecturas sucesivas; no se usa como prueba de conflicto resuelto ni como autorización. Revisar la respuesta de GitHub de nuevo antes de cualquier operación de integración.
- No hay workflow run asociado a este SHA en la consulta realizada.

Este addendum es documental; no altera la clasificación de las pruebas ni la preparación de release.

## Actualización de continuidad — deadlines de producto y baja push (2026-11-29)

### Rutas HTTP directas migradas al helper acotado
- useExperiment.ts: flags, 8 s, abort en unmount y fallback de flags vacío.
- usePushNotifications.ts: VAPID 8 s; subscribe/delete 12 s; operaciones browser 12 s; permission prompt 60 s.
- NewsletterForm.tsx: 12 s; timeout → uncertain con indicación de comprobar correo antes de reenviar.
- DistributionBanner.tsx: analytics best-effort 1,5 s y keepalive.
- StatusPage.tsx: health 5 s.
- La búsqueda en estos consumidores de producto ya no encuentra fetch directo; scripts, E2E y service worker conservan APIs propias por su naturaleza.

### Seguridad del consentimiento push
Perfil desactiva en este orden: push.unsubscribe() (DELETE backend confirmado + browser unsubscribe) y luego pushPreferences.update(false). Si DELETE falla, no se modifica la preferencia y el toggle conserva el estado anterior con error. Se añadieron tests para el caso de fallo y para el orden exitoso.

### Regresiones escritas
- frontend/src/test/hooks.useExperiment.test.tsx
- frontend/src/test/statusPage.checkHealth.test.ts
- frontend/src/test/landing.newsletter.test.tsx
- frontend/src/test/hooks.usePushNotifications.test.tsx
- frontend/src/test/profileScreen.pushPreferences.test.tsx
- frontend/src/test/services.api.test.ts (body exitoso bloqueado, body no-2xx bloqueado y refresh body bloqueado).

### Límite
Los tests no están ejecutados. Estos budgets de frontend no demuestran timeout de DB, proveedor AI, workers, service worker ni CDN. El run del SHA final debe ser consultado después de los commits; no contar steps=null como PASS ni como fallo funcional.


## Fiabilidad adicional — deadline duro y shutdown de jobs

### Cliente API

El wrapper `withRequestTimeout()` ahora combina:
- abortar el `AbortController` interno al vencer el deadline;
- competir explícitamente la operación con la promesa de deadline, de modo que un transporte que no observe AbortSignal no deje esperando al consumidor;
- una ruta independiente de cancelación del caller, propagada como `AbortError`;
- mapeo de timeout a `ApiError(408)` con `outcome=unknown`, sin reintento automático de mutaciones.

Se añadieron dos regresiones:
1. transporte que ignora deliberadamente AbortSignal y debe terminar al deadline;
2. cancelación del caller que debe terminar sin ser reclasificada como fallo de red.

### Background worker

- El tamaño por defecto del lote se redujo a un trabajo por reclamación. Evita marcar muchos trabajos como `running` antes de empezar a ejecutarlos y reduce filas abandonadas por caída entre elementos del lote.
- La persistencia del estado terminal quedó dentro del bloque protegido.
- Si la task se cancela durante la ejecución o antes de persistir su resultado, el job queda `failed` con `job_execution_cancelled_outcome_unknown`; se intenta persistir esa clasificación de forma protegida y se vuelve a propagar la cancelación para detener el worker.
- No se reencola automáticamente, porque el handler puede haber completado un efecto externo antes de la cancelación. Requiere reconciliación manual antes de cualquier reintento.

Test añadido en `backend/tests/test_background.py`: cancela un handler bloqueado, verifica el lote de tamaño 1, estado terminal failed, resultado nulo y código outcome-unknown.

**Límites:** no se añadió lease recovery ni stale-running requeue. Sin owner token/heartbeat/idempotency por handler sería inseguro recuperar automáticamente un trabajo cuyo side effect es incierto. La solución futura requiere lease renovable, fencing token, contrato de idempotencia y reconciliación por tipo.

Todas las pruebas de esta extensión están escritas; no han sido ejecutadas. El run `46271233191` para el SHA anterior `624b068995bdcadb89c9c5f084d86a740a420d2f` devuelve cuatro jobs en failure y `steps=null`; los commits posteriores aún requieren evidencia de ejecución.


## Última defensa de worker — cancelación durante el claim

La inspección de la ventana entre `claim_pending_jobs()` y el inicio del handler encontró otro caso de apagado: si se cancela durante el commit del claim, el job todavía no produjo efectos externos, pero podría quedar `running`.

Corrección:
- Si el commit del claim se interrumpe o falla, la sesión hace rollback.
- Los registros reclamados que aún no se han entregado a ningún handler se restauran a `queued`, sin timestamp de inicio ni error terminal.
- Se intenta persistir esa liberación antes de propagar el error/cancelación.
- Si la base de datos no permite guardar la liberación, se registra el error y el operador debe revisar la fila; no se simula la recuperación.

Prueba añadida en `backend/tests/test_background.py`: commit del claim lanza CancelledError; rollback + segundo commit liberan el job a queued.

## Últimas regresiones del wrapper API

Se añadieron dos pruebas más en `frontend/src/test/services.api.test.ts`:
- AbortSignal ya cancelado antes de iniciar una mutación: no se llama a fetch.
- Reader del body JSON que ignora AbortSignal: el wrapper igualmente finaliza al deadline, aborta la señal y devuelve `request_timeout/outcome=unknown`.

Con esto, las pruebas escritas cubren fetch colgado, JSON body colgado (también un reader que ignora abort), body no-2xx, refresh 200 colgado, cancelación previa y en vuelo, y no reintento de la mutación. Siguen sin ejecutarse debido a la indisponibilidad de runner remoto.


### Concurrencia: liberación de claim con fencing por estado/timestamp

Una revisión adversarial detectó que un rollback libera los row locks; otro worker podría reclamar la fila antes de que el worker cancelado intente restaurarla. Una actualización ORM incondicional podría entonces pisar la nueva reclamación.

La liberación fue endurecida con un UPDATE condicional: `id IN (claimed_ids) AND status='running' AND started_at=claim_timestamp`. Solo se libera el claim que todavía coincide exactamente con nuestra marca; si otro worker ya lo sustituyó, la fila no se toca. El UPDATE usa una escritura SQL condicional, no reasigna objetos ORM caducados tras rollback.

Tests escritos:
- claim commit cancelado libera fila no iniciada;
- el UPDATE de liberación contiene status + started_at;
- una reclamación sucesora con timestamp distinto permanece running.

No es un fencing token criptográfico ni un lease distribuido completo; es protección de la ventana concreta de rollback/reclaim. Aún faltan owner token persistente, lease renovable/heartbeat y reconciliación por tipo. Pruebas no ejecutadas.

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


## Identidad de claim persistida — UUID y transición terminal condicional

La revisión de concurrencia llevó la protección un paso más allá: un timestamp, aunque tenga precisión de microsegundos, no es un identificador de propiedad infalible. La rama incorpora ahora:

- `jobs.claim_token`: UUID nullable por compatibilidad hacia atrás.
- Cada reclamación genera un UUID nuevo por job y lo persiste junto a `status=running` y `started_at`.
- La liberación de claims no iniciados usa `id + status=running + claim_token`; si un worker sucesor ya reclamó la fila, su UUID distinto no coincide y no se modifica.
- Las transiciones a `done` o `failed` también exigen el mismo UUID y limpian el token al confirmar el estado terminal.
- Si un handler lanza una excepción después de comenzar, el resultado se registra como `job_execution_outcome_unknown`; no se etiqueta como fallo seguro ni se reintenta automáticamente.
- Si el COMMIT de `done` pierde su ACK, la recuperación intenta escribir outcome desconocido solo si la fila sigue `running` con el mismo token. Si el primer commit sí persistió `done`, el UPDATE condicional no coincide y conserva ese estado.
- Los tipos desconocidos/deshabilitados siguen siendo fallos deterministas porque se rechazan antes de invocar cualquier handler.

### Migración aditiva

Nueva revisión: `20261130_job_claim_token`, después de `20261130_admin_action_log_context`. Añade `jobs.claim_token UUID NULL`. El downgrade se niega a quitar la columna mientras exista cualquier token no nulo; no destruye propiedad de un claim activo.

Se actualizaron:
- `backend/app/models/job.py`
- `backend/app/services/job_worker.py`
- `backend/tests/test_background.py`
- `backend/tests/test_alembic_revision_graph.py`
- `backend/tests/test_job_claim_token_migration.py`

Regresiones escritas:
- liberación de claim no iniciado;
- claim sucesor con UUID distinto no puede ser liberado por el worker anterior;
- cancelación durante handler queda outcome-unknown;
- excepción del handler tras un posible side effect no es retryable;
- ACK perdido después de commit `done` no permite sobrescribir el estado;
- commit no persistido deja el job en estado manual-reconciliation;
- downgrade de migración se bloquea cuando hay tokens.

**Estado:** implementación y pruebas escritas; no ejecutadas. No se ha aplicado Alembic a SQLite/PostgreSQL. La cabeza fuente de la rama pasa a `20261130_job_claim_token`; el head desplegado permanece desconocido/no verificado.

**Límites restantes:** no existe lease con expiración/heartbeat, owner process metadata, retry/backoff persistente ni dead-letter formal. Las filas legacy `running` con `claim_token=NULL` no se recuperan automáticamente; requieren triage. El UUID es fencing de ownership por fila, no un mecanismo de idempotencia del proveedor externo.


## Triage manual de jobs antiguos

Para revisar filas `running` antiguas sin modificar datos, usar en la base de datos de diagnóstico autorizada una consulta read-only como:

```sql
SELECT
    id,
    job_type,
    status,
    started_at,
    CASE
        WHEN claim_token IS NULL THEN 'legacy/no-token'
        ELSE 'uuid-claimed'
    END AS claim_state
FROM jobs
WHERE status = 'running'
  AND (started_at IS NULL OR started_at <= now() - interval '15 minutes')
ORDER BY started_at NULLS FIRST, id
LIMIT 50;
```

El umbral de 15 minutos es un filtro de inspección, no un SLO ni una orden de recuperación; debe ajustarse a la duración observada de cada handler. No muestra `user_id`, payload ni error libre. No ejecutar UPDATE/requeue a partir de esta consulta. Para cada fila, correlacionar logs/efectos externos y decidir manualmente si el resultado fue aplicado antes de cualquier intervención.

## Diagnóstico CI más reciente del corte

Run `46273380932` para el HEAD `608694ad12e2ad0d41d11e34bd5cffe5e49c9f87`: backend, frontend, Android y E2E completaron en failure con `steps=null` y `logs_url=null`. No hubo checkout, instalación ni comandos de test demostrables. Se clasifica como EXTERNAL_BLOCKER / no execution, nunca como test failure ni PASS.


## Minimización de errores del worker y cobertura de login

Última revisión de seguridad:
- Los handlers y commits ambiguos siguen clasificados como `outcome_unknown`, pero el valor persistido ahora contiene solo el código de resultado y el tipo de excepción, no `str(exc)`.
- Los logs del worker registran `error_type` y el job ID/tipo; no imprimen el texto libre de excepciones de proveedor/DB, que podría contener tokens o datos personales.
- Los errores deterministas pre-handler (tipo legacy deshabilitado o desconocido) conservan su código estático; no se reactivan los handlers.

Test adicional en `frontend/src/test/services.api.test.ts`: timeout durante la lectura de un cuerpo de error de login 401; debe devolver 408/outcome unknown, abortar y realizar una sola llamada. Escrito/no ejecutado.


## Corte de continuidad posterior — PR #489 / HEAD 53b83dd

- PR #489: OPEN / DRAFT / unmerged; branch `feat/whetzy-clean-transform-2026-11-28`; base `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`.
- HEAD: `53b83dd42fb90a8e43291068036ec61df2b585f1`; 1.236 commits ahead, 0 behind, 300 paths en compare. La API de PR reporta 384 changed files en el metadata de PR; compare_commits devuelve un máximo/paginado de 300 paths. No confundir ambos contadores.
- Run `46274242112`: backend, Android, frontend y E2E en failure; steps vacíos y logs 404 BlobNotFound. No hubo evidencia de ejecución.
- La revisión estática confirma token UUID en modelo/migración/worker, una cabeza fuente esperada en `20261130_job_claim_token`, guards condicionales en release y terminal state, pruebas de carrera y minimización de mensajes. La revisión estática no sustituye pytest/ruff/mypy ni migraciones ejecutadas.
- La nueva prueba de login error-body timeout está escrita, no ejecutada.
- La PR sigue en Draft; no merge, deploy, migraciones productivas, cambios en master ni cambios en WI.


## Nota histórica — claims en lote sustituidos por claim unitario (2026-11-29)

En una iteración intermedia se probó liberar el tail de un lote cancelado (`_release_unstarted_batch_tail()`; commits históricos `2046d7ad` / `30109548`). Esa solución fue retirada antes de promoción porque el modelo de lease se inicia al reclamar y no debe crear múltiples trabajos running mientras el worker los procesa secuencialmente.

**Contrato vigente:** `claim_query()` y `claim_pending_jobs()` solo admiten una fila por ciclo (`max_jobs=1`). Cualquier llamada con un lote mayor falla antes de consultar la base. La regresión vigente es `test_worker_rejects_multi_job_claim_without_batch_lease_heartbeats`; el helper y la prueba de batch-tail ya no forman parte del código actual.

## Continuidad 2026-11-29 — lease, heartbeat y expiración segura del worker

### Contrato implementado en la rama #489

- Cada claim nuevo recibe un UUID `claim_token`, `heartbeat_at` y `lease_expires_at` dentro de la misma transacción de claim.
- Lease inicial: 120 segundos. Heartbeat: cada 30 segundos, usando una sesión SQLAlchemy independiente para no confirmar ni interferir con la transacción del handler. Deadline de renovación: 15 segundos.
- La renovación está condicionada a `id + status=running + claim_token + lease_expires_at > now`. Si no actualiza exactamente una fila, el worker pierde la propiedad: cancela el handler y clasifica el resultado como incierto.
- El éxito terminal exige que el UUID siga siendo propietario y que el lease no haya expirado. La actualización terminal limpia el UUID y ambos campos de lease.
- El loop del worker ejecuta `recover_expired_job_leases()` antes de reclamar trabajo. Los leases vencidos pasan a `failed` con `job_lease_expired_outcome_unknown`; nunca vuelven automáticamente a `queued`. Se requiere reconciliar efectos externos antes de cualquier reintento manual.
- Las filas `running` legacy sin UUID/lease no entran en la recuperación automática; requieren inspección operativa y reconciliación.
- Se añadieron índices para `(status, lease_expires_at)` y `(status, created_at, id)`.
- La migración `20261130_job_claim_token` ahora añade claim token, heartbeat, expiración e índices; el downgrade se niega mientras existan datos de propiedad/lease.

### Pruebas añadidas (escritas; ejecución pendiente)

- Claim crea UUID + heartbeat + expiración inicial.
- Renovación condicionada por UUID y estado.
- Pérdida de ownership detectada y handler cancelado.
- Timeout de renovación detectado y handler cancelado.
- Lease vencido finaliza como resultado incierto, nunca queued.
- Upgrade/downgrade protector de los campos e índices.

### Límites pendientes

- No hay retry automático para jobs con efectos externos. `run_payouts` debe mantener idempotencia propia, y cualquier handler nuevo debe declarar clave de idempotencia, reconciliación y clasificación de efectos antes de registrarse.
- La cancelación de coroutine no puede garantizar detener una operación externa que ignore cancelación. El fencing impide que el worker obsoleto confirme el estado, pero no revierte un efecto ya aceptado por proveedor.
- No se ejecutó todavía Alembic upgrade/downgrade/re-upgrade en PostgreSQL desechable ni en SQLite; las migraciones Alembic existentes requieren PostgreSQL.
- No se ejecutaron pytest, Ruff, mypy ni CI. La falta de runner sigue sin permitir certificar el nuevo HEAD.

### Estado de GitHub

La PR #489 permanece abierta y en draft. Esta oleada no modifica `master`, producción ni datos existentes. El HEAD/commits y el último run se registran en el cierre de sesión de esta conversación y deben volver a consultarse antes de otra promoción.


### Enmienda posterior — claim unitario y liquidaciones (2026-11-29)

- Se restringió `claim_pending_jobs()` a `max_jobs=1`. El worker procesa un trabajo por ciclo; no deja una cola de jobs `running` con leases que todavía no reciben heartbeat. Las llamadas con `max_jobs>1` fallan antes de consultar la base. Esto sustituye el enfoque anterior de liberar el tail de un lote cancelado: el claim en lote deja de estar soportado hasta que exista un heartbeat de lote completo.
- `run_payouts` ya no fuerza `today.replace(day=15)`; envía la fecha UTC real a `process_monthly_payouts`, por lo que un job insertado manualmente fuera del día 15 no puede saltarse el calendario.
- `process_monthly_payouts` ahora selecciona pendientes con `FOR UPDATE SKIP LOCKED` para serializar el paso de `pending` a `processing` frente al scheduler y otros workers.
- La liquidación de Whetzy solo prepara registros en `processing`; el pago efectivo sigue siendo una acción manual del owner. El worker no mueve dinero.
- Regresiones añadidas: rechazo de claims >1, fecha real del handler `run_payouts` y row-lock `skip_locked`. Todas están escritas; aún no se han ejecutado.


### Última guarda de ownership — token ausente (2026-11-29)

- `claim_query()` y `claim_pending_jobs()` rechazan explícitamente lotes mayores que uno. El contrato de lease es unitario de extremo a extremo.
- Si `process_pending_jobs()` recibe una fila `running` sin `claim_token`, ahora ejecuta un UPDATE fail-closed condicionado por `id + status=running + claim_token IS NULL` para marcarla `failed` con `job_claim_token_missing`. Si la fila cambió de estado/propietario, no sobrescribe al sucesor. No invoca el handler.
- Se añadió regresión `test_running_claim_without_uuid_fails_closed_instead_of_stranding`.
- La prueba está escrita pero no ejecutada; no existe CI PASS acreditado.


## Checkpoint exacto de CI — 2026-11-29 15:32 UTC

HEAD: `b564d00312e9066b322512c67f2e85f42381e569`  
Run: `46278977947` ([GitHub Actions](https://github.com/Neopram/whetzy/actions/runs/46278977947))

Los cuatro jobs del workflow CI (`backend`, `frontend`, `e2e`, `android`) terminaron en 1–2 segundos con `runner_id=0`, `runner_name` vacío y `steps=[]`. No hubo checkout, instalación, lint, test, build ni ejecución de comandos. Este estado **no es un test failure funcional** y tampoco es PASS.

La PR sigue en `Open · Draft`, sin merge. HEAD al checkpoint: `b564d00312e9066b322512c67f2e85f42381e569`; base master: `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`; comparación: 1.279 commits ahead, 0 behind. La API de GitHub reporta `mergeable=true` en esta última consulta.

La lista Git tree de este HEAD contiene 92 archivos de migración Alembic. Este es un recuento de inventario; no implica que `alembic heads` o `ScriptDirectory` se hayan ejecutado. Tampoco se validaron migraciones en PostgreSQL/SQLite disposable.

Bloqueo de Actions: la conexión puede leer el repositorio y confirma permisos `admin` del repositorio, pero no ofrece acciones de gestión de runners ni el endpoint de configuración de Actions. No atribuir el fallo a cuota, billing o permisos sin lectura de esos ajustes. No reintentar el mismo workflow mientras los jobs sigan sin runner.


### Deadlines de ejecución por tipo de job (2026-11-29)

- register_job_handler() admite timeout_seconds positivo por handler y guarda el contrato en _JOB_HANDLER_TIMEOUT_SECONDS.
- Deadline por defecto para handlers no configurados: 900 s (15 min).
- reactivation_check: deshabilitado en la cola hasta disponer de acuse durable de entrega; no tiene deadline de worker porque no se registra como handler.
- run_payouts: 120 s (2 min), ya que solo mueve filas a processing y no transfiere fondos.
- execute_job() distingue el timeout de su propio scope asyncio del TimeoutError lanzado por un proveedor. Solo el primero se convierte en JobHandlerTimeoutError / job_handler_timeout_outcome_unknown.
- Un deadline agotado cancela el handler y se registra como resultado incierto; no se reencola ni reintenta automáticamente.
- Regresiones escritas: cancelación por deadline, distinción de timeout de proveedor y persistencia de estado incierto sin requeue. Pendientes de ejecución.
- La cancelación sigue siendo cooperativa: un handler que capture y suprima CancelledError puede seguir trabajando. Los handlers deben propagar cancelaciones; el timeout no puede revertir efectos ya aceptados por un proveedor externo.


### Lease ausente — fail closed (2026-11-29)

- El reaper ahora trata como expirado/inválido todo job `running` con `claim_token` no nulo cuya expiración sea nula o esté en el pasado.
- Una transición terminal a `done` exige `lease_expires_at > completed_at`; un UUID sin expiración vigente no autoriza éxito.
- Los terminal states limpian claim token, heartbeat y expiración. Si una fila con claim inválido se repara, queda `failed` con resultado incierto; no se reencola.
- Regresión añadida: `test_terminal_success_is_rejected_when_lease_expiry_is_missing`; pendiente de ejecución real.


## Addendum final — calibración auditable y CAT/EAP enlazado (2026-11-29)

### BKT collector y registry

- El collector ahora exige `StudySession.assistance_audit_version == 1` además de `snapshot_version == 1`, `calibration_eligible is True`, outcome coherente y las tres banderas server-owned de asistencia explícitamente `false`. Las sesiones legacy quedan excluidas aunque su JSON contenga banderas aparentemente válidas.
- Para cada evento el collector recalcula la transición BKT desde `p_known_before`, resultado, `p_guess_override`/`p_g`, `p_s` y `p_t`. El posterior grabado debe coincidir; una transición manipulada rompe la cadena y no se usa como muestra.
- El registry rechaza conteos booleanos, muestra y usuarios incoherentes, número de secuencias distinto de usuarios, holdout con menos de 15 respuestas o mayor que la muestra, y ganancias que no coincidan con `(fitted_log_likelihood - baseline_log_likelihood) / response_count`.
- El registry también exige que los parámetros ajustados estén estrictamente dentro de los rangos que acepta el grid (`0.02 < p_l0 < 0.60`, `0.01 < p_t < 0.50`), además de validar parámetros preservados, versión, timestamps, digest y valores persistidos.
- La promoción inicial de la misma skill se serializa con `SELECT Skill.id FOR UPDATE`; también se bloquea la fila de parámetros cuando existe. No se reemplaza una calibración ya promovida mediante el flujo ordinario.
- Se añadieron tests para sesión legacy excluida, posterior congelado alterado, conteos booleanos, métrica de mejora fabricada, secuencia-count inconsistente y parámetros fuera de rango. Están escritos, no ejecutados por el bloqueo de runners.

### Placement CAT + EAP

- El replay combinado requiere que configuración, identidad, dificultad, discriminación, guessing y skill mapping del ítem CAT elegido sean exactamente los congelados en el posterior EAP. Dos replays independientes ya no bastan si divergen sus entradas.
- La prueba unitaria de divergencia CAT/EAP está añadida y la prueba de integración sobre un placement persistido comprueba el replay de selección, sitting y sesión.
- Límite conservado: la prueba demuestra consistencia con el pool congelado; no demuestra que la consulta viva incluyera todos los ítems elegibles ni impide que un administrador privilegiado reescriba la misma base y sus hashes.

### Estado de ejecución

- Estos cambios son código y tests de la PR #489, no producción. No se ha aplicado calibración real ni se ha promovido ningún conjunto de parámetros como resultado de estas pruebas sintéticas.
- El run `46281090739` para HEAD `6d83936a670bc44d52f19d9b41311622a905589f` tuvo cuatro jobs sin runner (`runner_id=0`, `steps=[]`, sin logs). No ejecutó pytest, frontend, E2E, Android ni migraciones. No se declara PASS.
- La validación runtime de Alembic y PostgreSQL desechable sigue pendiente; no se ejecutó `alembic heads`, upgrade, downgrade ni re-upgrade.


## Corrección de integridad — restauración del pipeline BKT por skill (2026-11-29)

En la auditoría directa del HEAD se detectó una regresión crítica: `bkt_params.py` aún declaraba en `__all__` `SkillPopulation`, `collect_populations`, `derive_params` y servicios relacionados, pero sus definiciones habían desaparecido de la rama. Eso impedía importar el calibrador y dejaba incompleta la derivación de priors aunque CI no ejecutara los jobs.

Se restauró el pipeline en la misma rama, manteniendo el registry/calibración reforzados:
- Población determinista de solo preguntas activas del pool `practica`, ordenada por skill/ID.
- Provenance por pregunta con tipo, cantidad de opciones, discriminación, guess rate y slip rate.
- Verificación al cargar que recalcula cada tasa desde los inputs congelados, comprueba los agregados, la skill, los IDs únicos/ordenados, el pool, la fórmula versionada y los parámetros persistidos.
- `refresh_skill_params` y `refresh_all_skill_params` vuelven a escribir provenance completa; conservan filas calibradas.
- Locks de skill y de fila de parámetros para serializar refresh y promoción inicial; el bulk consume los resultados de los locks y verifica referencias a skills existentes.
- `ensure_params` ya no cachea defaults si no existe población activa; un skill sin práctica no queda bloqueado con un prior vacío si posteriormente se activa/importa contenido.
- Discriminación cero mantiene compatibilidad con la fórmula histórica, que aplica un mínimo efectivo de 0,1; valores negativos/no finitos se rechazan.
- Se añadieron tests para provenance por pregunta manipulada, fórmula alterada, orden no canónico, carga posterior de contenido y exports públicos resolubles.

Commit de restauración: `e8b16c7526ae998e220f46dce389879f86843fa8`. Commits de endurecimiento/pruebas posteriores: `98acfaeb`, `aa44e50c`, `92d10aa2`, `732114c9` (revisar HEAD vivo antes de usar como SHA final).

Este hallazgo confirma que el CI real es imprescindible: los jobs no llegaron a importar ni ejecutar el módulo. No se afirma que pytest haya pasado.


### Alembic graph test — independencia del directorio actual

`backend/tests/test_alembic_revision_graph.py` ahora fija `script_location` a la ruta absoluta `backend/alembic` a partir de `__file__`. La prueba ya no depende de que pytest arranque desde `backend/`; el contrato de un head se verifica igual al ejecutar localmente desde la raíz. Sigue sin ejecutarse por falta de runner.


### BKT bulk refresh — serialización de población y locks de preguntas (2026-11-29)

- `refresh_all_skill_params()` ya no calcula toda la población antes de bloquear las skills. Primero descubre el conjunto candidato, bloquea las filas `Skill` en orden estable, vuelve a leer la población y aborta si el conjunto cambió durante la operación.
- `collect_populations()` lee las preguntas en una sola consulta MVCC después de adquirir los locks de Skill; el snapshot de la consulta es consistente. No se bloquean filas Question, evitando que un refresh prolongado retenga locks contra el editor de contenido.
- Los refresh individuales y la promoción de calibración mantienen el mismo orden de lock (Skill padre antes de fila `skill_bkt_params`), reduciendo la posibilidad de sobrescrituras o deadlocks entre refresh/promoción.
- Test añadido para verificar que el collector usa row locks; no ejecutado.


- Enmienda de rendimiento: se retiró la opción `lock_rows`; el collector es read-only y no bloquea preguntas en ningún modo. Solo los refresh de escritura mantienen el lock de la fila Skill padre durante la lectura y persistencia. Los dry-run/calibración no retienen locks de contenido.
