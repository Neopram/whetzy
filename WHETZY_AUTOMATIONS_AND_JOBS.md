> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Automatizaciones y trabajos de fondo

## Diagrama 13 — Procesos automáticos (real)

```mermaid
flowchart TD
    BOOT["Arranque de cada worker<br/>main.py lifespan"] --> RAG["rag.build_bg<br/>una vez"]
    BOOT --> REG["registry.load<br/>DKT o heurística"]
    BOOT --> JW["job_worker_loop<br/>cada 5 s"]
    BOOT --> AP["account_purge_loop<br/>cada 6 h, lock 290305"]
    BOOT --> RP["referral_program_loop<br/>cada 6 h, lock 290303"]
    BOOT --> PJ["periodic_jobs_loop<br/>cada hora, lock 290304"]
    JW --> JT[("tabla jobs")]
    JT -->|"nadie la alimenta en el repo"| NONE["sin trabajos reales"]
    PJ --> R1["recordatorio de renovación 7 días<br/>solo Paddle y Stripe"]
    PJ --> R2["reactivación<br/>flag apagado"]
    PJ --> R3["newsletter mensual<br/>flag apagado"]
    PJ --> R4["liquidaciones de instructores<br/>solo día 15, marketplace apagado"]
    PJ --> R5["caducidad de créditos y aviso"]
    PJ --> R6["retención: logs 90 d, huellas 30 d"]
    PJ --> R7["learning_credits"]
    EXT["Disparadores externos"] --> WH["webhooks Paddle, RevenueCat, Stripe"]
    EXT -.->|"sin llamador en el repo"| PUSH["POST /push/streak-reminder<br/>clave X-Admin-Key"]
```

## Hallazgos (Verificado salvo indicación)

| ID | Hallazgo | Evidencia |
|---|---|---|
| A-1 | **Ninguna fila de `jobs` la crea el código del repo**: el worker consume una cola sin productor interno. Implementado: `run_payouts`. `reactivation_check` está ahora deshabilitado en la cola porque el envío de correo es fire-and-forget y no ofrece acuse de entrega; el scheduler periódico sigue ejecutando el servicio fuera de la cola. Los tipos legacy `send_email`, `export_csv` y `dkt_retrain` también están deshabilitados. Una fila legacy se marca `failed` con `job_type_disabled`; no hay falso `done` ni retry automático. | `services/job_worker.py` (registro, clasificación de tipo deshabilitado y transición terminal); `backend/tests/test_background.py` (tests escritos, no ejecutados) |
| A-2 | **El recordatorio de racha por push depende de un llamador externo** que no está en el repo (`POST /push/streak-reminder` con `X-Admin-Key`); y el service worker no tiene manejador `push` (ver S-9). Dos eslabones rotos para la función completa | `push.py:186-226`; `frontend/public/sw.js` (3 listeners) |
| A-3 | Sin cron propio: el único disparador programado del repo es el cron de CI (`ci.yml:9`), que además falla (ver Testing) | `ci.yml:3-9` |
| A-4 | `job_worker.py` usa `datetime.utcnow()` (naive) en 3 sitios | `job_worker.py:73,94,99` |
| A-5 | Dos workers = dos bucles; los locks consultivos de Postgres evitan duplicados en `periodic_jobs_loop`, `referral_program_loop` y `account_purge_loop`. **No verificado:** que `job_worker_loop` use el mismo patrón (la lectura lo describe con `FOR UPDATE SKIP LOCKED`, que es seguro entre workers) | `job_worker.py` |
| A-6 | Reactivación y newsletter están **apagados por flag** (`REACTIVATION_EMAILS_ENABLED`, `NEWSLETTER_MONTHLY_ENABLED` = False en `config.py:211,213`); `models/campaign.py` no tiene escritor en la app, solo lo purga `periodic.py:340-352` | `config.py`; `grep` en esta misión |

## Lectura de subsistema — tareas periódicas

## 5. Tareas periódicas y asíncronas

Todas son bucles en proceso, arrancados desde `lifespan` (`backend/app/main.py:68-81`). Como hay 2 workers de gunicorn, corren dos bucles; un lock de Postgres deja pasar a uno por vuelta.

| Tarea | Frecuencia | Qué hace | Código |
|---|---|---|---|
| `rag.build_bg` | Una vez al arrancar | Indexa contenido para el tutor | `services/ai/rag.py:216-227` |
| `registry.load` | Una vez al arrancar | Carga checkpoint DKT; sin checkpoint, heurística | `ml/registry.py:128-135` |
| `job_worker_loop` | Cada 5 s (x2 si error) | Reclama exactamente una fila por ciclo con `FOR UPDATE SKIP LOCKED`; `max_jobs>1` se rechaza. Solo `run_payouts` está registrado. `reactivation_check`, `send_email`, `export_csv` y `dkt_retrain` fallan explícitamente con `job_type_disabled`. No hay productor interno de jobs. | `services/job_worker.py`; tests escritos, ejecución bloqueada por falta de runner |
| `account_purge_loop` | Cada 6 h, lock 290305 | Purga cuentas vencidas (`purge_due`) | `services/account_deletion.py:44-46`, `:304-333` |
| `referral_program_loop` | Cada 6 h, lock 290303 | Activa y abona referidos maduros | `services/economy.py:33`, `:758-799` |
| `periodic_jobs_loop` | Cada hora, advisory lock 290304 | Ejecuta en orden: recordatorio de renovación (solo Paddle/Stripe, 7 días), reactivación (flag apagado), newsletter (flag apagado), liquidaciones (solo día 15), caducidad de créditos, aviso de caducidad, retención de logs (90 días; huellas 30), `learning_credits` | `services/periodic.py:35-36`, `:94-134`, `:185-255`, `:312-408`, `:432-477` |

- **Ninguna fila de `jobs` la crea el código del repo.** El único productor es el modelo (`models/__init__.py:41`) y el consumidor el worker. Los handlers encolables a mano existen, pero no hay endpoint que los encole.
- **Disparadores HTTP que llegan de fuera:** Stripe `POST /api/v1/billing/webhook` (`endpoints/billing.py:90`), RevenueCat `POST /api/v1/billing/revenuecat/webhook` (`:149`), Paddle `POST /api/v1/webhooks/paddle` (`endpoints/webhooks.py:102`), callback de Apple (`endpoints/oauth.py:244`) y `/metrics` (`main.py:184`). Las URLs de estos proveedores y el scraper de `/metrics` no están en el repo.
- **Cron externo:** no hay ninguno en el backend. El único disparador programado del repo es el cron nocturno de `ci.yml:9`.


## Correo y push desde las tareas (lectura de subsistema)

## 4. Correo

**Proveedores** (`backend/app/services/email.py`): Resend por API HTTP (`:515-541`), SMTP (`:493-512`) y log-only con outbox JSON en no producción (`:544-567`). Orden automático Resend > SMTP > log (`:570-601`); `EMAIL_PROVIDER` fuerza uno (`config.py:193`). `describe_config` (`:608`). Un fallo cae a log (`:646-665`). Envío en hilo (`:667-683`).

**Plantillas** (`_TEMPLATES`, `:46`, 15 claves ES/EN): welcome, email_verification, password_reset, support_ticket, reactivation, credit_expiry, renewal_reminder, newsletter_confirm, newsletter_monthly, support_resolved, security_2fa_on, security_2fa_off, security_password, account_deletion, user_report_alert.

**Tipos de mensaje y quién los dispara:**
- Servicio: welcome (`auth.py:602`, `oauth.py:529`); verificación (`auth.py:161,663`); reset (`auth.py:691`); seguridad (`auth.py:540,741`; `auth_hardening.py:163,253`); borrado (`auth.py:463`); renovación 7 días antes, solo Paddle/Stripe (`periodic.py:42,94-112,122`).
- Reporte a `OWNER_EMAIL` (`moderation.py:58-62`, `send_report_alert` `email.py:718`).
- Confirmación de newsletter, doble opt-in (`newsletter.py:165`).
- Marketing: reactivación, cada 14 días sin estudiar, cada 60 de frecuencia (`periodic.py:185-257`; flag `periodic.py:195`); caducidad de créditos ≥200, aviso 7 días antes (`periodic.py:264-310`); newsletter mensual (`periodic.py:137-184`; flag `periodic.py:149`).
- Sin llamadas: `send_support_ticket` (`email.py:712`) y `send_support_resolved` (`email.py:729`).

**Bajas.**
- Usuarios: `User.marketing_emails_opt_out` (`models/user.py:66`), filtrado en `periodic.py:205` y `:289`. `PATCH /email/preferences` (`email_prefs.py:104`). `GET /email/unsubscribe` ya aplica la baja (`email_prefs.py:67,72`, estado modificado por GET). `POST` one-click en `email_prefs.py:92`.
- Newsletter: `unsubscribed_at` (`models/newsletter.py:39`); `GET/POST /newsletter/unsubscribe` (`newsletter.py:268,284`); cooldown de 5 min en reenvío (`newsletter.py:48,212`).
- Token: `create_unsubscribe_token`, 400 días (`core/security.py:114-118`).

**Cabeceras.** `_unsubscribe_headers` (`email.py:476-490`) añade `List-Unsubscribe` y `List-Unsubscribe-Post: One-Click` solo si hay URL. La reciben reactivación (`email.py:735`), caducidad (`:748`) y newsletter mensual (`:770`). Se envían por SMTP (`:493-512`) y Resend (`:515-541`). El resto de correos de servicio no las lleva. El pie `_wrap` (`email.py:420`) pone el enlace de baja solo para marketing.

## 5. Push

**Suscripción.** El navegador pide la clave en `GET /push/vapid-key` (`push.py:94`; 503 sin VAPID) y se suscribe con `PushManager` (`frontend/src/hooks/usePushNotifications.ts:17-24,91-105`). El hook envía `POST /push/subscribe` (comentario `:7`). En backend (`push.py:107`), el endpoint debe ser `https` y no un literal IP privado (`push.py:55`, `:113`). Upsert por (usuario, endpoint) y límite de 10 (`push.py:132`; `config.py:254`). Tabla `push_subscriptions` (`models/push_subscription.py:16`). Baja con `DELETE /push/subscribe` (`push.py:149`).

**Preferencia.** `push_streak_enabled`, activa por defecto (`models/user.py:62`), desactivada al borrar la cuenta (`account_deletion.py:250`), alternable con `PATCH /push/preferences` (`push.py:174`; `frontend/src/pages/ProfileScreen.tsx:135`).

**Disparadores:**
- Reto de duelo: `duels.py:231-240` (tag `duel-challenge`), sin consultar la preferencia.
- Racha: `POST /push/streak-reminder` (`push.py:186-226`, tag `streak-reminder`). Candidatos con racha >0, preferencia activa, sin estudio hoy y sin aviso hoy. Requiere clave K.

**Envío.** `services/push_service.py:54`. Sin VAPID no envía (`:40-41`). Hilo con timeout de 10 s (`:27`). Un 410 borra la suscripción (`:116-118`).

**Service worker.** `frontend/public/sw.js` solo tiene listeners de `install`, `activate` y `fetch` (`:33,43,58`). No hay `push` ni `notificationclick`.

## 8. Apagado por flag, sin uso o solo documentación

**Apagado por configuración** (`backend/app/core/config.py`):
- `REACTIVATION_EMAILS_ENABLED=False` (`:211`): sin correos ni códigos de reactivación.
- `NEWSLETTER_MONTHLY_ENABLED=False` (`:213`).
- `REFERRALS_PAUSED=False` (`:297`): pausa manual, desactivada.
- `SENTRY_DSN=""` (`:225`): Sentry desactivado.
- `ANALYTICS_EVENTS_RETENTION_DAYS=0` (`:236`): sin purga.
- `METRICS_ENABLED=True` (`:224`, `main.py:120`).

**Apagado por variables vacías:**
- VAPID vacío: push inactivo (`push_service.py:40-41`, `push.py:94-100`).
- Sin RESEND ni SMTP: log-only (`email.py:570-601`, `:649-657`).
- `CONTENT_ADMIN_KEY` vacío: rutas K devuelven 403 (`config.py:231`, `admin_auth.py:44-57`).
- `OWNER_EMAIL` vacío: no hay alerta de reporte (`moderation.py:58-66`).
- `EMAIL_OUTBOX_DIR` solo fuera de producción (`email.py:552-557`).

**Código sin uso:**
- `send_support_ticket` y `send_support_resolved` (`email.py:712,729`).
- `models/campaign.py:51,109`: sin escritor en la app; solo lo purga `periodic.py:340-352`.
- `core/admin_auth.py:116` (`require_admin` con HMAC): sin uso; `authz.py:40` solo lo lista.
- `GET /admin/ops/errors` devuelve null (`admin.py:413-428`).

**Solo documentación:**
- `docs/COMMAND_CENTER.md:231-242` lista módulos pendientes (costes de IA, contabilidad) que no aparecen en `registry.ts`.

**Contraste con `docs/COMMAND_CENTER.md`:**
- Dice que cada endpoint exige dueño y 2FA (`:20`). Falso para las rutas K (analytics, content, push-streak).
- Dice que `hmac.compare_digest` está en `content.py` y `push.py` (`:72-81`). La comparación vive ahora en `admin_auth.py:44-57`.
- Confirma que el HMAC no lo usa ninguna ruta (`:79-81`) y que las acciones de la lista de Fase 0 ya escriben fila (`:72`), salvo lo indicado en §2.



## D02/D09/D12 — nuevos requisitos de automatización

El catálogo D01–D15 en `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` incluye inteligencia curricular, gobernanza de IA y resiliencia. Cualquier monitor de fuentes o job nuevo debe tener fuente/licencia, idempotencia, locks, límites, backoff explícito, dead-letter/recuperación cuando aplique, observabilidad, presupuesto, owner y rollback. No publicar contenido ni promover modelos automáticamente sin revisión/aceptación.

### Actualización evolutiva — handler legacy de jobs (2026-11-29)

La auditoría sobre la rama #489 confirma que no hay productor interno de filas `Job` (ninguna ruta/servicio encola trabajos mediante `Job(...)`); las operaciones de email ya usan `app.services.email` directamente y DKT permanece offline-only. No se debe fabricar un productor para poblar una cola que hoy no tiene contrato.

Cambio en la rama:
- `send_email`, `export_csv` y `dkt_retrain` se retiran del registry ejecutable. Sus nombres de función se conservan solo para compatibilidad de importación, pero lanzan `DisabledJobTypeError` si se invocan directamente.
- `execute_job` clasifica esos job types como deshabilitados con código `job_type_disabled`; los tipos desconocidos se clasifican como `unknown_job_type`.
- El worker existente conserva la política fail-closed: una fila legacy pasa a `failed`, registra error y `completed_at`, no produce `done` ni se reintenta automáticamente.
- Se añadieron tests que prueban las tres clases de fila, el estado terminal y que no existe un handler registrado.

**No equivale a completar email en cola, exportación CSV o entrenamiento DKT online.** Esas capacidades siguen deshabilitadas hasta que exista contrato de datos, autorización, productor, idempotencia, límites y aceptación. No convertirlas en no-op ni devolver éxito simulado.

Pendiente del worker: no existe aún lease/token con recuperación segura de filas `running` después de un crash del proceso, y no hay budgets/timeout por tipo de job ni política de retry persistente. No marcar resiliencia total. Diseñar la recuperación con estados `outcome_unknown`/idempotency antes de reencolar trabajos que puedan tener side effects. Tests escritos, no ejecutados.

### Reconciliación de cola legacy — HEAD PR #489 (2026-11-29)

`backend/app/services/job_worker.py` ya no contiene `NotImplementedError` para los handlers de ejemplo. `send_email`, `export_csv` y `dkt_retrain` no se registran como ejecutables; se clasifican en `_DISABLED_JOB_TYPES` y generan `DisabledJobTypeError`. `UnknownJobTypeError` cubre cualquier otro tipo sin handler. El worker existente registra esas filas como `failed`, con error explícito y timestamp terminal, sin marcarlas `done` ni reintentarlas.

El único handler de negocio actualmente registrado es `run_payouts`. `reactivation_check` se bloquea por falta de confirmación durable del email. No hay productor interno de filas Job. Se añadieron cuatro casos de test (tres tipos legacy parametrizados, uno desconocido y verificación previa de disabled); tests escritos, no ejecutados.

Sigue abierta la recuperación de filas `running` después de crash, timeouts por tipo, idempotencia/reconciliación de side effects y dead-letter. No confundir la desactivación segura de tipos sin contrato con implementación de email/CSV/DKT en cola.


## Continuidad 2026-11-29 — cancelación y resultados inciertos

El worker reclama un trabajo por iteración por defecto, no un lote anticipado de diez. Al recibir cancelación durante la ejecución o antes de persistir su estado terminal, intenta registrar `failed` con `job_execution_cancelled_outcome_unknown`, `result=null` y timestamp terminal; luego propaga la cancelación para permitir el apagado. No se reencola ni reintenta automáticamente: el efecto externo podría haber ocurrido.

Esto reduce trabajos abandonados que todavía no habían empezado y hace visibles los resultados inciertos. No implementa leases, heartbeats ni recuperación automática de filas `running`; hacerlo sin fencing token e idempotencia específica por handler sería inseguro. Pruebas escritas/no ejecutadas: `backend/tests/test_background.py`. Ver `docs/CONTINUITY_2026-11-29_API_WORKER.md`.


### Cancelación durante claim vs. ejecución

- **Antes de entrar al handler:** rollback + liberación a `queued`, porque todavía no hubo side effect.
- **Durante el handler o commit terminal:** `failed` + `job_execution_cancelled_outcome_unknown`; no reencolar, porque el resultado externo puede ser incierto.
- Si la persistencia de cualquiera de esos caminos falla, el log deja la incidencia para revisión manual; no se afirma que la fila quedó recuperada.


La liberación tras rollback del claim es condicional a `job.id`, `status=running` y timestamp exacto de la reclamación. Esta guarda evita que la limpieza de un worker cancelado sobrescriba una reclamación sucesora. No equivale a lease distribuido completo ni autoriza requeue de trabajos cuyo handler ya comenzó.

### Claim cancelado antes del handler — protección contra reescribir una reclamación sucesora

Si se interrumpe el commit que marca un lote como running, ningún handler ha empezado. La rama ejecuta rollback y libera filas únicamente cuando siguen en estado running y conservan el mismo started_at de la reclamación original. Si un segundo worker ya reclamó la fila y actualizó el timestamp, la operación de liberación no modifica esa reclamación.

Este control reduce el riesgo de que el worker cancelado sobrescriba el estado del worker sucesor. La prueba simula esa carrera en test_cancelled_claim_releases_unstarted_job_back_to_queue y comprueba que la segunda reclamación sigue running. Está escrita, no ejecutada. El timestamp guard no es un lease token ni cubre un kill del proceso/host fuera del handler.


## Ownership del worker — UUID persistido (2026-11-29)

La revisión final de concurrencia introduce `jobs.claim_token` nullable. Cada claim asigna UUID por job; cleanup y transiciones terminales verifican ID + estado + UUID. La identidad no depende de la precisión del reloj. Se limpia el token al terminar o liberar un claim que nunca entró al handler.

- Cancelación antes del handler: rollback y liberación condicional a `queued`.
- Cancelación/error después de iniciar el handler: `failed` con outcome desconocido; no requeue ni retry automático.
- El COMMIT terminal ambiguo se reconcilia sin sobrescribir un `done` ya persistido.
- Un handler rechazado antes de iniciar (unknown/disabled type) termina en fallo determinista.
- Migración `20261130_job_claim_token`; downgrade protegido si hay tokens activos o residuales.

No se ha añadido lease expiry, heartbeat, DLQ ni idempotencia externa por proveedor. Las filas `running` antiguas sin token precisan triage; no se recuperan automáticamente. Pruebas escritas, no ejecutadas.


### Jobs legacy en estado running

Las filas antiguas con `status='running'` y `claim_token IS NULL` permanecen para triage manual; no se reencolan automáticamente. El Runbook contiene una consulta SELECT que muestra ID, tipo, inicio y presencia del UUID, sin user_id ni payload. Un filtro temporal (15 minutos en el ejemplo) no es un timeout contractual y no autoriza requeue. Primero se correlacionan logs y efectos externos.


Los errores de handler/DB no se copian literalmente a `Job.error` ni a logs; se registra el código de resultado y el nombre de la clase de excepción. No añadir payloads, tokens, emails ni mensajes crudos de proveedor a los logs de worker.


## Actualización 2026-11-29 — job leases en PR #489

La implementación más reciente de la rama #489 ya no debe describirse como carente de lease/heartbeat para los jobs nuevos:

- Cada claim recibe UUID de propiedad, `heartbeat_at` y `lease_expires_at`.
- Lease 120 s; heartbeat cada 30 s en sesión separada; timeout de renovación 15 s.
- El worker cancela el handler al perder ownership o no poder renovar; su resultado se considera incierto.
- Un lease vencido se marca `failed` y requiere reconciliación manual. No se reencola automáticamente, porque el handler podría haber completado un efecto externo.
- Las filas legacy `running` sin token/lease no se recuperan solas.
- Nuevos índices cubren expiración y selección de jobs queued.

**Estado de verificación:** código, migración y regresiones añadidos a la PR #489; no hay ejecución acreditada de suites ni migración PostgreSQL. Este addendum describe el estado de la rama, no lo desplegado en producción. La PR sigue en draft y sin merge.


### Enmienda de seguridad 2026-11-29 — claim unitario y payouts

- El worker reclama exactamente un job por ciclo (`max_jobs=1`); los lotes mayores se rechazan hasta implementar y probar heartbeat simultáneo para todos los claims pendientes.
- `run_payouts` ya no simula el día 15: usa la fecha UTC real. Los registros de payout se seleccionan con `FOR UPDATE SKIP LOCKED` y pasan de `pending` a `processing` una sola vez bajo locks concurrentes.
- Este handler no transfiere dinero. La ejecución material del pago sigue bajo revisión y acción del owner.
- Pruebas añadidas para estas tres invariantes; pendientes de runner funcional.


### Deadlines de ejecución por handler — 2026-11-29

El registro de handlers admite límites de tiempo explícitos. Defaults de la rama #489: 900 s general y 120 s run_payouts. `reactivation_check` está deshabilitado en la cola hasta que exista acuse durable de entrega. El agotamiento del deadline deja el job en failed con job_handler_timeout_outcome_unknown; no hay retry automático. Un timeout de proveedor se conserva separado del timeout del worker. Todo handler debe propagar cancelación cooperativa y documentar cómo reconciliar efectos externos parciales.


### Invariante adicional de lease — 2026-11-29

Un claim UUID sin `lease_expires_at` válido no puede completar como done. El reaper trata expiración nula o pasada como estado inválido y lo marca failed con resultado incierto; nunca requeue automático. Regresión escrita para la rama #489; ejecución pendiente por bloqueo de runner.
