# QA-23 — Admin/Owner: matriz de mutaciones privilegiadas

**Corte estático:** 2026-12-13  
**Rama:** `integration/whetzy-unified-2026-12-06`  
**HEAD inspeccionado:** `b27ab8b9749c2220e1096e0d4a2e856c84952229`  
**Modo:** construcción con validación diferida. Todos los casos siguen `NOT_RUN`.

## Alcance y clasificación

QA-23-003 ya cubre la familia `POST /admin/users/{user_id}/actions/{action}`: sesión Owner viva, 2FA, UUIDv4, fingerprint canónico, reserva de clave, replay de éxito, persistencia de fallos conocidos, conflicto de clave reutilizada y consulta de estado de solo lectura.

QA-23-005 cubre las nueve mutaciones privilegiadas restantes identificadas en el HEAD inspeccionado. Esta lista se obtuvo de los routers montados en `backend/app/api/v1/router.py` y de los handlers, no de la documentación por sí sola.

| Ruta real | Guardia actual | Efecto y frontera actual | Riesgo / contrato necesario |
|---|---|---|---|
| `POST /admin/gdpr/deletions/{user_id}/cancel` | `require_owner` | Bloquea primero usuario y después solicitudes GDPR pendientes; cancela todas las filas pendientes del usuario, ajusta el ciclo de vida, registra acción y confirma en una transacción. | El segundo intento termina en 404 y no reproduce la respuesta previa. Añadir replay ligado a clave y fingerprint; conservar el orden de locks. |
| `POST /admin/billing/provider-events/{provider_event_id}/review` | `require_owner` | Bloquea evento con `FOR UPDATE`; transición `manual_review` → `reviewed`; auditoría y commit juntos. No ejecuta refund/cancelación externa. | El intento posterior da 409. Añadir replay por clave; una clave nueva tras cerrar el evento debe dar conflicto sin duplicar auditoría. |
| `POST /admin/economy/referrals/{referral_id}/clawback` | `require_admin` | El servicio bloquea referral; para un referral abonado consulta recuento y saldo, ejecuta gasto FIFO y revoca hito. La ruta registra acción, commit y después evento de auditoría secundario. | La fila de usuario beneficiario se bloquea dentro de `spend_fifo`, después de consultar saldo e hitos. Serializar por usuario **antes** de esas lecturas; evitar clawback/ledger/hito duplicados y reconciliar la auditoría secundaria. |
| `POST /admin/email/test` | `require_owner` | Envía mediante `asyncio.to_thread(_send_now, ...)`; solo después escribe auditoría y confirma. La dirección se devuelve al cliente; se enmascara en el log de error. | Si el proveedor aceptó pero la respuesta o el commit se perdieron, un reintento puede enviar otro correo. Reservar y confirmar `pending` antes de llamar al proveedor; un resultado ambiguo no se reenvía automáticamente. No exponer el destino ni el detalle crudo del proveedor en logs/auditoría. |
| `POST /admin/promo/batch` | `require_owner_2fa` | Genera códigos aleatorios, registra metadatos (no los códigos), confirma y devuelve códigos + CSV. | Un retry genera otro lote. El replay debe recuperar exactamente el mismo lote; los códigos no deben guardarse en `AdminActionLog.data` ni quedar disponibles en la lista general de auditoría. Se necesita un vínculo durable de lote a clave y recuperación restringida al mismo actor/sesión/fingerprint. |
| `PATCH /admin/instructor/courses/{course_id}/status` | `require_admin` | Lee curso sin lock, asigna estado, registra auditoría y confirma. | Dos cambios concurrentes pueden sobrescribirse; repetir la misma asignación genera otra auditoría. Bloquear fila, comprobar transición esperada y devolver respuesta original con la misma clave. |
| `PATCH /admin/instructor/payouts/{payout_id}/status` | `require_admin` | Lee payout sin lock, asigna estado; al pasar a `completed` reescribe `payout_date`; registra auditoría y confirma. El handler no mueve dinero. | Bloquear fila y validar transición. Un replay no debe cambiar la fecha ni crear otra auditoría. No describir esta ruta como transferencia de dinero. |
| `POST /admin/moderation/reports/{report_id}/resolve` | `require_owner_2fa` | Lee reporte sin lock; comprueba `resolved_at`; actualiza fecha/actor, añade acción y confirma. | La comprobación y escritura no están serializadas; dos sesiones pueden aceptar simultáneamente. Bloquear reporte, registrar una sola resolución y diferenciar replay con misma clave de nueva clave posterior (409). |
| `POST /ml/rollback` | `require_admin` | Actualmente falla cerrado con HTTP 503 `durable_ml_rollback_unavailable`; no llama a `registry.rollback()` ni altera el modelo del worker. | La ruta se mantiene deshabilitada hasta que exista versión deseada durable, convergencia y reload verificable de todos los workers, más recuperación tras reinicio. Hay regresión de rechazo fail-closed en `backend/tests/integration/test_ml_rollback.py`; sigue `NOT_RUN`. |

Las guardias observadas exigen rol `owner` y 2FA (el nombre `require_admin` no concede acceso a un rol staff). Las ocho mutaciones activas (GDPR, billing, clawback, email, promo, curso, payout y moderación) usan `reserve_admin_action()` con `Idempotency-Key` UUIDv4, `sid` vivo y fingerprint canónico. `/ml/rollback` queda deliberadamente fuera del replay: es `503` fail-closed mientras no exista persistencia/convergencia multiworker. Las reglas de autorización siguen siendo las del backend; la interfaz no sustituye esa frontera.

## Rutas excluidas

`POST /admin/content/studio/validate` y `POST /admin/content/studio/diff` son operaciones de validación/diff sin mutación persistida; permanecen fuera de la matriz. También quedan fuera `GET /admin/action-log` y todos los GET de lectura.

## Contrato común implementado — revisión estática, `NOT_RUN`

1. Cada mutación incluye `Idempotency-Key` UUIDv4 y exige un `sid` vivo asociado al actor autenticado.
2. El fingerprint SHA-256 liga actor, sesión, método/ruta, recurso objetivo y parámetros/cuerpo canónicos (incluyendo la razón cuando forme parte del comando).
3. La unicidad de la clave se impone en PostgreSQL. Dos sesiones independientes con la misma clave no pueden ejecutar ambas la operación.
4. Misma clave + mismo fingerprint + misma sesión devuelve la respuesta original sin repetir transición, auditoría ni efecto externo.
5. Misma clave con otra sesión, operación, objetivo o payload devuelve 409 `idempotency_key_reused`; no se almacenan secretos ni payloads crudos en el registro.
6. Una operación terminal ya ejecutada con **otra** clave sigue la regla de dominio y devuelve conflicto explícito; no se convierte en un segundo efecto.
7. Resultado definitivamente fallido queda reservado como `failed`; outcome desconocido queda `pending` y nunca se reintenta automáticamente.
8. Para acciones PostgreSQL puras, reserva, transición y resultado se confirman atómicamente. Para efectos externos, la reserva `pending` debe confirmarse antes de invocar el proveedor.
9. Las pruebas de carreras usan PostgreSQL desechable y sesiones independientes. Dobles/fakes de proveedor cuentan llamadas y nunca hacen llamadas live.
10. `AdminActionLog.data` contiene solo metadatos mínimos y respuesta no sensible. Las respuestas recuperables que incluyan códigos promocionales deben vivir fuera del log general y tener autorización de lectura estrecha.

## Contratos de recuperación por tipo

- **GDPR, revisión de billing y resolución de moderación:** mismo key/fingerprint devuelve el resultado original; key nueva tras transición terminal devuelve conflicto y no registra una segunda transición.
- **Clawback:** bloqueo del referral y del usuario beneficiario antes de calcular saldo/escala; una única operación lógica de ledger y una sola revocación del hito. La prueba debe comprobar saldo y ledger, no solo el HTTP status.
- **Correo de prueba:** `pending` durable antes del envío. Una excepción de transporte no demuestra que el proveedor no aceptó el mensaje: queda outcome desconocido y el sistema no vuelve a llamar automáticamente. La conciliación es lectura de estado; un nuevo envío debe ser una operación explícita con clave nueva.
- **Lote promocional:** el identificador de lote debe persistirse en cada código o en un registro de lote; replay recupera exactamente los códigos originales y no crea nuevos. La recuperación de CSV/códigos no debe pasar por el endpoint general de action-log.
- **Curso y payout:** locks de fila + transición válida/esperada; preservar `payout_date` en replay. El payout es cambio administrativo de estado, no transferencia de fondos.
- **Rollback ML:** permanece como bloqueo de diseño hasta que la versión deseada sea durable y todos los workers puedan converger. Un estado en singleton por proceso no da una garantía global.

## Cobertura y límites pendientes

La implementación y los contratos de las ocho mutaciones activas están escritos; el rechazo seguro de ML también tiene test. QA-23-005 puede pasar a `EXISTING_NOT_RUN` cuando catálogo, fixture, aceptación y documentación queden reconciliados. No implica PASS: toda la ejecución permanece `NOT_RUN`. La matriz actual cubre:

- transición terminal con clave nueva (409) y no duplicación de auditoría;
- transición terminal con clave nueva (409) y no duplicación de auditoría;
- carreras PostgreSQL para GDPR, billing, clawback, curso, payout y moderación;
- correo: éxito, fallo definitivo, outcome ambiguo y exactamente una llamada por clave;
- promo: mismo conjunto exacto de códigos/CSV en replay, cero códigos duplicados y ausencia de códigos en action-log;
- ML: no declarar conformidad global mientras el estado siga siendo solo memoria por proceso;
- ausencia de secretos, direcciones de terceros, tokens y cuerpos de proveedor en logs/auditoría;
- ruta OpenAPI/documentación coherente y fixture sintética sin PII, secretos ni proveedores live.



## Estado de archivos QA-23-005 en el HEAD de PR #516

- Implementación compartida: `backend/app/services/admin_action_idempotency.py`.
- Mutaciones activas: `backend/app/api/v1/endpoints/admin.py` y `backend/app/api/v1/endpoints/admin_moderation.py`.
- Clawback serializado por la fila de beneficiario antes de consultar saldo/recuento: `backend/app/services/economy.py`.
- ML fail-closed + regresión: `backend/app/api/v1/endpoints/ml.py` y `backend/tests/integration/test_ml_rollback.py`.
- Matriz de replay: `backend/tests/integration/test_admin_mutation_replay_matrix.py`.
- Carrera PostgreSQL: `backend/tests/unit/test_admin_mutation_replay_pg.py`.
- Datos sintéticos: `backend/tests/fixtures/admin_mutation_replay.json`.
- Cliente web: `frontend/src/services/api.ts`, componentes Admin y `frontend/src/test/adminIdempotencyKey.test.ts`; la clave persiste en `sessionStorage` por acción/recurso y falla cerrado si el almacenamiento no está disponible.

**Limitación no ocultada:** las pruebas PostgreSQL actuales prueban la unicidad de reserva compartida y la serialización de clawbacks por beneficiario, pero aún no ejecutan carreras HTTP independientes para cada endpoint. Se debe ampliar esa matriz en la fase de construcción/QA antes de certificar concurrencia end-to-end.

## Evidencia y límites

Este corte es una inspección estática del HEAD señalado. No se ejecutó código, tests, builds, validadores, migraciones, auditorías, proveedores, scanners ni workflows. Los contratos anteriores son objetivos de construcción, no pruebas superadas, certificación de runtime, aprobación Owner ni revisión independiente.
