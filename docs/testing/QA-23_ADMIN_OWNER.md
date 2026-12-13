# QA-23 — Admin/Owner: matriz de mutaciones privilegiadas

**Corte estático:** 2026-12-13  
**Rama:** `integration/whetzy-unified-2026-12-06`  
**HEAD inspeccionado:** `87bf870f7467037a97b26cdaa093c656107c5cc3`  
**Ejecución:** diferida. Todo contrato y test de esta familia permanece `NOT_RUN`.

## Alcance

QA-23-003 ya cubre la familia de acciones de cuenta en `/admin/users/{user_id}/actions/{action}`: sesión Owner viva, 2FA, clave UUIDv4, fingerprint canónico, reserva de resultados fallidos, replay del resultado exitoso y consulta de estado de solo lectura. La migración `20261213_admin_action_idem` protege la evidencia persistida frente a downgrade.

QA-23-005 cubre las demás mutaciones privilegiadas. La inspección estática de los handlers identificó estas rutas:

| Ruta | Dependencia de autorización observada | Efecto actual observado | Riesgo de repetición |
|---|---|---|---|
| `POST /admin/gdpr/deletions/{user_id}/cancel` | `require_owner` | Bloquea usuario/solicitudes pendientes, cancela las filas pendientes y actualiza el ciclo de vida | Una segunda llamada ya no encuentra solicitudes pendientes; no reproduce la respuesta original |
| `POST /admin/billing/provider-events/{provider_event_id}/review` | `require_owner` | Bloquea el evento y cambia `manual_review` a `reviewed` | La repetición recibe 409; no hay replay por clave |
| `POST /admin/economy/referrals/{referral_id}/clawback` | `require_admin` | Ejecuta `ReferralService.clawback`, registra auditoría y confirma | El servicio rechaza estados cerrados, pero la ruta no conserva una respuesta idempotente |
| `POST /admin/email/test` | `require_owner` | Envía correo mediante proveedor y registra auditoría después del envío | Una repetición puede enviar otro correo; un resultado de entrega incierto no tiene reserva durable previa |
| `POST /admin/promo/batch` | `require_owner_2fa` | Genera códigos promocionales y registra el lote | Una repetición puede crear un segundo lote; el resultado incluye códigos |
| `PATCH /admin/instructor/courses/{course_id}/status` | `require_admin` | Asigna estado y registra auditoría | La misma asignación puede generar otra fila de auditoría |
| `PATCH /admin/instructor/payouts/{payout_id}/status` | `require_admin` | Asigna estado; al marcar `completed`, actualiza `payout_date`; registra auditoría | La repetición puede volver a escribir fecha y auditoría |
| `POST /admin/reports/{report_id}/resolve` | `require_owner_2fa` | Marca el reporte resuelto y registra auditoría | La repetición recibe 409 `already_resolved`; no reproduce la respuesta original |
| `POST /ml/rollback` | `require_admin` | Cambia el checkpoint activo mediante `registry.rollback` y registra auditoría | La repetición puede volver a cargar el modelo; la auditoría se confirma después |

Las dependencias anteriores son las observadas en los handlers, no una aprobación de que el nivel de autorización sea suficiente. QA-23-001 conserva la comprobación independiente de least privilege y 2FA. No se debe cambiar una política de roles por inferencia durante esta tarea.

## Rutas excluidas

`POST /admin/studio/validate` y `POST /admin/studio/diff` son explícitamente de solo lectura: validan o calculan un diff y no persisten cambios. No deben recibir una clave de mutación ni crear registros de acción.

Las rutas de usuario/instructor (`/billing/*`, `/instructor/courses`, `/moderation/report`, `/moderation/block`) no se clasifican aquí como acciones administrativas del Owner. Sus contratos pertenecen a sus familias funcionales.

## Contrato común propuesto para QA-23-005

1. Toda mutación incluida recibe una clave UUIDv4 explícita; la huella canónica incluye actor, sesión autenticada, método/ruta, recurso objetivo y parámetros/cuerpo normalizados.
2. La reserva de clave se hace durable antes de cualquier efecto externo o no reversible. La unicidad se impone en base de datos para serializar peticiones concurrentes.
3. Misma clave + mismo actor/sesión + misma operación/objetivo/solicitud devuelve el resultado original y no repite la transición ni el efecto externo.
4. Misma clave con cuerpo, acción, objetivo o sesión distintos devuelve 409 y deja una auditoría mínima sin secretos ni payloads sensibles.
5. Un rechazo de negocio definitivo conserva el resultado fallido; el mismo intento devuelve `action_previously_failed`. Un estado pendiente/ambiguo nunca se reintenta automáticamente.
6. La comprobación CSRF de solicitudes autenticadas por cookie ocurre antes de cualquier escritura de negocio o auditoría.
7. La auditoría no almacena claves promocionales, tokens, contraseñas, destinatarios de terceros, payloads crudos del proveedor ni secretos de configuración.
8. La repetición con una clave nueva se decide por transición: las operaciones terminales (cancelación, revisión, clawback, resolución) deben responder conflicto sin duplicar efectos; operaciones deliberadamente repetibles (por ejemplo, un nuevo correo de prueba) requieren una nueva clave y una acción explícita.
9. Las pruebas de concurrencia usan sesiones independientes y PostgreSQL desechable. Los dobles de proveedor cuentan llamadas y nunca acceden a servicios live.

## Decisiones de diseño por efecto

- **Correo de prueba:** persistir primero el intento y su fingerprint. Si el proveedor devuelve un resultado inequívoco, guardar el resultado; si la entrega queda incierta, conservar `pending` y prohibir el reenvío automático. El destino no se copia al log.
- **Lote promocional:** el replay debe recuperar el mismo lote sin crear códigos adicionales. La respuesta con códigos requiere un mecanismo de recuperación restringido; no se deben copiar códigos en el log de auditoría. El diseño debe decidir cómo recuperar el CSV sin ampliar la exposición de códigos.
- **Clawback:** demostrar que un replay no vuelve a recuperar créditos ni revoca hitos dos veces y que el ledger conserva una sola operación lógica.
- **Payout:** no volver a cambiar `payout_date` en un replay; no asumir que cambiar a `completed` mueve dinero (el handler observado solo cambia estado).
- **Rollback ML:** la evidencia debe distinguir la reserva durable, el resultado del cambio en memoria y el estado después de reiniciar el proceso. No afirmar persistencia del modelo cargado si el registry no la ofrece.

## Cobertura que falta autorizar/autorizar en código

El caso existente `QA-23-005` permanece `TO_AUTHOR`. Antes de moverlo a `EXISTING_NOT_RUN` deben existir:

- pruebas de éxito/replay/conflicto/fallo para cada ruta incluida;
- pruebas concurrentes con dos sesiones independientes para transiciones de estado y generación de lotes;
- un fake de correo que demuestre una sola llamada para una misma clave, incluida la respuesta incierta;
- una fixture sintética de reportes, solicitudes GDPR, eventos de billing, referrals, códigos promocionales, cursos, payouts y checkpoints;
- pruebas de no filtración de claves, destinatarios, datos de proveedor y códigos promocionales en auditoría;
- contratos de rollback de migración que se nieguen a borrar evidencia idempotente;
- documentación API, catálogo QA, fixture catalog y checkpoint reconciliados.

## Límites de evidencia

Este documento deriva de lectura estática de los handlers y contratos existentes en el HEAD indicado. No se ejecutó código, prueba, shell harness, build, validador, auditoría, migración, proveedor, escáner ni workflow. No constituye una verificación de runtime, aprobación Owner ni revisión independiente.
