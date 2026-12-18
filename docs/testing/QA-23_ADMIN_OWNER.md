# QA-23 — Admin/Owner: replay de mutaciones privilegiadas

**Corte estático:** 2026-12-13  
**Rama:** `integration/whetzy-unified-2026-12-06`  
**HEAD de código inspeccionado antes de esta actualización:** `ad1af2fbe36c07ec50375b668630489810b01ab6`  
**Modo de validación:** `deferred`; todas las pruebas permanecen `NOT_RUN`.

## Alcance

QA-23-003 cubre las acciones de cuenta `POST /admin/users/{user_id}/actions/{action}`: sesión Owner viva, 2FA, UUIDv4, fingerprint canónico, reserva de clave, replay de éxito, persistencia de fallos conocidos, conflicto de clave reutilizada y consulta de estado.

QA-23-005 amplía esa disciplina a ocho mutaciones activas y establece un bloqueo seguro para la novena ruta. El inventario se contrastó con los routers montados en `backend/app/api/v1/router.py` y los handlers del HEAD indicado, no solo con la documentación.

## Estado de las rutas

| Ruta | Estado en el código | Efectos y contrato |
|---|---|---|
| `POST /admin/gdpr/deletions/{user_id}/cancel` | Replay implementado | Reserva con clave/fingerprint; mantiene orden de locks usuario → solicitudes GDPR; cancela todas las filas pendientes y aplica la transición de ciclo de vida en la misma transacción; replay devuelve la respuesta original. Una nueva clave tras no quedar borrados pendientes produce 404/409 según el estado persistido. |
| `POST /admin/billing/provider-events/{provider_event_id}/review` | Replay implementado | Reserva y bloquea la fila con `FOR UPDATE`; transición `manual_review` → `reviewed`; auditoría y resultado se confirman juntos. Significa “inspeccionado”; no hace refund ni cancelación externa. |
| `POST /admin/economy/referrals/{referral_id}/clawback` | Replay + serialización por beneficiario implementados | Bloquea el referral y después la fila del beneficiario **antes** de leer saldo/recuento; mantiene gasto FIFO, cierre del referral y ajuste del hito; misma clave devuelve resultado original. Se registra además un evento de auditoría secundario tras el commit de negocio. |
| `POST /admin/email/test` | Replay + clasificación conservadora del proveedor | Persiste `pending` antes de llamar al proveedor. Resend: solo 400/401/403/404/413/415/422/429 se clasifican como rechazo explícito y quedan `failed`; 408/409/425, otros estados, 5xx y fallos de transporte quedan `pending`. SMTP: solo errores de respuesta negativa explícita (auth/connect/HELO/sender/recipient/DATA) quedan `failed`; timeouts y desconexiones quedan `pending`. Ningún estado se reenvía automáticamente; el mismo key de un rechazo devuelve `action_previously_failed`, y el resultado ambiguo devuelve `action_outcome_unknown`. Los cuerpos de respuesta y destinatarios no se guardan en la auditoría. El éxito registra solo proveedor y si el destino era el propio Owner. |
| `POST /admin/promo/batch` | Replay y recuperación protegida implementados | Vincula la clave al lote y guarda solo IDs internos de filas promocionales y recuento en `AdminActionLog.data`; reconstruye los mismos códigos/CSV desde las filas persistidas. Los códigos redimibles no aparecen en action-log ni en la respuesta del endpoint read-only de estado. |
| `PATCH /admin/instructor/courses/{course_id}/status` | Replay + row lock implementados | Bloquea el curso, registra estado anterior/nuevo y resultado en la misma transacción. Una nueva clave cuando el estado solicitado ya es el actual devuelve conflicto. |
| `PATCH /admin/instructor/payouts/{payout_id}/status` | Replay + row lock implementados | Bloquea el payout y conserva `payout_date` en la respuesta almacenada. El handler modifica estado administrativo; **no transfiere dinero**. |
| `POST /admin/moderation/reports/{report_id}/resolve` | Replay + row lock implementados | Bloquea el reporte con `FOR UPDATE`, registra resolución y resultado en la misma transacción. Misma clave devuelve la respuesta original; nueva clave tras resolución terminal devuelve 409. |
| `POST /ml/rollback` | Deshabilitado de forma segura | Devuelve `503 durable_ml_rollback_unavailable`; no llama a `registry.rollback()` ni cambia el modelo cargado del worker. Permanece bloqueado hasta que existan versión deseada durable, convergencia/reload de todos los workers y recuperación tras reinicio. Tiene regresión fail-closed escrita. |

Las guardias `require_owner`, `require_admin` y `require_owner_2fa` exigen rol `owner` y 2FA. El nombre `require_admin` no concede acceso a una cuenta staff.

## Contrato común implementado

El helper compartido vive en `backend/app/services/admin_action_idempotency.py`.

1. Las mutaciones activas exigen `Idempotency-Key` UUIDv4 y un token Owner con `sid` vivo.
2. El fingerprint SHA-256 liga actor, sesión, método HTTP, ruta, recurso objetivo y comando canónico.
3. Un índice único en PostgreSQL arbitra dos reservas concurrentes de la misma clave.
4. Misma clave + mismo fingerprint + misma sesión devuelve la respuesta original sin repetir transición o efecto.
5. Misma clave con otra sesión, ruta, acción, objetivo o payload devuelve 409 `idempotency_key_reused`.
6. Un fallo de negocio conocido queda reservado como `failed`; repetir el mismo comando devuelve 409 `action_previously_failed`.
7. Un rechazo explícito del proveedor queda reservado como `failed`; repetir la misma clave devuelve 409 `action_previously_failed`. Si el resultado es incierto, queda `pending`; repetirlo devuelve 409 `action_outcome_unknown`. Ninguno de los dos estados se reenvía automáticamente.
8. Para mutaciones puramente PostgreSQL, reserva, cambio de estado y resultado se confirman atómicamente. Para correo, la reserva `pending` se confirma antes de contactar al proveedor.
9. `GET /admin/actions/{action}/status?idempotency_key=...` es solo lectura y nunca ejecuta/reintenta la operación. Para `promo_batch` devuelve recuento, no IDs internos ni códigos.
10. `AdminActionLog.data` guarda solo datos mínimos no sensibles; no contiene credenciales, payload crudo de proveedor ni códigos promocionales.

## Frontend y recuperación de la clave

Los wrappers de `frontend/src/services/api.ts` exigen que el llamador pase una clave explícita. Los componentes Admin generan y reutilizan la clave mediante `getAdminIdempotencyKey()`:

- La clave se persiste en `sessionStorage` por acción, recurso y hash SHA-256 del comando; el motivo y el body no se almacenan en claro.
- Un reload en la misma pestaña conserva la misma clave para el mismo comando.
- Un comando distinto usa otra clave y no sustituye la anterior, que puede corresponder a una operación cuyo resultado sigue incierto.
- La clave se limpia solo tras confirmar éxito del servidor.
- Si Web Crypto o `sessionStorage` no está disponible, la operación falla cerrada; no manda una mutación con una clave recién generada que no pueda recuperar tras perder la respuesta.

La cobertura de frontend está en `frontend/src/test/adminIdempotencyKey.test.ts`, `frontend/src/test/referralClawback.test.tsx` y `frontend/src/test/reportsPanel.test.tsx`.

## Pruebas y fixtures escritos

| Artefacto | Cobertura escrita |
|---|---|
| `backend/tests/integration/test_admin_mutation_replay_matrix.py` | Replay por ruta para GDPR, billing, clawback, promo, correo, curso/payout y moderación; outcome incierto del correo; requisito de clave/sesión; fallos 404 reservados y reintento idéntico bloqueado. |
| `backend/tests/integration/test_admin_email.py` | Clasificación HTTP de Resend (rechazos permitidos frente a 408/409/425/5xx ambiguos), rechazo SMTP explícito y rechazo Owner persistido como `failed` sin segundo envío. |
| `backend/tests/unit/test_admin_mutation_replay_pg.py` | Reserva de la misma clave desde sesiones PostgreSQL independientes y serialización de dos clawbacks distintos para el mismo beneficiario. |
| `backend/tests/integration/test_admin_mutation_http_concurrency_pg.py` | Dos clientes HTTP con `AsyncSession` independientes y una barrera justo antes de `reserve_admin_action` fuerzan la carrera del índice único en GDPR, billing, clawback, promo, curso/payout y moderación; el fake de correo fuerza `pending` durable mientras el duplicado recibe 409 y no repite envío. Verifica una sola fila de acción y tres códigos promocionales, no seis. |
| `backend/tests/integration/test_ml_rollback.py` | Verifica que ML rollback devuelve 503 y nunca llama al registry en memoria. |
| `backend/tests/fixtures/admin_mutation_replay.json` | Actores, recursos y proveedores sintéticos; no PII, secretos ni proveedores live. |
| `backend/tests/authz_matrix.json` | Incluye el endpoint read-only genérico de estado de mutación. |

**Estado del caso:** QA-23-005 permanece `EXISTING_NOT_RUN`: las ocho mutaciones activas tienen replay y carreras HTTP concurrentes escritas para PostgreSQL con sesiones independientes; correo cubre éxito, rechazo explícito persistido como `failed`, rechazo SMTP/HTTP y resultado ambiguo `pending` sin segundo envío. La regresión de ML mantiene el endpoint deshabilitado. Esto solo indica que los artefactos están escritos: todos siguen `NOT_RUN`, sin evidencia de ejecución ni certificación.

## Exclusiones

`POST /admin/content/studio/validate` y `POST /admin/content/studio/diff` no persisten mutaciones y quedan fuera de esta matriz. También quedan fuera los GET de lectura y la decisión separada QA-23-004 sobre visibilidad de exportaciones/retención de IP.

## Evidencia y límites

Este corte es una revisión estática del repositorio. No se ejecutó código, tests, builds, typecheck, lint, validadores, migraciones, auditorías, proveedores, scanners ni workflows. Los tests y contratos están escritos, no superados. No implica certificación de runtime, aprobación de producción, revisión independiente ni cierre de QA-23-005.
