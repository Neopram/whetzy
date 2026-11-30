# Whetzy — ADR y riesgos: auditoría de trazabilidad por tranche

**Corte remoto:** 2026-11-30  
**Rama:** `feat/whetzy-clean-transform-2026-11-28`  
**HEAD inspeccionado:** `5390de253e82e916c4181e8d9a17670954930969`  
**Base:** `master` = `ea3e11b59f472bb0e8842dd56ab1f740af5a4855`  
**PR:** [#489](https://github.com/Neopram/whetzy/pull/489), OPEN / DRAFT / unmerged.

> Alcance deliberado: esta entrega traza una tranche de decisiones y riesgos de mayor impacto; **no** declara cerrada la auditoría de los 96 encabezados ADR. Las referencias a blobs identifican el material remoto leído, no constituyen una prueba de ejecución.

## 1. Resultado ejecutivo

El código de esta rama contiene trabajo real en controles administrativos, pagos, créditos, motor académico, privacidad, catálogos y pruebas. También quedan defectos de implementación corregidos en esta tranche y bloqueos sin verificación runtime.

**No está listo para release.** El último run asociado al HEAD inspeccionado, [46408255713](https://github.com/Neopram/whetzy/actions/runs/46408255713), terminó con los jobs backend, frontend, E2E y Android en `failure`; cada respuesta de job tiene `steps=null` y `logs_url=null`. No hay evidencia de checkout, ejecución de comandos o pruebas. Esto es bloqueo previo a la ejecución, no resultado funcional PASS/FAIL.

## 2. ADR: trazabilidad de decisiones prioritarias

| Decisión | Código/artefactos inspeccionados | Estado de implementación | Verificación / operación |
|---|---|---|---|
| ADR-10 — aislamiento de código JS | `frontend/public/js-worker.js`; `frontend/e2e/sandbox.spec.ts` | PARCIAL. Worker dedicado y CSP bloquean fetch, importScripts y workers anidados; el canal de resultado usa MessagePort. No hay frontera de origen opaco ni prueba de IndexedDB/CacheStorage. | P0 BLOCKED; issue [#492](https://github.com/Neopram/whetzy/issues/492). Requiere adversarial E2E real. |
| ADR-11 — fuentes y licencias permisivas | `scripts/check_source_licenses.py`; `content/release_gates.json` | Gate en modo cerrado. Track30 tiene 32 lecciones/420 preguntas; su revisión independiente sigue pendiente. | NO-GO explícito en `content/release_gates.json`. Sin sign-off ni ejecución real del gate. |
| ADR-39 / ADR-100 — rutas administrativas firmadas | `backend/app/core/admin_auth.py`; `backend/app/core/admin_signing.py`; `backend/app/services/shared_controls.py` | IMPLEMENTACIÓN PRESENTE: HMAC cubre método, ruta, query y cuerpo; timestamp ±5 min; nonce de un solo uso; PostgreSQL compartido en staging/production y fallo cerrado si el almacén no está disponible. | Tests existentes, pero sin ejecución exacta-SHA. No se afirma verificación de producción. |
| ADR-45 — solo el Owner integra en master | Proceso de PR y estado de #489 | RESPETADO en esta intervención: cambios limitados a la rama; master no tocado. | PR sigue OPEN/DRAFT, sin merge ni deploy. |
| ADR-61 D1 — sin Redis obligatorio | `REDIS_URL=""` por defecto; `shared_controls.py`; migración compartida | CONTENIDO DE CÓDIGO: nonce, cuota LLM diaria y buckets compartidos sobre SQL existente; no se añade Redis. | PostgreSQL multiworker y lifecycle de migración todavía sin ejecución. |
| ADR-74 / ADR-77 — pago web vs tienda nativa | `frontend/src/lib/billing/index.ts`; `frontend/package.json`; `backend/app/api/v1/endpoints/billing.py` | PARCIAL: web usa Paddle; native identifica el rail `store` pero `canSell()` sigue false. No aparece el SDK Capacitor de RevenueCat en dependencias. | Compras nativas permanecen bloqueadas por H.2/H.3 y configuración de tienda. No activar. |
| ADR-83 — desbloqueo de certificación con créditos | `backend/app/services/certification.py`; endpoints de exámenes; `MockExamScreen.tsx` | Código de compra con créditos y clave de idempotencia presente. | Paywall de certificación está apagado por defecto (`CERTIFICATION_PAYWALL=False`); no hay sandbox de pago aprobado ni ejecución exacta-SHA en esta revisión. |
| ADR-98 #1 — Pro Max incluye certificaciones | `certification.access()`; `MockExamScreen.tsx`; nuevas regresiones | IMPLEMENTACIÓN EN #489: servidor usa `user_meets_tier(user, "pro")`; Pro Max vigente pasa sin compra singular; Pro y plan vencido no; el cliente oculta precio y CTA cuando `can_start` ya es true. No se crea una compra ficticia. | Regresiones backend y frontend añadidas; NO EJECUTADAS. |
| ADR-98 #2 — regalos masivos | `POST /admin/promo/batch` y auditoría `promo_batch` | PARCIAL: genera campañas de códigos promocionales (límite actual 1.000), no equivale por sí mismo a entrega directa de regalos a usuarios ni define tipos/topes de regalo. | Pendiente definir objeto, audiencia, límites, idempotencia, revisión y reversión. [#493](https://github.com/Neopram/whetzy/issues/493). |
| ADR-98 #3 — sesión de estudio 40 min | `StudySession`, `quiz.py`, UI de práctica | NO IMPLEMENTADO como contrato de duración. El tiempo observado de sesión y los límites de exámenes son conceptos diferentes. | Pendiente aclarar si es objetivo, temporizador blando o límite duro. No cerrar sesiones arbitrariamente. [#494](https://github.com/Neopram/whetzy/issues/494). |
| ADR-98 #4 — no difundir tamaño del banco a Free | `content.py:list_tracks`; `TracksScreen.tsx`; `MarketplaceScreen.tsx`; `EvidenceScreen.tsx`; tests frontend | IMPLEMENTADO EN CÓDIGO: API devuelve `total_questions=null` a Free; summary queda oculto sin cifras; formato del examen certificador permanece visible; Evidence no muestra contadores. | Tests de contrato presentes, no ejecutados ni comprobados visualmente en navegador sobre este SHA. |

## 3. Hallazgos financieros: expediente anterior contra el código actual

El expediente `WHETZY_MASTER_AUDIT_REPORT.md` del 6 de noviembre es histórico. Los defectos Pg-1…Pg-12 no se pueden copiar al estado actual sin volver a comprobar el código.

| ID | Hallazgo revalidado | Estado actual |
|---|---|---|
| Pg-1 | Reembolso Paddle de certificación y suscripción en una transacción; retención de `CertificationPurchase.revoked_at`. | SOURCE FIX PRESENTE. Se alineó `test_paddle_refund_atomico.py`, que ahora espera evidencia financiera conservada y acceso revocado. Test no ejecutado. |
| Pg-2 | Orden de webhooks Paddle con lock de usuario y timestamps por suscripción. | Guardas fuente presentes; no hay prueba de carrera multiworker PostgreSQL ejecutada. |
| Pg-3 | Extender caducidad de bienvenida debe extender también los asientos de gasto del lote. | SOURCE FIX PRESENTE. Se añadió test que verifica la misma caducidad en lote y débito. No ejecutado. |
| Pg-4 | Límite de usos de promo codes concurrente. | UPDATE condicional y savepoint presentes; se añadió regresión PostgreSQL de dos sesiones, no ejecutada. |
| Pg-5 | Concesiones idempotentes / referrals únicos. | Savepoints y restricciones únicas presentes; tests secuenciales existentes. Carrera PostgreSQL de referral sigue sin reproducirse. |
| Pg-6 | Primera inserción/acumulación mensual de payout por instructor. | SOURCE SERIALIZATION PRESENT: `InstructorService.enroll_student_in_course()` bloquea la fila `Instructor` con `FOR UPDATE` antes de buscar/crear el payout y mantiene el lock hasta commit; protege también `enrolled_count`. No se justifica añadir unique constraint o migración solo por la carrera ya corregida. | Prueba independiente PostgreSQL añadida en `backend/tests/integration/test_instructor_payout_concurrency_pg.py`; no ejecutada. Issue [#495](https://github.com/Neopram/whetzy/issues/495) permanece abierto solo para validación. Marketplace/payouts siguen gated. |
| Pg-7 | Dos gastos de créditos simultáneos no deben sobrepasar saldo. | Bloqueo de fila de User en fuente; se añadieron tests multi-pool PostgreSQL, no ejecutados. |
| Pg-8 | Webhooks de proveedores: deduplicación, orden y eventos desconocidos. | Paddle/Stripe/RevenueCat tienen ledger para eventos gestionados. RevenueCat ahora persiste tipos no soportados resolubles como `ignored_unsupported`, sin payload bruto; la marca temporal de orden filtra a eventos de lifecycle soportados. | Refund taxonomy y eventos sin usuario correlacionable siguen en [#496](https://github.com/Neopram/whetzy/issues/496); tests escritos, no ejecutados. |
| Pg-9 | Expiración de suscripción nula puede convertirse en acceso sin fin. | FIX DE FUENTE ADICIONADO EN ESTA TRANCHE: Paddle requiere `current_billing_period.ends_at` futuro; RevenueCat requiere `expiration_at_ms` entero y futuro; payload inválido en RevenueCat queda `manual_review`. Tests añadidos, aún no ejecutados. Issue de seguimiento [#497](https://github.com/Neopram/whetzy/issues/497) sigue abierta hasta validar contrato y runtime. |
| Pg-10 | Marketplace instructor / economía creator. | GATED; el contrato de payouts no se activa con esta auditoría. |
| Pg-11 | Compra/reembolso de certificación. | Numeric price y fila revocable presentes. Test de rollback/retry actualizado a la semántica de conservación de evidencia. Runtime pendiente. |
| Pg-12 | Tipos monetarios y restricciones. | Código/migración revisados estáticamente; lifecycle PostgreSQL de migración sigue BLOCKED. |

## 4. Cambios realizados en esta tranche

Cambios de producto/código en la rama:
- Pro Max obtiene el derecho certificador mediante el resolver de entitlements del servidor.
- La vista de certificación deja de mostrar precio y CTA de compra a quienes ya pueden iniciar.
- El reembolso conserva la fila histórica revocada, en lugar de exigir su borrado.
- Paddle rechaza suscripción recurrente sin fecha final válida/futura.
- RevenueCat rechaza concesión recurrente sin expiración futura válida; la ruta registra `manual_review`.
- RevenueCat registra eventos autenticados no soportados como `ignored_unsupported` cuando su identidad se resuelve a un único usuario; no altera derechos y los excluye del watermark de lifecycle.

Regresiones añadidas o alineadas:
- Pro Max activo / Pro / Pro Max expirado en certificación.
- Presentación frontend del precio/CTA de certificación Pro Max.
- Reembolso atómico con `revoked_at`.
- Extensión de caducidad de lote y gasto derivado.
- Gastos de crédito, usos de promo code y acumulación de payout con sesiones PostgreSQL independientes (requieren `WHETZY_PG_TEST_URL`).
- Caducidad ausente/pasada de Paddle y RevenueCat con expiración ausente, nula, malformada, booleana o pasada.
- Evento RevenueCat desconocido persistido sin cambio de entitlement; evento desconocido posterior no bloquea una compra válida anterior.

**Estado de todas las pruebas anteriores: escritas, no ejecutadas en esta misión.** Las pruebas PostgreSQL se omiten cuando `WHETZY_PG_TEST_URL` no está definido.

## 5. Bloqueos externos / de release

- [#491](https://github.com/Neopram/whetzy/issues/491): restaurar runner de GitHub Actions o autorizar entorno aislado reproducible.
- [#492](https://github.com/Neopram/whetzy/issues/492): frontera aislada del Worker con IndexedDB/CacheStorage bloqueados.
- [#493](https://github.com/Neopram/whetzy/issues/493): contrato de regalos masivos.
- [#494](https://github.com/Neopram/whetzy/issues/494): semántica del objetivo de estudio de 40 minutos.
- [#495](https://github.com/Neopram/whetzy/issues/495): serialización del primer payout mensual por instructor.
- [#496](https://github.com/Neopram/whetzy/issues/496): revisión de taxonomía/reembolsos RevenueCat y observabilidad de eventos no correlacionables (registro para usuario único ya implementado en la rama).
- [#497](https://github.com/Neopram/whetzy/issues/497): contrato/validación de caducidad de suscripciones.

Además:
- 15 revisiones Alembic modificadas en el PR forman una cadena estática hasta `20261130_admin_failure_audit`; no es prueba de único head ni de migración ejecutable.
- Track30 permanece NO-GO.
- iOS, Android signing/store, backup/restore, rollback, staging y Owner acceptance permanecen gates separados.

## 6. Reglas de cierre

No marcar una ADR como verificada porque exista un fichero de test. Para cerrar cada decisión se necesita: decisión efectiva (incluyendo enmiendas/retiradas), referencias de código/API/schema/migración/consumidores, test enlazado, ejecución sobre SHA exacto y entorno registrado; los gates externos deben seguir BLOCKED hasta obtener la acción/credencial/aprobación correspondiente.

**Conclusión del corte: NOT RELEASE-READY.** Esta tranche reduce contradicciones de código/documentación y añade controles; no demuestra CI, PostgreSQL, E2E, producción ni release.


## 7. RevenueCat unsupported-event hardening — 2026-11-30

A source defect from issue #496 was corrected without a migration:

- A signed event type outside the handler allowlist no longer returns before deduplication/provider ledger when its identity resolves to exactly one Whetzy user.
- The endpoint writes `BillingProviderEvent(status="ignored_unsupported")` with event id, type, user id, entity id and event timestamp. Raw payload is not retained.
- The lifecycle ordering query only uses supported lifecycle event types, so an ignored type cannot become a false timestamp watermark and suppress a valid purchase.
- Events with no resolvable Whetzy user are still only structured-warning cases because `BillingProviderEvent.user_id` is non-null and must not be fabricated. Privacy-safe global orphan-event telemetry remains open.

Added integration regressions:
- unknown `TRANSFER` event creates a durable ignored record and leaves the entitlement unchanged;
- the unsupported event does not poison ordering for a supported purchase that has an earlier timestamp;
- malformed/null/boolean/past RevenueCat expiry values are marked manual review and do not grant the plan.

Current candidate at this addendum: `2109ea801a65d4d538850c2c4ddf6c471b8b985d`. Workflow run `46409094689` again has backend/frontend/E2E/Android all `failure` with `steps=null` and no job logs URL. No tests are evidenced as executed.

## 8. Background job execution — lease and ownership controls

Current source inspected:
- `backend/app/services/job_worker.py`: single-job claim with `FOR UPDATE SKIP LOCKED`; per-claim UUID; 120-second lease; 30-second heartbeat on an independent DB session; 15-second heartbeat timeout; handler deadlines; conditional terminal transition; failure as `outcome_unknown` rather than automatic retry after uncertain external side effects.
- `backend/app/models/job.py`: claim token, heartbeat, lease expiry and completion timestamp.
- `backend/alembic/versions/20261130_job_claim_token.py`: nullable columns and lease/queue indexes; downgrade refuses to discard existing claim evidence.
- `backend/app/main.py`: worker loop registered through tracked background task and canceled before DB pool close.

Unit-level tests already added in `backend/tests/test_job_leases.py` cover UUID fencing, lost claims, expired lease reaping, heartbeat, timeout/cancellation, unknown outcomes and payout scheduling. Migration downgrade tests exist in `backend/tests/test_job_claim_token_migration.py`.

This tranche added `backend/tests/unit/test_job_leases_pg.py` (gated by `WHETZY_PG_TEST_URL`) for:
- two independent PostgreSQL workers claiming distinct jobs with no double ownership;
- expired leases becoming failed/unknown, never queued;
- an expired owner being unable to renew or commit success after its lease deadline.

These are PostgreSQL integration specifications, not executed results. `WHETZY_PG_TEST_URL` must point to a disposable, fully migrated PostgreSQL database. The CI runner still prevents execution.

No job handler or production queue was run during this audit.

## 9. Admin failure audit and privacy minimization

Source reviewed:
- `backend/app/core/admin_failure_audit.py` writes through an independent `AsyncSessionLocal` after a failed admin request.
- The durable row contains only request ID, HTTP method, route template, status code, exception class and timestamp. It intentionally excludes raw path values, query string, body, headers, IP and exception message.
- `backend/alembic/versions/20261130_admin_failure_audit.py` creates the table and indexes; downgrade refuses to drop non-empty evidence.
- `backend/services/periodic.py:purge_security_logs` applies the 90-day retention window; `backend/tests/integration/test_admin_failure_audit_retention.py` covers the cutoff.
- `backend/tests/integration/test_admin_failure_audit.py` already covered the owner+2FA read contract; this tranche added a write-path regression proving that the independent middleware recorder stores the route template, not the concrete user ID or request body/header/query/IP.

Static review suggests the database audit record is appropriately minimized. This is not a legal retention approval or proof of production log retention. The failure recorder's own persistence errors still emit a logger exception; operational log redaction and provider retention must be assessed separately.

Candidate at the time of this addition: `19d32fc37f6831900ce4f6ec9d755d74983208e3`. CI associated with that HEAD is tracked in the release readiness checkpoint; tests still have no executed result.

## 10. Client IP trust and per-IP rate-limit telemetry

### Client identity source (code changed in this tranche)

The current deployment notes in `docs/RUNBOOK.md` say `api.whetzy.com` is a Railway CNAME with Cloudflare DNS-only. Railway states that its public HTTP edge overwrites caller-supplied `X-Real-IP` and `X-Forwarded-For`, and recommends `X-Real-IP` for rate limiting; Cloudflare-to-Railway traffic is handled through the edge's recognized `CF-Connecting-IP` integration. See the [Railway ingress guidance](https://station.railway.com/questions/express-trust-proxy-1-can-railway-ingress-prevent-x-forwarded-for-spoofing), [Railway edge docs](https://docs.railway.com/networking/edge-networking) and [Cloudflare header docs](https://developers.cloudflare.com/fundamentals/reference/http-headers/).

`backend/app/core/security_middleware.py:client_ip()` now:
- reads only `X-Real-IP` when proxy headers are trusted;
- validates and normalizes it with Python `ipaddress.ip_address()` (IPv4/IPv6);
- ignores `X-Forwarded-For` completely;
- falls back to the immediate socket peer if `X-Real-IP` is absent or malformed.

`TRUSTED_PROXY_HOPS` is retained only for environment compatibility and is no longer interpreted. `docs/RUNBOOK.md` and the rate-limit test helper now use `X-Real-IP`.

Regression tests added/updated in `backend/tests/test_rate_limit_buckets.py` cover different client buckets, spoofed XFF not overriding the authoritative X-Real-IP, malformed X-Real-IP falling back to the socket peer, and proxy-trust disabled mode. `backend/tests/integration/test_p0b_auth_hardening.py` now supplies `X-Real-IP` for client lockout cases.

### Remaining trust boundary

Railway also documents that private-network (`*.railway.internal`) requests bypass the public edge; another service in the same project can send arbitrary headers, and Railway does not expose a signed edge identity or stable source CIDR. Therefore `X-Real-IP` is authoritative only for traffic entering through the public HTTP edge, not a proof of caller identity. Tracked as [#498](https://github.com/Neopram/whetzy/issues/498). Confirm private callers and maintain endpoint-level authentication; do not treat IP as a user identity.

### Rate-limit telemetry privacy

`RateLimitStats.record_hit()` holds raw IPs in an in-process dictionary with no TTL/cardinality cap; `/api/v1/admin/security/rate-limit-hits` returns up to 20 top IPs to admins. It is not durable DB/log storage, but there is no explicit retention/eviction policy. Tracked as [#499](https://github.com/Neopram/whetzy/issues/499) for bounded retention, pseudonymization and access review.

### Exact-head execution status

Candidate `27dff5d685fd499d9cdd4328e5a8b00feee74abc` is the code head for this tranche. CI run [46411735857](https://github.com/Neopram/whetzy/actions/runs/46411735857) reports backend, frontend, E2E and Android all `failure` with `steps=null` and `logs_url=null`; no tests were executed. The X-Real-IP changes and regression tests remain WRITTEN / NOT EXECUTED.

## 11. JavaScript sandbox — architecture decision gate

ADR-10 (2026-09-18, amended 2026-11-30) explicitly chose a dedicated same-origin Worker and rejected `<iframe sandbox>` because it adds a second document lifecycle and makes DOM APIs available. The November 30 amendment tightened the Worker CSP and MessagePort design but did not change its same-origin storage boundary.

The P0 issue #492 therefore cannot be remediated by silently swapping to an iframe under the old decision. The code review established two viable architectures for Owner review:
- **Opaque-origin sandbox iframe:** `sandbox="allow-scripts"` without `allow-same-origin`; run code in the ephemeral frame or create its worker inside it. Frame-specific restrictive CSP must deny network/imports/child workers/forms/popups/navigation; the host trusts only a transferred MessagePort and does not accept `window.postMessage` results. A superseding ADR must explicitly accept the confined DOM surface and lifecycle cost.
- **Dedicated isolated origin:** serve the runtime from a separate origin with no shared cookies/secrets and create the Worker from inside that origin. Requires deployment/DNS, CORS, COOP/COEP/CSP and cookie review; no shared origin storage.

Required browser adversarial matrix: app IndexedDB and CacheStorage secrets are inaccessible; local/session storage and cookies are inaccessible; no API/network, script imports, nested workers, parent/top navigation or host DOM; forged `postMessage` cannot produce a result; timeouts terminate execution; no resource leak across repeated runs. Test Chromium, WebKit and Firefox against the exact release SHA.

**No Worker code change was made in this tranche.** The current same-origin implementation remains P0 BLOCKED; issue [#492](https://github.com/Neopram/whetzy/issues/492) now records the ADR constraint and the two architecture paths. The Owner decision and real-browser evidence are mandatory before closing.

## 12. Instructor payouts — stale Pg-6 finding corrected

A deeper re-read of `backend/app/services/instructor_service.py` invalidated the historical Pg-6 source claim. `enroll_student_in_course()` now executes `SELECT Instructor.user_id ... FOR UPDATE` before reading or creating the monthly payout. Because every enrollment for the same instructor locks the same profile row and the lock is held through commit, the second transaction cannot perform its payout lookup until the first has inserted/updated and committed. The SQL-expression updates to course counters then apply after the same serialization point.

No payout uniqueness migration was added: the current lock is a stable per-instructor mutex and avoids imposing a uniqueness rule over completed/failed payout history.

Added `backend/tests/integration/test_instructor_payout_concurrency_pg.py` (gated by `WHETZY_PG_TEST_URL`). Two independent student sessions race to enroll in the same instructor's published free course; the assertions require both enrollments, one shared monthly payout ID/row, both earnings contributions and `enrolled_count == 2`. The payment calculation is deterministic test-only monkeypatching; no real rail is invoked.

`backend/tests/integration/test_instructor_payout_concurrency_pg.py`, `backend/tests/unit/test_financial_concurrency_pg.py` and `backend/tests/unit/test_job_leases_pg.py` are all collected by the backend pytest suite and now share the disposable PostgreSQL service through `WHETZY_PG_TEST_URL` in `.github/workflows/ci.yml`. They will no longer silently skip when the runner is available.

Current candidate at this addition: `1a1ce7a56647bca870b45ea7f6ca2dccf79a1cf9`. Exact-HEAD CI run [46414030137](https://github.com/Neopram/whetzy/actions/runs/46414030137) has backend/frontend/E2E/Android all `failure`, with `steps=null` and `logs_url=null`. Therefore none of these PostgreSQL tests has executed. Issue #495 remains OPEN for validation, not because the old missing-lock defect is still present.

## 13. Exact-head continuation — financial concurrency and RevenueCat taxonomy

**Candidate inspected:** `a35defb7e2a43a5b139521c184150569a0689f6c` (PR #489, 2026-11-30 12:05 UTC). The earlier candidate SHAs in this report are historical snapshots.

### CI evidence

Run [46415226347](https://github.com/Neopram/whetzy/actions/runs/46415226347) is attached to this exact SHA. Raw job records show backend, frontend, E2E and Android all failed with `runner_id=0`, no runner name and `steps=[]`; each finished within about two seconds. No test or build command executed.

### Instructor payout race — source finding corrected

The current `InstructorService.enroll_student_in_course()` obtains a row lock on the instructor profile before checking/creating the pending monthly payout. This is a valid serialization point for all enrollments under that instructor, held until transaction commit. The SQL-expression updates to earnings and course counters occur after the same lock. The old claim that the source had no `FOR UPDATE` is obsolete. A two-session PostgreSQL regression exists and is wired to the disposable CI PostgreSQL service, but remains WRITTEN / NOT EXECUTED. Issue #495 is a validation gate only; do not activate marketplace payouts.

### RevenueCat event semantics — checked against provider documentation

Current official documentation confirms:
- Refunds of the latest subscription period are represented as `CANCELLATION` with `cancel_reason=CUSTOMER_SUPPORT`; auto-renew may remain active.
- `CANCELLATION/UNSUBSCRIBE` does not itself revoke paid access; `EXPIRATION` is the access cutoff.
- `CANCELLATION/BILLING_ERROR` is the lifecycle signal that can be handled instead of separate `BILLING_ISSUE`.
- `REFUND_REVERSED` is App Store-only.
- `TRANSFER` carries `transferred_from` and `transferred_to`; it does not use the normal subscriber-identity field group.

References: [RevenueCat Event Types and Fields](https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields), [RevenueCat Sample Events](https://www.revenuecat.com/docs/integrations/webhooks/sample-events).

The branch now distinguishes voluntary cancellation, customer-support refund, billing-error cancellation and refund reversal, and has integration regressions for these states. The code review confirms that `resolve_user_ids()` still considers only `app_user_id`, `original_app_user_id` and `aliases`. Therefore a standard `TRANSFER` payload whose identity is supplied through `transferred_to` is currently uncorrelatable by this resolver; the endpoint warns and acknowledges without durable event evidence. This is not permission to infer or mutate a user's entitlement. The transfer reconciliation contract and privacy-safe handling of events with no unique local user remain open under #496.

### Release impact

These are source-level findings and test specifications, not runtime verification. No RevenueCat sandbox delivery, PostgreSQL concurrency execution, migration lifecycle, browser security E2E or production operation was performed. The branch remains NOT RELEASE-READY.


## 14. Admin HMAC and shared controls — current-source trace

### ADR-39 / ADR-100 signed script requests

Direct source review at the current branch confirms:
- `backend/app/core/admin_signing.py` signs method, canonical path, raw query and SHA-256 body digest using HMAC-SHA256.
- `backend/app/core/admin_auth.py` enforces a ±300-second timestamp window, nonce length 16–128, constant-time byte comparison, and signature verification **before** nonce consumption (so an invalid signature cannot burn a legitimate nonce).
- Development/test use a process-local nonce set. Staging/production use `claim_admin_nonce()` in the shared SQL store and fail closed with HTTP 503 if replay protection storage is unavailable.
- `backend/app/services/shared_controls.py` stores only SHA-256 nonce digests, scopes them by environment, uses an atomic insert-on-conflict-do-nothing, and opportunistically deletes expired records. The migration `20261128_shared_controls` supplies the composite primary key and expiry index.
- Current script-protected call sites were traced in `content.py`, `analytics.py` (reuses the content dependency), and `push.py`. The app's separate interactive owner/admin UI is not being reclassified as a script-signing route.

Tests in `backend/tests/unit/test_admin_auth.py` cover signature binding to method/path/query/body, plaintext-key rejection, stale timestamps, replay, invalid signatures, non-ASCII signature handling, nonce bounds, signer parity, shared-store use and fail-closed DB outage. These are written tests only; none has executed on the current candidate.

### ADR-61 D1 shared database controls

- `SharedControlStore.take_daily_llm_budget()` uses a conditional atomic upsert; its zero-limit behavior is explicitly an opt-out/no-row behavior and is asserted by `test_daily_budget_isolation...` in the unit suite, so it is not being reported as a quota bypass.
- `consume_rate_limit_bucket()` uses an HMAC keyed by `SECRET_KEY` over environment, window and caller key; the stored key is not a raw IP or an unkeyed hash. Atomic upsert caps each fixed-window bucket.
- `backend/tests/integration/test_shared_controls_postgres.py` exercises nonce and daily-budget claims across independent PostgreSQL engines/pools. The CI workflow sets both `TEST_SHARED_CONTROLS_DATABASE_URL` and `WHETZY_PG_TEST_URL` to its disposable PostgreSQL service, runs fresh Alembic upgrade and downgrade/re-upgrade, and then runs pytest. The variable wiring is present; the workflow still cannot execute because GitHub assigns no runner.

### Remaining security/operations gaps

- This source review does not prove production environment variables, secret rotation, database availability, multi-replica behavior or the PostgreSQL migration lifecycle in the deployed environment.
- The in-process `RateLimitStats` diagnostic still retains raw IP keys without TTL/cardinality bounds and exposes the top IPs through the admin endpoint; tracked in #499. This is distinct from the HMAC-hashed shared enforcement buckets.
- Railway private-network callers can supply arbitrary `X-Real-IP`; IP is not an authentication factor. The private-caller trust boundary remains #498.

**Classification:** IMPLEMENTATION PRESENT / UNIT AND PG TESTS WRITTEN / NOT EXECUTED / PRODUCTION NOT VERIFIED. No HMAC control, database migration or production setting was changed during this audit.
