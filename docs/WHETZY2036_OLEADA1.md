# WHETZY 2036 — estado de la oleada 1 (Fase 0 + P0 + P1)

**Clase:** registro de estado de una tanda, no plan maestro. Recoge lo que la PR #366 hizo en la
oleada 1 del 2026-11-01, con su evidencia. El índice de la serie y su plan viven en
`IMPLEMENTATION_MASTER_PLAN.md` (PR #390); **las filas del ledger mandan** (ADR-48): este
documento no numera filas ni ADR, y lo que aquí figure como hecho cuenta solo cuando S5 lo pase
al ledger con su evidencia.

**Base:** `origin/master` fusionado (sin rebase) en `claude/funny-clarke-ffig3a` encima de la
PR #366. **Una sola migración** para toda la tanda: `20261101_whetzy2036_base`
(`down_revision = 20261028_response_selection`).

**Decisiones del dueño para esta tanda (2026-11-01):** alcance Fase 0 + P0 + P1; manda la
decisión RGPD del alumno (reactivar no cancela un borrado pedido; recuperar la cuenta en la
gracia cancela el borrado pero no una suspensión; cancelar desde el panel exige 2FA, motivo y
registro); todo en la rama asignada y en un solo PR; avisos en #89.

## 1. Estado por bloque

«Hecho» = código y test en la rama, con el test en rojo al deshacer el arreglo (mutación) y en
verde restaurado. Ningún punto está desplegado: `master` lo fusiona el dueño (ADR-45).

### P0-A — ciclo de vida de la cuenta (commit `36d3e834`)

| Punto | Estado | Evidencia |
|---|---|---|
| Estado explícito (activa, suspendida, borrado pendiente, suspendida con borrado, purgada); `is_active` es un resultado | hecho | `services/account_lifecycle.py`; `tests/integration/test_account_lifecycle.py::test_state_labels` |
| B1: recuperar la cuenta no levanta una suspensión | hecho | `test_b1_suspended_with_pending_deletion_cannot_log_in_or_cancel` |
| B2: la recuperación ocurre después del 2FA (contraseña y OAuth) | hecho | `test_b2_restore_waits_for_the_second_factor` |
| B3: cancelar una baja desde el panel exige 2FA, motivo y deja registro; el panel pide el motivo | hecho | `test_b3_*`; `frontend/src/test/adminScreen.paneles47.test.tsx` (RGPD) |
| B4: reactivar no cancela el borrado; la purga sigue | hecho | `test_b4_reactivate_lifts_suspension_but_not_the_deletion` |
| B5: una cuenta purgada no se suspende ni se reactiva | hecho | `test_b5_purged_account_cannot_change_state` |
| B6: el bucle de purga toma su bloqueo consultivo | hecho | `account_deletion.PURGE_LOCK_KEY` |
| B15: el panel muestra el estado del ciclo de vida | hecho | `test_b15_admin_shows_deletion_pending_not_suspended` |
| Migración con relleno (inactivas sin borrado ⇒ suspendidas) | hecho | subida, bajada y subida sobre Postgres 16 desechable con 4 cuentas de prueba |

### P0-B — autenticación y administración (commit `f7286586`)

| Punto | Estado | Evidencia |
|---|---|---|
| B8: revocar una sesión corta su access y su refresh (`sid` en el token) | hecho | `tests/integration/test_p0b_auth_hardening.py::test_b8_*` |
| B10: `/2fa/verify` y `/2fa/disable` cuentan los códigos erróneos para el bloqueo | hecho | `test_b10_wrong_codes_count_and_lock` |
| B11: el bloqueo usa la IP del cliente (`client_ip`), no la del proxy | hecho | `test_b11_lockout_uses_the_client_ip` |
| Escrituras sensibles (clawback, lote de códigos, estado de curso y de pago, correo de prueba) con 2FA y fila en `admin_action_log` | hecho | `test_promo_batch_is_logged_without_the_codes`, `test_email_test_logs_without_the_address` |
| Política `owner_2fa` en la matriz de autorización | hecho | `tests/test_authz_matrix.py::test_el_dueno_sin_2fa_no_pasa_una_ruta_owner_2fa` |
| `X-Admin-Key`: tiempo constante y un registro por uso, sin la clave | hecho | `test_admin_key_use_is_logged_without_the_key` |

### P0-C — RGPD (commit `cb56f575`)

| Punto | Estado | Evidencia |
|---|---|---|
| Exportación de toda tabla con clave a `users`, clasificada; test que obliga a clasificar cada tabla nueva | hecho | `tests/integration/test_export_complete.py` |
| Nunca salen secretos ni datos de terceros (quién reportó o bloqueó, id e IP del titular) | hecho | `test_no_secret_ever_leaves`, `test_other_peoples_data_stays_out` |
| Cada exportación queda registrada (`gdpr_requests` export/completed) | hecho | `test_each_export_is_recorded_and_keeps_the_account_active` |
| IP de `admin_action_log` a los 90 días (ADR-58) | hecho | `tests/unit/test_periodic_jobs.py::test_admin_log_keeps_the_row_but_not_the_ip_after_90_days` |
| Retención de `analytics_events` configurable (0 = sin plazo, como hasta ahora) | hecho, plazo sin fijar | ídem |

### P0-D — pagos y métricas (commit `392533a5`)

| Punto | Estado | Evidencia |
|---|---|---|
| Reembolso total de un cobro de suscripción: también cancela en Paddle | hecho (con Paddle simulado) | `tests/unit/test_paddle_billing.py::test_a_full_refund_also_cancels_the_subscription_in_paddle` |
| MRR, KPI, conversión y bajas: de pago = `active`; sin pruebas, dueño ni cuentas internas | hecho | `tests/integration/test_p0d_revenue_metrics.py` |
| `users.is_internal` y acciones `mark_internal` / `unmark_internal` | hecho | `test_owner_marks_an_account_internal_and_it_leaves_the_numbers` |
| Modo de cobro leído de Paddle (`billing_mode`) | hecho | `test_billing_status_follows_paddle` |
| Libro de transacciones de Paddle (bruto, impuestos, comisión, neto) | **pendiente** | — |
| `paddle_events` con estado y carga para reintentar eventos sin usuario | **pendiente** | — |
| Guarda contra una segunda suscripción; comprobación del proveedor en RevenueCat | **pendiente; sin reproducir** (lo dijo un agente) | — |

### P1 — control (commit `2aeb9cdb`, parcial)

| Punto | Estado | Evidencia |
|---|---|---|
| El cargador sube `content_version` cuando cambia lo preguntado | hecho | `tests/integration/test_content_loader.py::test_rerun_updates_question_in_place` y los dos de «keeps_the_version» |
| O1: el smoke post-deploy pedía `healthy` a `/health/ready` | hecho | contrastado con la respuesta real del endpoint (`200 {"status":"ready"}`) |
| P1-A tutor: tabla `tutor_calls`, tokens de entrada/salida, latencia, disyuntor anti-abuso de Pro Max sin cambiar la promesa | **pendiente** | — |
| P1-B resto: `question_revisions`, `content_hash`, guarda de `skill_id`, `Question.is_active`, `Response` RESTRICT, versiones del simulacro | **pendiente** | — |
| P1-C: registro de métricas, `/metrics` con token, `release` de Sentry, backend del Overview | **pendiente** | — |
| Command Center (pantalla) | **en espera** del reskin (53.12/53.19) | — |

### Revisión adversaria del diff (2026-11-01)

Un revisor independiente leyó el diff entero. Reproduje cada hallazgo en el código antes de
corregirlo, y cada arreglo tiene un test que se pone en rojo si se deshace:

| Hallazgo | Arreglo |
|---|---|
| Nadie movía `user_sessions.last_activity`: la purga de 90 días borraba la sesión de quien la usa a diario y cortaba su token; el tope de 5 sesiones cerraba la más usada | `/auth/refresh` la actualiza (`test_b8_refresh_keeps_a_used_session_out_of_the_90_day_purge`) |
| Las bajas contaban al dueño y a las internas en el numerador | `_real_users()` también ahí (`test_churn_numerator_skips_the_owner_and_internal_accounts`) |
| Paddle guardaba una prueba como `active` y las cifras la contaban como de pago | se guarda `trialing`; el acceso no cambia y el aviso de renovación la sigue cubriendo (`test_a_paddle_trial_keeps_access_but_is_stored_as_trialing`) |
| `mark_internal` no se podía usar desde el panel | botón en la ficha, con motivo (vitest «marcar la cuenta como interna») |
| La exportación daba las respuestas del rival en un duelo y no incluía el boletín | fuera las del rival; el boletín sale por el correo |
| Suspender no cerraba las sesiones de la lista | las revoca (`test_b8_suspending_closes_the_listed_sessions`) |

Límites que quedan escritos, sin arreglar:
- La exportación no tiene tope de tamaño: se arma entera en memoria.
- `GET /export/data` escribe la fila de registro.
- El relleno de la migración se comprobó a mano sobre Postgres 16 desechable, sin test automático.
- El bloqueo consultivo de la purga (B6) no se ha probado ni a mano ni con un test.

## 2. Lo que cambia al desplegar (riesgos)

1. **Migración aditiva** (tres columnas en `users`). El relleno marca suspendidas las cuentas
   ya inactivas sin solicitud de borrado; nada se borra. `downgrade` quita las columnas.
2. **Las escrituras sensibles del panel exigen la 2FA del dueño**: sin ella, 403
   `2fa_required` (ya pasaba en Usuarios, Reportes y Registro).
3. **Sesiones:** los tokens emitidos antes del despliegue no llevan `sid` y valen hasta caducar
   (30 min el access, 30 días el refresh). Cerrar sesión marca revocadas todas las sesiones de
   la lista, como ya cortaba todos los tokens.
4. **Exportación RGPD:** el JSON crece (todas las tablas) y conserva sus seis claves; deja una fila
   `gdpr_requests` de tipo `export` por cada descarga.
5. **Cifras del panel:** MRR y «de pago» bajan si había pruebas, la cuenta del dueño o cuentas
   internas contando. No es una caída: es la definición corregida.
6. **Reembolsos:** un reembolso total aprobado cancela la suscripción en Paddle al momento. Sin
   `PADDLE_API_KEY` no se cancela y queda un error en el log.

## 3. Decisiones que son del dueño

| Tema | Estado por defecto en la rama | Qué hace falta |
|---|---|---|
| Tablas antifraude (`device_fingerprints`, `fraud_review_queue`) en la exportación | fuera, con el motivo escrito en el JSON | decidir si se limitan por el art. 23 o se exportan |
| Plazo de `analytics_events` | sin plazo (`ANALYTICS_EVENTS_RETENTION_DAYS=0`) | fijar días y publicarlo en la política |
| `X-Admin-Key` (ADR-39) | se queda en ingesta, comparación constante y registro | DECIDIDO (ADR-100): HMAC en todos los entornos; la clave en claro ya no se acepta; decidir si producción exige HMAC (`core/admin_auth.require_admin` existe y no lo usa ninguna ruta) |
| Derechos RGPD de una cuenta suspendida (B16) | no puede entrar, así que ni exporta ni pide el borrado desde la app | canal por correo y su plazo |
| Cuentas internas existentes | ninguna marcada | marcarlas desde la ficha (`mark_internal`) |
| Plan anual en el MRR | se valora como mensual (no se guarda el intervalo) | antes de encender `ANNUAL_PLAN_ENABLED` |
| H.12: clave de Groq que estuvo en el repo | sin rotar | rotarla en Groq y en Railway |

## 4. Fuera de la autonomía de las sesiones

Producción, variables de Railway, Paddle en vivo, rotar claves y fusionar en `master`
(ADR-45). Todo lo anterior queda preparado en la rama para que el dueño lo revise y lo fusione.
