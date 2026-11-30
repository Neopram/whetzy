# Changelog — Whetzy

Formato: [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)  
Versioning: [Semantic Versioning](https://semver.org/)

---

## [Unreleased] — 2026-11-29 (gobernanza evolutiva y estabilidad de solicitudes)

**ES**
- Se incorpora un protocolo de ejecución no destructivo y la frontera Whetzy–WI: repositorios independientes, sin dependencia runtime ni integración privilegiada implícita.
- Se añaden registros de invariantes de producto, gates UX/WCAG 2.2 AA y deuda técnica basada en evidencia.
- El cliente API acota requests (30 s general, 45 s tutor, 60 s export), incluida la lectura del body. Los timeouts de mutaciones se tratan como resultado incierto; Quiz no duplica el envío ni lo presenta como guardado offline.
- Se añaden pruebas para fetch/body colgados y refresh temporal; están escritas, no ejecutadas.
- Se corrige el puntero documental del head Alembic de la rama a 20261130_admin_action_log_context; no se afirma validación en PostgreSQL.
- No cambia master, no se fusiona PR, no se despliegan servicios ni se aplican migraciones de producción.

**EN**
- Added a non-destructive execution protocol and Whetzy–WI boundary: independently deployable repositories with no mandatory runtime coupling or implicit privileged integration.
- Added product invariants, UX/WCAG 2.2 AA acceptance gates and an evidence-based technical debt register.
- Bounded frontend API requests (30 s default, 45 s tutor, 60 s export), including response-body parsing. Ambiguous mutation timeouts are not retried or mislabeled as offline-saved.
- Added tests for stalled fetch/body and transient auth refresh; tests are written, not executed.
- Updated the branch's documented Alembic source head to 20261130_admin_action_log_context; PostgreSQL runtime validation is still pending.
- No master merge, production deployment or production migration was performed.

---

## [Unreleased] — 2026-11-28 (auditoría de catálogo y glosario por skill)

**ES**
- El glosario admite una asociación opcional `skill_id`; la migración es compatible con los términos históricos por track (`skill_id = NULL`).
- El loader valida que la skill exista y pertenezca al mismo track; el API y el cliente exponen la asociación sin romper términos legacy.
- `scripts/audit_catalog_skill_coverage.py` mide preguntas bilingües, lecciones y mapping de glosario por skill; `--require-skill-glossary` activa el gate estricto cuando todos los tracks estén migrados.
- Se añadieron asociaciones revisadas en 12 tracks y se corrigieron duplicados/definiciones de glosario; el informe de reconciliación registra el mapping parcial y los gates pendientes.
- La migración y las suites todavía no se han ejecutado porque GitHub Actions falla antes de asignar runner. No es un PASS ni un fallo funcional.

**EN**
- Glossary terms now support an optional `skill_id`; historical track-wide entries remain compatible with `skill_id = NULL`.
- The loader validates that a mapped skill exists and belongs to the same track; API and frontend expose the optional association.
- The per-skill catalog auditor measures bilingual questions, lessons, and glossary mappings. Strict enforcement is available once every track has been mapped.
- Selected glossary definitions and duplicate entries were corrected; remaining partial mappings and QA gates are documented.
- Migration and suites have not run because GitHub Actions fails before runner assignment. No PASS is claimed.

**Actualización del mismo corte — 2026-11-28:** la cobertura de glosario se completó después del primer snapshot: 35/35 tracks y 963/963 skills tienen al menos un término asociado; 0 referencias inválidas o cruzadas. De 1.554 términos, 1.067 se vinculan a una skill y 487 permanecen intencionalmente a nivel de track. El gate estricto exige cobertura de todas las skills, no asignar artificialmente los términos transversales.


---

## [Unreleased] — 2026-11-08 (caja de herramientas para integrar PR en uno solo; la app no cambia)

**ES**

- `scripts/integracion/` (`integrar.py`, `resolvers.py`, `figuras.py`, `puertas.py`, README): integra varias ramas en
  una, resuelve solo los choques mecánicos (unión de CHANGELOG/ledger, JSON de referencias por clave, índice de
  fuentes por `url`, cifras recalculadas con `project_snapshot.py`) y **para** ante un conflicto de código, una
  divergencia real o contenido que falta. Sin push, sin `--no-verify`.
- Cada cifra se reescribe con un patrón anclado a su línea que debe casar exactamente una vez (el `sed` global
  de la integración del 2026-11-08 cambiaba cualquier «834»).
- `puertas` da tres veredictos: verde, rojo e **incompleto**. Una puerta saltada (p. ej. Pyodide sin
  `npm ci`) no cuenta como verde; el hook y el nivel 2 sí la dejaban pasar.
- Comprueba que el contenido de una rama fusionada y revertida antes no se pierde en silencio (pasó con
  track26 y track27).
- Guarda nueva `tests/content/test_ids_unicos_glosario.py`: ids de glosario únicos en todo el corpus. Detecta los
  27 ids que repetían track18 y el track22 antiguo de #463 (14 fallos de la suite entera que `tests/content` no veía).
- 42 tests nuevos (incluye un repo git de juguete con cada tipo de conflicto). Mutaciones vistas en rojo: unión
  sin `theirs`, JSON sin divergencia, patrón que casa 0 veces, puerta saltada como verde, contenido contra
  `merge-base` (el defecto original) y «todo conflicto se resuelve solo». Cada una pone en rojo el test que la vigila.
- No cubre: regresión visual y e2e (necesitan Chromium de las capturas y una BD de pruebas), ni escribir contenido
  (necesita un modelo y una clave de API).

- `puertas` añade «cargador real contra Postgres»: crea una base desechable en el Postgres local de
  `INTEGRAR_PG_URL`, corre `alembic upgrade head` y `content_loader`, y se niega con cualquier host que no sea local.
  Es la puerta que habría parado el despliegue roto de #460.

**Estado de entrega al 2026-11-28:** los scripts `scripts/integracion/` y su suite de tests están actualmente en el PR draft #481, no en master. Este bloque describe esa herramienta propuesta; no debe interpretarse como capacidad ya entregada en producción.

**EN**

- `scripts/integracion/`: merges several PR branches into one, auto-resolves mechanical conflicts, recomputes the
  catalogue figures with anchored patterns, and stops on code conflicts. Skipped gates make the verdict
  INCOMPLETE, never green. New corpus-wide glossary-id uniqueness guard.

---
- `puertas` adds "real loader against Postgres": it creates a throwaway database on the local Postgres in
  `INTEGRAR_PG_URL`, runs `alembic upgrade head` and `content_loader`, and refuses any non-local host. It is the
  gate that would have stopped the broken #460 deploy.


## [Unreleased] — 2026-11-08 (arreglo: el despliegue de #460 no arrancaba)

**ES**

- 12 lecciones de track26 tenían `"order": "21"` (cadena) en vez de un entero. SQLite, la base de los tests, lo
  acepta; asyncpg en producción no: `content_loader` fallaba con `DataError`, el contenedor no arrancaba y Railway
  mantuvo el despliegue anterior (#446). Se corrigen los 12 valores y `test_loader_schema.py` añade
  `test_every_integer_column_gets_an_integer`, que recorre todos los campos que el cargador escribe en columnas
  enteras.

**EN**

- 12 track26 lessons had `"order": "21"` (a string) instead of an integer. SQLite (the test database) accepts it;
  asyncpg in production does not, so `content_loader` raised `DataError`, the container never started and Railway
  kept the previous deploy (#446). The 12 values are fixed and `test_loader_schema.py` adds
  `test_every_integer_column_gets_an_integer`, covering every field the loader writes into an integer column.

## [Unreleased] — 2026-11-06 (documentación; la app no cambia)

**ES**

- La app no cambia. Se transcriben la firma de ADR-92 (lección larga) y la aceptación en bloque ADR-99 de las
  18 decisiones del plan de contenido: modelos, orden de producción, topes por lote, exenciones «con código»
  y longitud de trabajo de los exámenes de Microsoft en las metas del catálogo.

**EN**

- The app does not change. The owner's signature of ADR-92 (long lesson) and the ADR-99 block acceptance of
  the 18 content-plan decisions are written down: models, production order, per-batch caps, "with code"
  exemptions and a working exam length for the Microsoft certifications in the catalog targets.

## [Unreleased] — 2026-11-06 (higiene: ningún volcado de base de datos en el repositorio)

**ES**

- Se retiran del índice `backend/backup.sql` y `backend/backup_local.sql` (estaban versionados y vacíos, 0 bytes, sin
  ninguna referencia). `.gitignore` ignora `backup*.sql`, `dump*.sql` y `*.sql.dump`. Nuevo `tests/test_repo_hygiene.py`:
  falla si se versiona un volcado con nombre habitual. Sin cambios de comportamiento.

**EN**

- `backend/backup.sql` and `backend/backup_local.sql` leave the index (they were tracked, empty at 0 bytes, with no references).
  `.gitignore` now ignores `backup*.sql`, `dump*.sql` and `*.sql.dump`. New `tests/test_repo_hygiene.py` fails if a dump with a
  common name is committed. No behaviour change.
## [Unreleased] — 2026-11-06 (el refresh se rota en cada uso, S-3)

**ES**

- Cada sesión guarda el `jti` del refresh vigente (`user_sessions.refresh_jti`, `prev_refresh_jti`, `refreshed_at`;
  migración `20261106_refresh_rotation`, aditiva y reversible). `POST /auth/refresh` cambia el refresh por otro; el
  anterior vale 30 s más (dos pestañas que refrescan a la vez). Reutilizar uno viejo fuera de ese margen revoca la
  sesión entera y deja el evento `refresh_reuse_detected`. Los refresh emitidos antes del cambio no llevan `jti`: el
  primero de cada sesión se acepta y entra en la cadena.
- Sin verificar: Postgres real (la migración no se ha subido ni bajado contra Postgres), carga con refrescos reales
  simultáneos, y que 30 s sea el margen adecuado para redes lentas.

**EN**

- Each session now stores the current refresh `jti`; `POST /auth/refresh` rotates it, the previous one stays valid
  for 30 s, and reusing an older one revokes the session and logs `refresh_reuse_detected`. Pre-change refresh tokens
  have no `jti`: the first one per session is accepted and joins the chain.

---

## [Unreleased] — 2026-11-06 (activar la 2FA corta las demás sesiones, S-4)

**ES**

- `POST /auth/2fa/enable` sube `jwt_version` y revoca las sesiones registradas: una sesión robada antes de activar
  la 2FA deja de valer. Quien activa recibe una sesión nueva en cookies y en el cuerpo (`access_token`,
  `refresh_token`); el cliente la pasa por el mismo puente de iOS que el login. Un código malo no corta nada.
- Sin verificar: Postgres real, iOS real, y qué ve la persona en otros dispositivos al perder la sesión.

**EN**

- `POST /auth/2fa/enable` bumps `jwt_version` and revokes registered sessions, so a session stolen before 2FA was
  turned on stops working. The caller gets a fresh session in cookies and body; the client runs it through the same
  iOS bridge as login. A wrong code revokes nothing.

---

## [Unreleased] — 2026-11-06 (un código TOTP vale una sola vez)

**ES**

- La 2FA acepta cada código **una sola vez** (RFC 6238 §5.2): tras aceptar el paso de 30 s *n*, ni ese código ni uno de un paso
  anterior vuelven a valer. Antes `verify_2fa` guardaba `last_used` y nunca lo comparaba, así que un código visto por encima del
  hombro o capturado en un phishing en tiempo real valía otra vez durante toda su ventana (±30 s). El gasto del paso es un
  `UPDATE` condicional: dos peticiones simultáneas con el mismo código no pasan las dos. Un código con bytes no ASCII devuelve
  `False` en vez de lanzar. Los códigos de respaldo siguen siendo de un solo uso y ya no tocan `last_used`.
- Consecuencia visible: quien activa la 2FA y entra de inmediato **con el mismo código** debe esperar al siguiente (hasta 30 s).
- Sin migraciones. **Pendiente de decisión del dueño (S-4):** activar la 2FA no sube `jwt_version`, así que las sesiones abiertas
  antes siguen vivas; subirlo cerraría también la sesión de quien la activa (como el cambio de contraseña).

**EN**

- 2FA accepts each code **only once** (RFC 6238 §5.2): after step *n* of 30 s is accepted, neither that code nor one from an earlier
  step is valid again. Before, `verify_2fa` stored `last_used` and never compared it, so a code seen over a shoulder or captured by
  real-time phishing was valid again for its whole window (±30 s). Spending the step is a conditional `UPDATE`: two simultaneous
  requests with the same code cannot both pass. A non-ASCII code returns `False` instead of raising. Backup codes remain single-use
  and no longer touch `last_used`.
- Visible consequence: someone who enables 2FA and signs in right away **with the same code** has to wait for the next one (up to 30 s).
- No migrations. **Owner decision pending (S-4):** enabling 2FA does not bump `jwt_version`, so sessions opened before stay alive;
  bumping it would also end the enabling user's own session (like a password change).
## [Unreleased] — 2026-11-02 (las rutas de script exigen una petición firmada con HMAC; la clave simple `X-Admin-Key` ya no se acepta)

**ES**

- `content`, `push` y `analytics` (10 rutas de ingesta y métricas que usa un script sin sesión) exigen una petición **firmada con
  HMAC-SHA256** en todos los entornos, producción incluida. `X-Admin-Key` ya no abre ninguna ruta: se rechaza con 401 y se
  registra sin la clave. La firma cubre método, ruta, **query y cuerpo** (antes solo método y ruta), con ventana de ±5 min y
  nonce de un solo uso; el nonce solo se gasta con una firma válida.
- Nueva herramienta `scripts/admin_request.py` (lee `CONTENT_ADMIN_KEY` del entorno; `--dry-run` imprime las cabeceras).
- ADR-100 (enmienda la ADR-39). **Rotura** para cualquier llamante externo que use la clave simple: recibirá 401.
- Residual: el registro de nonces vive en la memoria de cada proceso.
- Revisión adversaria (2026-11-06): una firma con bytes no ASCII daba 500 en vez de 401 (`hmac.compare_digest` con `str`); ahora se comparan bytes, con prueba en rojo antes del arreglo.

**EN**

- `content`, `push` and `analytics` (10 ingestion and metrics routes used by a script with no session) require an
  **HMAC-SHA256-signed request** in every environment, production included. `X-Admin-Key` no longer opens any route: it is
  rejected with 401 and logged without the key. The signature covers method, path, **query and body** (before: method and path
  only), with a ±5 min window and a single-use nonce; the nonce is only spent on a valid signature.
- New tool `scripts/admin_request.py` (reads `CONTENT_ADMIN_KEY` from the environment; `--dry-run` prints the headers).
- ADR-100 (amends ADR-39). **Breaking** for any external caller still using the plain key: it will get 401.
- Residual: the nonce registry lives in each process's memory.
- Adversarial review (2026-11-06): a signature with non-ASCII bytes gave a 500 instead of a 401 (`hmac.compare_digest` on `str`); bytes are now compared, with a test that failed before the fix.
## [Unreleased] — 2026-11-06 (reembolso de Paddle atómico, Pg-1)

**ES**

- `_apply_refund` ya no hace `commit` entre retirar la certificación y retirar el plan: ambas cosas, y la fila del
  evento en `paddle_events`, se confirman juntas. Antes, si la retirada del plan fallaba después, el evento quedaba
  confirmado, Paddle reintentaba, el reintento se descartaba como duplicado y el plan no se retiraba nunca. La
  cancelación de la suscripción en Paddle sigue yendo después del commit y sin 500 si Paddle no la acepta.
- Sin verificar: Postgres real ni una entrega real de Paddle. Pg-2 y Pg-7 siguen abiertos.

**EN**

- `_apply_refund` no longer commits between revoking the certification and revoking the plan: both, and the
  `paddle_events` row, commit together, so a Paddle retry after a mid-way failure is applied instead of dropped.
## [Unreleased] — 2026-11-06 (canje de códigos promocionales atómico: Pg-4 y Pg-5)

**ES**

- `PromoCodeService.redeem_code` reserva el uso con un `UPDATE ... SET current_uses = current_uses + 1 WHERE current_uses < max_uses`
  (atómico) y hace reserva, concesión de créditos y registro del canje **dentro de un savepoint**. Antes comprobaba
  `current_uses` sobre un objeto ya leído y hacía `+= 1` en Python: dos canjes simultáneos de un código con `max_uses=1`
  concedían los dos, y el contador perdía actualizaciones. Si el mismo usuario canjeaba en paralelo, `uq_user_promo` saltaba
  como `IntegrityError` (500) **después** de haber concedido los créditos; ahora el savepoint lo deshace todo y devuelve `None`.
- Sin migraciones. Sin cambios de precios ni de límites; el comportamiento sin carrera es el mismo.

**EN**

- `PromoCodeService.redeem_code` claims the use with an atomic `UPDATE ... SET current_uses = current_uses + 1 WHERE current_uses <
  max_uses` and performs claim, credit grant and redemption record **inside a savepoint**. Before, it checked `current_uses` on an
  already-loaded object and did `+= 1` in Python: two simultaneous redemptions of a `max_uses=1` code both succeeded, and the
  counter lost updates. If the same user redeemed in parallel, `uq_user_promo` raised an `IntegrityError` (500) **after** credits
  were granted; the savepoint now undoes everything and returns `None`.
- No migrations. No price or limit changes; behaviour without a race is unchanged.
## [Unreleased] — 2026-11-06 (el gasto de créditos bloquea al usuario, Pg-7)

**ES**

- `CreditsService.spend_fifo` pide el bloqueo de la fila del usuario (`SELECT ... FOR UPDATE`) antes de leer el
  saldo. Dos gastos a la vez leían el mismo saldo y los dos escribían su asiento, con saldo negativo. Cuatro
  servicios ya bloqueaban antes de llamar; el clawback de referidos no, y cualquier llamador nuevo tampoco. Pedirlo
  de nuevo dentro de la misma transacción no espera.
- **La carrera no se reprodujo**: SQLite no tiene concurrencia real ni `FOR UPDATE`. El test comprueba, compilando
  con el dialecto de PostgreSQL, que el bloqueo se pide sobre el usuario que gasta y antes de leer el saldo.
  Sin verificar contra Postgres real.

**EN**

- `CreditsService.spend_fifo` now takes the user-row lock before reading the balance, so two concurrent spends
  serialise. The race itself was not reproduced (SQLite has no real concurrency); the test checks the lock is requested.
## [Unreleased] — 2026-11-06 (la dirección de correo ya no se escribe entera en los logs, S-8)

**ES**

- `email_sent`, `email_failed`, `email_not_configured`, el envío en modo log y `email_test_failed` escriben el
  destinatario como `p***@dominio` (`mask_email`) en vez de la dirección completa. Se sigue pudiendo seguir un envío
  por dominio y asunto.
- Tras el §7 (REFUTADA por dos fugas): `email_failed` y `email_test_failed` dejan `logger.exception` y escriben tipo y
  mensaje del error con cada dirección tapada (`redact_emails`), porque un 422 de Resend y `SMTPRecipientsRefused`
  nombran al destinatario; y el arranque del dueño (`bootstrap_owner`) imprime su correo enmascarado. Tests con los dos
  mensajes de proveedor y con el `print` de arranque; mutaciones vistas en rojo (3 y 1 fallos).
- Sin cubrir: el sitio de `email_test_failed` no tiene test propio; el `detail` del 503 de la prueba de correo devuelve
  el error entero al admin que la pidió (respuesta, no log); no se auditaron los logs de terceros (Railway, el
  proveedor de correo).

**EN**

- Recipient addresses in email log lines are now masked (`p***@domain`) via `mask_email`; provider error text is
  logged with every address redacted, and the owner bootstrap prints a masked address.
## [Unreleased] — 2026-11-06 (una carrera sobre un índice único no envenena la transacción, Pg-5)

**ES**

- `CreditsService.grant_credits` y `ReferralService.register_referral` insertan dentro de un savepoint. Dos peticiones
  a la vez pasaban la comprobación previa y la segunda reventaba con `IntegrityError` en el `flush`, dejando
  inservible la transacción de quien llamaba (un alta, un canje). Ahora la perdedora recoge la fila de la ganadora
  (`grant_credits`) o devuelve `None` sin repetir los créditos de bienvenida (`register_referral`). Con el canje de
  promociones (rama `promo-atomico`) cierra Pg-5.
- La carrera se simula haciendo que la comprobación previa no vea la fila; no se reprodujo con concurrencia real ni
  contra PostgreSQL.

**EN**

- `grant_credits` and `register_referral` now insert inside a savepoint, so losing a unique-index race returns the
  winner's row (or `None`) instead of poisoning the caller's transaction.

---
## [Unreleased] — 2026-11-06 (dos eventos de suscripción a la vez no dejan un estado viejo, Pg-2)

**ES**

- El receptor de Paddle bloquea la fila del alumno (`custom_data.user_id`, o la suscripción ya guardada) antes de
  comprobar si un `subscription.*` es más viejo que el último aplicado. Paddle no garantiza el orden de entrega: un
  evento viejo y uno nuevo a la vez pasaban los dos la comprobación, y si el viejo confirmaba el último dejaba su
  estado (p. ej. una suscripción cancelada volvía a figurar activa y de pago).
- **Reproducido con concurrencia real en PostgreSQL 16** (servidor local desechable): sin el bloqueo el estado final
  es `active`/de pago tras un `subscription.canceled` más nuevo; con él, `canceled`. Test
  `test_paddle_orden_race_pg.py`, que solo corre con `WHETZY_PG_TEST_URL`.

**EN**

- The Paddle receiver now locks the subscriber row before the staleness check, so concurrent `subscription.*`
  events apply one at a time and an older event can no longer overwrite a newer one. Reproduced on real PostgreSQL.
## [Unreleased] — 2026-11-06 (un solo pago de instructor por mes aunque se inscriban dos a la vez, Pg-6)

**ES**

- `enroll_student_in_course` bloquea la fila del instructor (`FOR UPDATE`) antes de buscar el pago pendiente del
  mes, y suma `earnings_cents`, `enrolled_count` y `revenue_cents` en SQL en vez de sobre el valor leído.
- Medido en PostgreSQL 16 local con dos inscripciones a la vez y una ventana de 0,5 s: sin el bloqueo, **2** pagos
  del mismo mes para el mismo instructor; con él, 1 y `enrolled_count` = 2 (`test_instructor_payout_race_pg.py`, se
  omite sin `WHETZY_PG_TEST_URL`). Mutación (quitar el bloqueo) vista en rojo.
- Latente: el marketplace está apagado y los cursos de pago se rechazan (41.6). Sin restricción única en la tabla
  (haría falta migración); la serialización la da el bloqueo.

**EN**

- Concurrent enrollments for the same instructor no longer create two pending payouts for the same month.

---

## [Unreleased] — 2026-11-02 (puerta de salida a tiendas: `release_check` y firma de Android)

**ES**

- Nuevo `python scripts/release_check.py`: sin red ni cuentas, falla si no coincide el id de la app o la versión entre
  Capacitor, Android e iOS; si falta la firma de release o hay material de firma versionado; si la descripción corta de
  Play pasa de 80 caracteres; si faltan capturas o gráfico destacado; si `PrivacyInfo.xcprivacy` no se lee; o si el
  texto de las fichas de Play y App Store publica una cifra del catálogo (ADR-98). No compila el AAB/IPA ni sustituye la
  firma real. Las fichas ya no llevan «35 tracks / 730 habilidades / 11 certificaciones»; iOS pasa a `MARKETING_VERSION
  1.0.0`, igual que Android.
- `build.gradle` de Android: firma de release por variables de entorno (`WHETZY_KEYSTORE_PATH`, `_PASSWORD`,
  `WHETZY_KEY_ALIAS`, `WHETZY_KEY_PASSWORD`) y `versionCode` desde `WHETZY_VERSION_CODE`. Sin keystore el release sale
  sin firmar. El keystore no entra en el repo. Sin cambio para el usuario.
- Revisión adversaria (2026-11-06): `release_check` detecta más formas de contraseña escrita y de cifra del catálogo, avisa si `git ls-files` falla y **avisa (WARN) de que `codemagic.yaml` no define `WHETZY_VERSION_CODE`** (cada release saldría con `versionCode` 1; Codemagic firma con `-Pandroid.injected.signing.*` y no usa las `WHETZY_*` de gradle). Sin cambiar `codemagic.yaml`.

**EN**

- New `python scripts/release_check.py`: no network or accounts needed; fails on an app id or version mismatch across
  Capacitor, Android and iOS, a missing release signing config or committed signing material, a Play short description
  over 80 characters, missing screenshots or feature graphic, an unreadable `PrivacyInfo.xcprivacy`, or a catalog figure
  in the Play or App Store listing text (ADR-98). It does not build the AAB/IPA or replace real signing. The listings no
  longer say "35 tracks / 730 skills / 11 certifications"; iOS moves to `MARKETING_VERSION 1.0.0`, same as Android.
- Android `build.gradle`: release signing from environment variables and `versionCode` from `WHETZY_VERSION_CODE`.
  Without a keystore the release is unsigned. The keystore is never committed. No user-facing change.
- Adversarial review (2026-11-06): `release_check` catches more forms of a hard-coded password and of catalog figures, warns when `git ls-files` fails, and **warns (WARN) that `codemagic.yaml` does not define `WHETZY_VERSION_CODE`** (every release would ship `versionCode` 1; Codemagic signs with `-Pandroid.injected.signing.*` and does not use gradle's `WHETZY_*`). `codemagic.yaml` is unchanged.
## [Unreleased] — 2026-11-06 (el service worker muestra las notificaciones push)

**ES**

- `public/sw.js` gana los manejadores `push` y `notificationclick`. El backend ya enviaba Web Push (`push_service.send_to_user`,
  recordatorio de racha y reto de duelo) y el cliente ya se suscribía, pero el service worker solo tenía `install`, `activate`
  y `fetch`: el navegador recibía el mensaje y **no mostraba nada**. Ahora muestra título, cuerpo y etiqueta del servidor (un push
  vacío o con JSON roto muestra «Whetzy»); al pulsar enfoca la app abierta o la abre, y el destino solo puede ser una ruta de la
  propia app (una URL externa cae a «/»).
- Sin cambios en el backend. **Sigue pendiente (no es de este cambio):** nada en el repo dispara `POST /push/streak-reminder`
  (hace falta un cron externo con firma HMAC) y el reto de duelo no manda `url`.

**EN**

- `public/sw.js` gains `push` and `notificationclick` handlers. The backend already sent Web Push (`push_service.send_to_user`,
  streak reminder and duel challenge) and the client already subscribed, but the service worker only had `install`, `activate`
  and `fetch`: the browser received the message and **showed nothing**. It now shows the server's title, body and tag (an empty or
  malformed push shows "Whetzy"); clicking focuses the open app or opens it, and the target can only be a path of the app itself
  (an external URL falls back to "/").
- No backend changes. **Still pending (not part of this change):** nothing in the repo triggers `POST /push/streak-reminder` (an
  external cron with an HMAC signature is needed) and the duel challenge sends no `url`.
## [Unreleased] — 2026-11-06 (retiradas dos dependencias del frontend sin ningún uso)

**ES**

- `react-router-dom` y `@tanstack/react-query` salen de `frontend/package.json` y del `package-lock.json` (−91 líneas, incluidas
  sus dependencias transitivas). Ningún fichero de `src/`, `e2e/`, `scripts/` ni `vite.config.ts` las importaba: el enrutado es
  manual por ruta en `App.tsx` y las llamadas van por `services/api.ts`. Menos superficie de avisos de seguridad y de instalación.
  Sin cambios de comportamiento. La guarda `[13]` de `check_docs.py` exigía `react-router-dom` bajo el bloque de Dependabot que ignora majors; pasa a vigilar `@vitest/coverage-v8` (cuyo major 5 también rompió el build), con la mutación comprobada.

**EN**

- `react-router-dom` and `@tanstack/react-query` leave `frontend/package.json` and `package-lock.json` (−91 lines, transitive
  dependencies included). No file in `src/`, `e2e/`, `scripts/` or `vite.config.ts` imported them: routing is manual per path in
  `App.tsx` and calls go through `services/api.ts`. Less install and security-advisory surface. No behaviour change. Guard `[13]` in `check_docs.py` required `react-router-dom` under the Dependabot block that ignores majors; it now watches `@vitest/coverage-v8` (whose major 5 also broke the build), mutation-checked.
## [Unreleased] — 2026-11-02 (Hoy: «Tu estado» desplegado y tu actividad)

**ES**

- «Tu estado» sale desplegado también en móvil (antes solo a ancho de escritorio); se puede plegar.
- Nuevo bloque «Tu actividad» dentro de «Tu estado»: tiempo respondiendo, respuestas y aciertos de hoy, 7 y 30 días
  (de `GET /progress/activity`). Es tiempo respondiendo, no tiempo de estudio total; sin respuestas no muestra un 0 %.

**EN**

- "Your status" now opens expanded on mobile too (it used to only on desktop width); it can still be collapsed.
- New "Your activity" block inside "Your status": time answering, answers and accuracy for today, 7 and 30 days
  (from `GET /progress/activity`). It is time answering, not total study time; with no answers it shows no 0%.
## [Unreleased] — 2026-11-06 (bloqueo por cuenta en el login, S-6)

**ES**

- `check_lockout` suma ahora los fallos de la cuenta desde cualquier IP: a partir de 20 en 15 minutos, y desde el
  último acceso correcto, hay una espera que sube 1 s, 2 s, 4 s... con tope de 60 s. Antes solo contaba por pareja
  correo + IP, así que repartir los intentos entre IPs nunca bloqueaba. El tope y el umbral alto evitan que un
  tercero deje fuera a la persona legítima. El intento que el bloqueo rechaza ya no se registra como fallo (no
  comprobó ninguna contraseña), y una IP desde la que la cuenta entró bien en los últimos 30 días queda exenta del
  bloqueo de cuenta. Residual: un tercero que siga intentando cada ~60 s mantiene el bloqueo para quien entre desde
  una IP nueva. El límite de peticiones por proceso sigue igual.
- Sin verificar: Postgres real, ni cuántos intentos legítimos fallidos suele hacer una persona. `/admin/security/lockouts`
  sigue listando solo parejas correo + IP: no muestra este bloqueo.

**EN**

- `check_lockout` now also sums an account's failures across all IPs: from 20 in 15 minutes, since the last
  successful login, there is a doubling wait (1 s, 2 s, 4 s...) capped at 60 s. The per-process request limit is unchanged.
## [Unreleased] — 2026-11-06 (al alargar el lote de bienvenida, sus gastos caducan con él, Pg-3)

**ES**

- `ReferralService._extend_welcome` alarga a 90 días la caducidad del lote de bienvenida **y la de sus gastos**.
  Un gasto hereda la caducidad de su lote para salir del saldo a la vez; alargar solo el lote dejaba el gasto con
  los 30 días viejos, así que a los 30 días caducaba el gasto (negativo) y el lote seguía, y el saldo salía más
  alto de lo que era.
- Los lotes ya alargados antes de este cambio no se corrigen: sus gastos siguen con la caducidad vieja. Hace falta
  una consulta de solo lectura para saber cuántos hay; no se ha ejecutado contra producción.

**EN**

- `_extend_welcome` now extends the welcome lot's spend rows together with the lot, so the balance is not
  overstated once the original 30 days pass. Lots extended before this change are not repaired.

---
## [Unreleased] — 2026-11-06 (evidencia de master y correcciones de docs)

**ES**

- Evidencia medida sobre `master` `aa551c80` en un worktree limpio (Python 3.12, SQLite en memoria): suite
  entera del backend, 1 fallo, 80467 pasados, 30 omitidos, 21 xfailed, 18 min 30 s. El fallo es la bomba de fecha de
  `test_llm_prices.py` (la arregla la rama `fix-fecha-precios`). `pip-audit -r backend/requirements.txt --no-deps`:
  sin vulnerabilidades conocidas (no cubre transitivas). `npm audit` (frontend, solo lockfile): 6 moderadas, 0 altas,
  0 críticas, todas en la cadena de `@capacitor/cli` (`xcode`, `uuid`, `glob`, `minimatch`, `rimraf`); no se ejecutó
  `npm audit fix`. El CI remoto de GitHub Actions falla en ~4 s también en `master` (H.13).
- `RUNBOOK.md` y `COMMAND_CENTER.md` corregidos (D-02, D-03, D-04).

## [Unreleased] — 2026-11-01 (nuevo endpoint GET /progress/activity)

**ES**

- Nuevo `GET /progress/activity?tz_offset_min=`: la actividad propia del usuario (respuestas, aciertos, precisión,
  tiempo respondiendo y días activos) de hoy, los últimos 7 y los últimos 30 días naturales, más la serie diaria de
  30 días con ceros en los días sin actividad. Es tiempo RESPONDIENDO (tope de 300 s por respuesta), no tiempo de
  estudio total. Precisión `null` si no hay respuestas. Solo lectura, sin migración.

**EN**

- New `GET /progress/activity?tz_offset_min=`: the user's own activity (answers, correct, accuracy, answering time and
  active days) for today, the last 7 and the last 30 calendar days, plus a 30-day daily series with zeros on idle
  days. It is time spent ANSWERING (capped at 300 s per answer), not total study time. Accuracy is `null` when there
  are no answers. Read-only, no migration.

## [Unreleased] — 2026-10-31 (documentación; la app no cambia)

**ES**

- La app no cambia. Se pone al día la documentación interna del acabado neón (qué hay ya en pantalla, cómo se
  comprueba y qué falta) y queda anotada, para que el dueño la firme, la decisión del camino de Rutas en lista.

**EN**

- The app does not change. The internal documentation of the neon finish is brought up to date (what is already on
  screen, how it is checked and what is missing), and the decision to show the Tracks path as a list is written
  down for the owner to sign.

## [Unreleased] — 2026-11-01 (Ajustes: secciones, interruptores comunes y «Restaurar valores»)

**ES**

- El panel del engranaje se ordena en cuatro secciones con título: Apariencia (tema e idioma), Experiencia visual (dial de efectos 0–4 con una línea que describe el nivel), Sonido y vibración, e Información (preguntas frecuentes, privacidad y términos).
- Con «reducir movimiento» activo en el aparato, el panel avisa de que los efectos se limitan al nivel 1 y describe ese nivel, no el elegido.
- El interruptor de vibración solo aparece si el aparato puede vibrar (misma comprobación que usa el bus de feedback: `hapticsSupported`).
- Nuevo botón «Restaurar valores», con confirmación dentro del panel: devuelve tema, efectos, sonido y vibración a sus valores por defecto reales; el idioma no cambia.
- `Switch` y `Segmented` pasan a `components/common/` (objetivos de 44 px, foco visible, estado marcado sin depender solo del color). Ninguna preferencia toca evaluaciones ni puntuaciones.

**EN**

- The gear panel is organised into four titled sections: Appearance (theme and language), Visual experience (0–4 effects dial with a line describing the level), Sound and vibration, and Information (FAQ, privacy and terms).
- With the device's reduce-motion setting on, the panel says effects are limited to level 1 and describes that level, not the chosen one.
- The vibration switch only shows when the device can vibrate (the same check the feedback bus uses: `hapticsSupported`).
- New "Restore defaults" button, confirmed inside the panel: it sets theme, effects, sound and vibration back to their real defaults; language is untouched.
- `Switch` and `Segmented` move to `components/common/` (44 px targets, visible focus, state shown without relying on colour alone). No preference affects assessments or scores.

---

## [Unreleased] — 2026-10-31 (la barra inferior ya no tapa el final de las páginas)

**ES**

- El final de cada pantalla (por ejemplo «Eliminar cuenta» en Perfil) dejaba de quedar bajo la barra inferior: ahora la página reserva su sitio a cualquier ancho.
- «Cerrar sesión» también está en Ajustes, el engranaje de la barra superior, y no solo en Perfil.

**EN**

- The end of every screen (for example "Delete account" in Profile) no longer sits under the bottom bar: the page now reserves room for it at any width.
- "Sign out" is also in Settings, the gear in the top bar, and not only in Profile.

## [Unreleased] — 2026-11-01 (portada: titular nuevo, un solo arte y banderas iluminadas)

**ES**

- El titular de la portada ahora dice «No estudies a ciegas. Descubre si estás preparado.».
- El arte junto al móvil de la portada pasa de dos piezas sueltas a una sola, más grande y alineada con el móvil.
- En el selector de idioma, la bandera activa se ilumina en lugar de enmarcarse en otro cuadro; la otra queda atenuada.

**EN**

- The home page headline now reads "Don't study blindly. Find out if you're ready."
- The artwork next to the phone on the home page goes from two scattered pieces to a single larger one, aligned with the phone.
- In the language selector, the active flag now glows instead of sitting in a separate box; the other one is dimmed.

## [Unreleased] — 2026-11-01 (la portada ya no publica cifras)

**ES**

- La portada ya no muestra el número de preguntas ni de rutas: ni en la etiqueta del inicio, ni en el bloque de cifras, ni en los planes, ni en los datos que leen los buscadores. La etiqueta dice ahora «Certificaciones y programación · ES / EN».

**EN**

- The home page no longer shows the number of questions or tracks: not in the badge, not in the stats block, not in the plan lists, and not in the data search engines read. The badge now reads "Certifications and programming · EN / ES".

## [Unreleased] — 2026-11-01 (Panel del dueño: Command Center)

**ES**

- El panel de administración es ahora un escritorio de ventanas, con paleta de comandos (Ctrl/⌘ K) y enlaces directos a cada sección. Solo lo ve el dueño.
- Contenido: se puede explorar el banco, validarlo, verlo como lo vería el alumno y preparar una corrección como parche descargable. El panel no guarda ni publica nada.
- Nueva sección de calibración del motor y de preguntas por versión; cuando hay pocos datos, lo dice.
- Todas las secciones del panel exigen la verificación en dos pasos.

**EN**

- The admin panel is now a desktop of windows, with a command palette (Ctrl/⌘ K) and direct links to each section. Only the owner sees it.
- Content: the question bank can be explored, validated, previewed the way a learner sees it, and a fix can be prepared as a downloadable patch. The panel saves and publishes nothing.
- New section on engine calibration and on questions by version; when there is little data, it says so.
- Every section of the panel requires two-step verification.

## [Unreleased] — 2026-11-01 (Pulidos de accesibilidad)

**ES**

- Las etiquetas apagadas y las insignias del catálogo se leen mejor, y los enlaces de la página de inicio son más fáciles de tocar en el móvil.

**EN**

- Muted labels and the catalogue badges are easier to read, and the links on the home page are easier to tap on mobile.

## [Unreleased] — 2026-11-01 (Inicio en ordenador)

**ES**

- En ordenador, Hoy se reorganiza en tres filas: tu preparación y lo siguiente que toca, tu estado con el progreso por dominio ya abierto, y tu racha y misiones.
- En el móvil no cambia nada.

**EN**

- On a computer, Today is laid out in three rows: your preparation and what comes next, your state with progress per domain already open, and your streak and missions.
- Nothing changes on mobile.

## [Unreleased] — 2026-11-01 (Página de inicio y transparencia renovadas)

**ES**

- La página de inicio estrena titular, una sección sobre cómo se evalúa lo que sabes y un botón para explorar las certificaciones.
- «Evidencia» pasa a ser una página de transparencia: qué mide Whetzy, qué no puede concluir y de dónde salen las preguntas.
- Dos artículos del blog se han reescrito y tienen una dirección nueva.

**EN**

- The home page gets a new headline, a section on how what you know is assessed and a button to explore certifications.
- "Evidence" becomes a transparency page: what Whetzy measures, what it can't conclude and where the questions come from.
- Two blog articles were rewritten and have a new address.

## [Unreleased] — 2026-10-31 (Nueva tipografía y colores de estado)

**ES**

- Toda la app usa la tipografía Manrope, con una escala de tamaños más contenida.
- Los estados de tus habilidades tienen colores nuevos: «en desarrollo» en cian, «fuerte» en verde, «evidencia insuficiente» en rojo suave y «sin practicar» en gris.

**EN**

- The whole app now uses the Manrope typeface, with a tighter type scale.
- Skill states have new colours: "developing" in cyan, "strong" in green, "insufficient evidence" in soft red and "not practised" in grey.

## [Unreleased] — 2026-10-31 (Toda la app con el diseño neón)

**ES**

- Onboarding, prueba de nivel, liga, duelos, perfiles, estadísticas, cartera, pago, certificado, examen de ruta, informe, evidencia, playground, proyectos, catálogo, instructor, páginas legales, estado, borrar cuenta, admin y preparación: el mismo diseño neón que el resto.
- La prueba de nivel se puede dejar a mitad y volver a Hoy.

**EN**

- Onboarding, placement test, league, duels, profiles, stats, wallet, checkout, certificate, track exam, report, evidence, playground, projects, catalogue, instructor, legal pages, status, delete account, admin and readiness: the same neon design as the rest.
- The placement test can be left halfway to go back to Today.

## [Unreleased] — 2026-10-31 (Certificación con el diseño aprobado)

**ES**

- La entrada al simulacro y al examen certificador, en dos tarjetas compactas.
- Durante el examen, la cuadrícula de preguntas está siempre a la vista para saltar a cualquiera.
- El resultado dice primero cuántas has acertado, con una fila por dominio.

**EN**

- The mock exam and certifying exam entry, in two compact cards.
- During the exam, the question grid is always visible to jump to any question.
- The result leads with how many you got right, with one row per domain.

## [Unreleased] — 2026-10-31 (Lección con el diseño aprobado)

**ES**

- La lección lleva su propia barra con la racha y el XP, y el ejemplo de código va en su tarjeta con «Copiar» dentro.

**EN**

- Lessons have their own bar with the streak and XP, and the code example sits in its own card with "Copy" inside.

## [Unreleased] — 2026-10-31 (Quiz con el diseño aprobado)

**ES**

- Durante el quiz, su propia barra arriba y las opciones dentro de la tarjeta de la pregunta.
- La respuesta, en una tarjeta compacta con «¿Por qué?» y «Reportar» como enlaces.
- El recuento final, más corto, con las dos acciones en fila.

**EN**

- During a quiz, its own bar at the top and the options inside the question card.
- The answer, in a compact card with "Why?" and "Report" as links.
- The final tally, shorter, with both actions side by side.

## [Unreleased] — 2026-10-31 (Practicar con el diseño aprobado)

**ES**

- Practicar tiene tarjetas más altas, cada modo con su icono en una baldosa y el texto a todo el ancho.

**EN**

- Practice has taller cards, each mode with its icon on a tile and the text across the full width.

## [Unreleased] — 2026-10-31 (Rutas con el diseño aprobado)

**ES**

- El catálogo de rutas tiene una sola fila de filtros y tarjetas con su icono 3D, sus datos y sus etiquetas.
- Cada ruta abre con su nombre y su estado arriba, y la prueba de nivel bien a la vista.

**EN**

- The track catalogue has a single row of filters and cards with their 3D icon, data and tags.
- Each track opens with its name and state at the top, and the placement test in plain view.

## [Unreleased] — 2026-10-31 (Hoy con el diseño aprobado)

**ES**

- Hoy tiene el diseño aprobado: título grande, «Hoy toca» con un solo mensaje claro y «Tu estado» compacto, con tu estado en una etiqueta y el detalle al tocar la flecha.

**EN**

- Today has the approved design: a large title, «Today» with one clear message and a compact «Where you stand», with your state as a label and the detail behind the arrow.

## [Unreleased] — 2026-10-31 (acceso con el diseño nuevo)

**ES**

- Crear cuenta, entrar, verificar el correo y recuperar la contraseña tienen el diseño nuevo: tarjeta destacada con su objeto 3D, pestañas en píldora y campos más claros.
- El botón de Google se ve en su versión clara.

**EN**

- Sign-up, sign-in, email verification and password recovery get the new design: a featured card with its 3D object, pill tabs and clearer fields.
- The Google button uses its light version.

## [Unreleased] — 2026-10-31 (la portada, a escala del diseño aprobado)

**ES**

- En ordenador, la portada guarda las proporciones del diseño aprobado en cualquier ancho de pantalla.
- La portada tiene más luz: resplandores azules, el teléfono iluminado y el arte 3D a su tamaño.
- El botón principal de toda la app pasa a un degradado de cian a azul.

**EN**

- On desktop, the home page keeps the proportions of the approved design at any screen width.
- The home page has more light: blue glows, the lit phone and the 3D art at full size.
- The main button across the app becomes a cyan-to-blue gradient.

## [Unreleased] — 2026-10-31 (277 preguntas de certificación rehechas)

**ES**

- 277 preguntas de práctica de MLA-C01, AZ-900, AI-901 y DP-900 eran plantillas vacías («¿Cómo se integra X con
  otros componentes del ecosistema?») con opciones que nadie elegiría, como «el color del logotipo del servicio».
  Se han reescrito desde la documentación oficial de AWS y Microsoft Learn, que se enlaza como fuente.
- Ninguna opción en inglés de AZ-900, AI-901 ni DP-900 lleva ya palabras en español.

**EN**

- 277 practice questions in MLA-C01, AZ-900, AI-901 and DP-900 were empty templates ("How does X integrate with
  other components of the ecosystem?") with options nobody would pick, such as "the color of the service logo".
  They have been rewritten from the official AWS and Microsoft Learn documentation, which is linked as their source.
- No English option in AZ-900, AI-901 or DP-900 carries Spanish words any more.

## [Unreleased] — 2026-10-30 (9 preguntas nuevas de AZ-900)

**ES**

- Microsoft Azure Fundamentals (AZ-900) suma 9 preguntas de práctica nuevas (almacenamiento, costes, gobierno,
  Resource Manager y Resource Graph): ahora hay 304. Salen de la documentación oficial de Azure, que se enlaza como
  fuente. Con esto, las 11 certificaciones tienen al menos 300 preguntas de práctica.

**EN**

- Microsoft Azure Fundamentals (AZ-900) gains 9 new practice questions (storage, costs, governance, Resource Manager
  and Resource Graph), for 304 in total. They come from the official Azure documentation, which is linked as their
  source. With this, all 11 certifications have at least 300 practice questions.

## [Unreleased] — 2026-10-30 (34 preguntas nuevas de PCEP)

**ES**

- PCEP (Python Institute) suma 34 preguntas de práctica nuevas: ahora hay 301. Salen de la documentación oficial de
  Python, que se enlaza como fuente; casi todas muestran código cuya salida se comprobó ejecutándolo, y 5 son
  ejercicios para completar y ejecutar en el navegador.

**EN**

- PCEP (Python Institute) gains 34 new practice questions, for 301 in total. They come from the official Python
  documentation, which is linked as their source; almost all of them show code whose output was checked by running
  it, and 5 are exercises you complete and run in the browser.

## [Unreleased] — 2026-10-31 (portada nueva y brillo neón en todas las tarjetas)

**ES**

- La portada se rehace con el diseño nuevo:
  - una pregunta real dentro de un móvil;
  - siete áreas con sus rutas y los códigos de examen;
  - el motor de aprendizaje en cuatro pasos;
  - los planes con su icono;
  - preguntas frecuentes a dos columnas.
- Todas las tarjetas vuelven a llevar la línea azul y el halo, como en el diseño aprobado.
- Nuevos iconos y objetos 3D propios para toda la app.

**EN**

- The home page is rebuilt with the new design:
  - a real question inside a phone;
  - seven areas with their tracks and exam codes;
  - the learning engine in four steps;
  - plans with their icon;
  - a two-column FAQ.
- Every card gets the blue line and glow back, as in the approved design.
- New icons and 3D objects of our own for the whole app.

## [Unreleased] — 2026-10-31 (sistema de diseño v2: colores, letra y espaciado)

**ES**

- Whetzy usa una sola tipografía, Inter, también en los títulos, y carga una fuente menos.
- Colores afinados: un cian más vivo, texto más claro y superficies con más contraste entre sí.
- Solo brilla lo importante: la tarjeta destacada, lo que eliges y lo activo. El resto de tarjetas va más limpio.
- Más margen en el móvil, tarjetas algo menos redondeadas y botones con un trazo más ligero.

**EN**

- Whetzy uses a single typeface, Inter, headings included, and loads one font fewer.
- Refined colours: a brighter cyan, lighter text and surfaces with more contrast between them.
- Only what matters glows: the featured card, your choice and whatever is active. The other cards look cleaner.
- More margin on mobile, slightly less rounded cards and buttons with a lighter weight.

## [Unreleased] — 2026-10-31 (certificarse en neón)

**ES**

- El simulacro estrena el acabado neón: opciones con su letra en un círculo, el reloj con su icono, la cuadrícula de
  preguntas y una tarjeta clara para confirmar la entrega.
- El resultado enseña cada dominio en su tarjeta con la barra en cian.
- Preparación, Hoy por dominios y el pago van en tarjetas neón.
- La barra del reloj del examen ya no se esconde al bajar.

**EN**

- The mock exam gets the neon finish: options with their letter in a circle, the clock with its icon, the question
  grid and a clear card to confirm submission.
- The result shows each domain on its card with a cyan bar.
- Readiness, Today by domain and checkout sit on neon cards.
- The exam clock bar no longer hides when you scroll.

## [Unreleased] — 2026-10-30 (volver mañana en neón)

**ES**

- Practicar estrena el acabado neón: cada modo con su icono en un círculo, y la práctica adaptativa destacada.
- Las misiones del día llevan un icono según lo que piden, una barra cian y, al completarlas, el check verde.
- En Hoy, la racha y las misiones van en tarjetas neón, y la llama en su círculo.

**EN**

- Practice gets the neon finish: each mode with its icon in a circle, and adaptive practice highlighted.
- Daily missions show an icon for what they ask, a cyan bar and, once done, the green check.
- On Today, the streak and the missions sit on neon cards, with the flame in its circle.

## [Unreleased] — 2026-10-30 (práctica en neón)

**ES**

- Las preguntas estrenan el acabado neón: cada opción con su letra en un círculo, y el acierto en verde y el fallo
  en rojo, con su icono.
- Al salir de una práctica, una tarjeta clara te deja «Seguir» o «Salir».
- El resumen de la sesión enseña aciertos, combo y XP con su icono.
- La barra de arriba de la práctica (cerrar, progreso y tiempo) ya no se esconde al bajar.

**EN**

- Questions get the neon finish: each option with its letter in a circle, and right answers in green and wrong ones
  in red, with their icon.
- When you leave a practice session, a clear card lets you «Keep going» or «Leave».
- The session summary shows correct answers, combo and XP with their icon.
- The practice top bar (close, progress and time) no longer hides when you scroll.

## [Unreleased] — 2026-10-30 (rutas y lecciones en neón)

**ES**

- Rutas tiene buscador: escribe parte del nombre, con o sin tildes y en español o en inglés.
- El camino de cada ruta es una lista: cada habilidad en su fila con su estado, unidas por una línea. Al tocar una,
  ves su tarjeta con «Lección» y «Practicar».
- Los filtros y las pestañas de Rutas son píldoras, y la elegida brilla en cian.
- En las lecciones, el código lleva números de línea (no se copian) y la salida va en su tarjeta verde.
- La barra de arriba de la lección (cerrar y progreso) ya no se esconde al bajar.

**EN**

- Tracks has a search box: type part of the name, with or without accents, in Spanish or English.
- Each track's path is a list: every skill on its own row with its status, joined by a line. Tap one to see its card
  with «Lesson» and «Practice».
- The Tracks filters and tabs are pills, and the chosen one glows cyan.
- In lessons, code has line numbers (they are not copied) and the output sits on its green card.
- The lesson's top bar (close and progress) no longer hides when you scroll.

## [Unreleased] — 2026-10-30 (primer día en neón)

**ES**

- Al empezar, cada pregunta va en su tarjeta: una barra por pasos y opciones grandes con su icono. Puedes volver
  atrás sin perder lo que elegiste, y con teclado eliges con 1–9.
- Las rutas salen agrupadas por campo, cada una con su icono neón.
- La prueba de nivel estrena el acabado neón: la pregunta en su tarjeta y cada opción con su letra en un círculo.
- Hoy lleva su pieza 3D junto al título.

**EN**

- When you start, each question sits on its own card: a progress bar by steps and large options with their icon.
  You can go back without losing what you chose, and with a keyboard you pick with 1–9.
- Tracks are grouped by field, each with its neon icon.
- The placement test gets the neon finish: the question on its card and each option with its letter in a circle.
- Today shows its 3D piece next to the title.

## [Unreleased] — 2026-10-30 (portada y acceso en neón)

**ES**

- La portada de whetzy.com estrena el acabado neón:
  - la cabecera lleva el nombre;
  - las cifras van en una sola línea;
  - el titular resalta su segunda frase;
  - la demo de la pregunta brilla.
- En crear cuenta e iniciar sesión, los campos se iluminan al escribir.
- Entrar es más rápido: primero eliges cómo (Apple, Google o tu correo) y, si eliges el correo, ves solo sus campos.

**EN**

- The whetzy.com home page gets the neon finish:
  - the header shows the name;
  - the figures fit on one line;
  - the headline highlights its second sentence;
  - the question demo glows.
- On sign-up and sign-in, the fields light up as you type.
- Signing in is quicker: first pick how (Apple, Google or your email) and, if you pick email, you only see its fields.

## [Unreleased] — 2026-10-30 (iconos neón)

**ES**

- Los iconos de rutas, racha, ligas, misiones y logros son los nuevos neón: con volumen y brillo, en los dos
  temas.
- Cada ruta de certificación tiene el suyo. AWS Solutions Architect ya no comparte icono con Cloud
  Practitioner.

**EN**

- Track, streak, league, mission and achievement icons are the new neon ones, with depth and glow, in both
  themes.
- Each certification track has its own. AWS Solutions Architect no longer shares its icon with Cloud
  Practitioner.

## [Unreleased] — 2026-10-30 (primer paso del acabado neón)

**ES**

- Nuevo acabado «neón» en lo que comparten todas las pantallas:
  - la barra inferior flota, con la pestaña activa iluminada en cian;
  - el botón principal es una píldora cian con brillo;
  - la cabecera lleva la racha y la experiencia en píldoras con borde;
  - las tarjetas comunes llevan una línea azul fina con un halo suave.
- En tema claro, lo mismo en tonos más suaves.
- Si apagas los efectos o tu sistema pide menos transparencia, los halos se apagan.
- Cada pantalla irá tomando el acabado completo en las próximas versiones.

**EN**

- New "neon" finish on what every screen shares:
  - the bottom bar floats, with the active tab lit in cyan;
  - the main button is a glowing cyan pill;
  - the header shows your streak and XP in outlined pills;
  - shared cards have a thin blue line with a soft glow.
- The light theme gets the same in softer tones.
- If you turn effects off, or your system asks for less transparency, the glows go away.
- Each screen will get the full finish in upcoming releases.

## [Unreleased] — 2026-10-30 (decisión de diseño; la app no cambia todavía)

**ES**

- Todavía no cambia nada en la app. Queda decidido y ordenado el nuevo acabado visual («neón»), que llegará pantalla
  por pantalla en próximas versiones.

**EN**

- Nothing changes in the app yet. The new visual finish ("neon") is decided and planned, and it will arrive screen
  by screen in upcoming releases.

## [Unreleased] — 2026-10-29 (86 preguntas nuevas de AWS AI Practitioner)

**ES**

- AWS Certified AI Practitioner (AIF-C01) suma 86 preguntas de práctica nuevas en sus 15 habilidades: ahora hay 311. Cada una está escrita con palabras propias a partir de la documentación oficial de AWS, que se enlaza como fuente.
- En las preguntas de AIF-C01, de práctica y del simulacro, la respuesta correcta ya no se delata por ser la opción más corta.

**EN**

- AWS Certified AI Practitioner (AIF-C01) gains 86 new practice questions across its 15 skills, for 311 in total. Each one is written in original wording from the official AWS documentation, which is linked as its source.
- In the AIF-C01 questions, both practice and mock exam, the correct answer no longer gives itself away by being the shortest option.

## [Unreleased] — 2026-10-29 (quién presta Whetzy, en los textos legales)

**ES**

- Privacidad, Términos y Reembolso dicen quién presta Whetzy y quién es el responsable de tus datos: Federico Galindez Tarricone, persona física, con su correo de contacto. Las compras las sigue vendiendo Paddle.com como comerciante registrado.

**EN**

- Privacy, Terms and Refund now say who provides Whetzy and who controls your data: Federico Galindez Tarricone, an individual, with a contact address. Purchases are still sold by Paddle.com as merchant of record.

## [Unreleased] — 2026-10-28 (la banda de una habilidad solo cuenta la práctica)

**ES**

- «Fuerte», «En desarrollo» y «Evidencia insuficiente» cuentan solo las respuestas de práctica: los duelos siguen moviendo tu dominio y llenando tu marca, pero no te dan banda por sí solos. La app y el servidor usan ya la misma regla.

**EN**

- "Strong", "Developing" and "Not enough evidence" count only practice answers: duels still move your mastery and fill your mark, but don't earn a band on their own. The app and the server now use the same rule.

## [Unreleased] — 2026-10-28 (los repasos no se alejan meses por una sesión rápida)

**ES**

- Si respondes muy rápido y bien varias preguntas de la misma habilidad en una sesión, su próximo repaso ya no se va a meses vista: el mismo día, las respuestas siguientes cuentan como «bien», no como «fácil».

**EN**

- If you answer several questions on the same skill quickly and correctly in one session, its next review no longer jumps months ahead: on the same day, later answers count as "good", not "easy".

## [Unreleased] — 2026-10-27 (campos sin zoom en el iPhone y vista previa al compartir)

**ES**

- En pantallas táctiles (móvil en vertical u horizontal y tableta), los campos de texto miden 16 px: registro, entrada, buscadores, Cartera, Duelos, Instructor… El iPhone ya no acerca la pantalla al tocarlos.
- Al compartir whetzy.com, la vista previa dice lo mismo que la portada: «Prepárate para tu certificación. Sabrás cuándo estás listo.»

**EN**

- On touch screens (phone in portrait or landscape, and tablets), text fields are 16 px: sign-up, log-in, search boxes, Wallet, Duels, Instructor… The iPhone no longer zooms in when you tap them.
- When you share whetzy.com, the preview says the same as the home page: "Prepare for your certification. Know when you're ready."

## [Unreleased] — 2026-10-27 (la marca de evidencia anima solo lo de tu sesión)

**ES**

- En el resumen de la sesión, las celdas que entran animadas son las de tus respuestas de ahora: un acierto ya no anima un anillo de un fallo anterior, y si no se pudo leer tu evidencia de antes no se anima nada.

**EN**

- In the session summary, the cells that animate in are the ones from this session's answers: a correct answer no longer animates the ring of an earlier miss, and if your earlier evidence could not be read, nothing animates.

## [Unreleased] — 2026-10-26 (portada nueva: una pregunta real y el mapa del examen; ADR-80)

**ES**

- La portada te deja responder una pregunta real de AWS Cloud Practitioner sin crear cuenta, con su explicación y su fuente, y te enseña cómo se ve la primera marca de evidencia en el mapa del examen. Es una muestra: no se guarda.
- Ves qué certificaciones preparamos, con su código y el formato del examen.
- Ya no comparamos Whetzy con otras plataformas en la portada.

**EN**

- The home page lets you answer a real AWS Cloud Practitioner question without an account, with its explanation and source, and shows what the first evidence mark looks like on the exam map. It is a sample: it isn't saved.
- You can see which certifications we prepare, with their code and exam format.
- The home page no longer compares Whetzy with other platforms.

## [Unreleased] — 2026-10-26 (marcas de evidencia en el resumen y en Rutas; ADR-80, oleada 2a)

**ES**

- Al terminar una sesión, cada habilidad practicada enseña su marca de evidencia y las celdas que acabas de ganar entran animadas.
- En Rutas, el detalle de cada habilidad y la lista del currículo llevan la misma marca junto a su estado.

**EN**

- When a session ends, every skill you practised shows its evidence mark, and the cells you just earned animate in.
- In Paths, each skill's detail and the curriculum list carry the same mark next to its state.

## [Unreleased] — 2026-10-26 (marcas de evidencia en Hoy y Preparación; ADR-80, oleada 1)

**ES**

- Cada habilidad y cada dominio del examen enseñan su marca de evidencia: siete celdas, una por respuesta; un acierto la llena, un fallo la deja en anillo, y con la séptima aparece la banda.
- En Hoy, cuando toca repasar, ves qué habilidades vencen y desde cuándo, lo que ganas por acierto, si tu racha ya cuenta hoy y qué viene después.
- En Preparación, un mapa del examen: cada dominio ocupa su peso oficial, se rellena con tus respuestas y toma el color de su estado; un anillo dice cuántas respuestas faltan para que todos tengan banda.

**EN**

- Every skill and every exam domain shows its evidence mark: seven cells, one per answer; a correct one fills it, a miss leaves a ring, and the seventh brings the band.
- On Today, when reviews are due, you see which skills are due and since when, what you earn per correct answer, whether your streak already counts today and what comes next.
- On Readiness, an exam map: each domain takes its official weight, fills with your answers and takes the colour of its state; a ring says how many answers are left before every domain has a band.

## [Unreleased] — 2026-10-26 (tipografía más ordenada; ADR-79)

**ES**

- Los tamaños de letra siguen una sola escala en toda la app: nada por debajo de 11 px, y en el móvil el texto normal pasa de 14 a 15 px.
- El código dentro de un enunciado cabe mejor en pantallas pequeñas.

**EN**

- Font sizes follow a single scale across the app: nothing below 11 px, and on phones regular text goes from 14 to 15 px.
- Code inside a question fits better on small screens.

## [Unreleased] — 2026-10-26 (la app de las tiendas entra con email y no enlaza al pago de la web; ADR-77)

**ES**

- En la app de iPhone y Android se entra con email y contraseña. Google, GitHub y Apple siguen en la web.
- La app no muestra precios ni enlaces al pago de la web: los planes se compran en whetzy.com hasta que llegue la compra de la tienda.

**EN**

- In the iPhone and Android app you sign in with email and password. Google, GitHub and Apple stay on the web.
- The app shows no prices or links to the web checkout: plans are bought on whetzy.com until the store purchase arrives.

## [Unreleased] — 2026-10-26 (textos legales: ley griega, normas de la comunidad y marcas; ADR-76)

**ES**

- Términos: se rigen por la ley griega, sin quitarte la protección de consumidor de tu país; ya no remiten a la plataforma ODR de la UE, que cerró.
- Términos: normas de la comunidad (sin acoso, sin nombres ofensivos o de suplantación, sin spam) y qué hacemos con un reporte.
- Whetzy no está afiliada a AWS, Microsoft, CompTIA, Python Institute ni a otros titulares de marcas, ni emite sus certificaciones: lo dicen los Términos, el pie de la web y la pantalla de Preparación.
- Privacidad: qué hitos de tu cuenta medimos, qué guardamos de los reportes entre alumnos y cuánto dura.

**EN**

- Terms: governed by Greek law, without taking away your consumer protection at home; they no longer point to the EU ODR platform, which has closed.
- Terms: community rules (no harassment, no offensive or impersonating names, no spam) and what we do with a report.
- Whetzy is not affiliated with AWS, Microsoft, CompTIA, Python Institute or other trademark owners, and does not issue their certifications: the Terms, the website footer and the Readiness screen say so.
- Privacy: which account milestones we measure, what we keep from reports between learners and for how long.

## [Unreleased] — 2026-10-26 (App Store: botón de Apple según la HIG y moderación entre alumnos; ADR-74)

**ES**

- «Continuar con Apple» con el tamaño de letra que pide Apple; al pasar el ratón solo gana sombra.
- Liga y duelos: «⋯» en cada alumno para reportarlo (nombre inapropiado, acoso, spam u otro) o bloquearlo. Al bloquear desaparece de la pantalla al momento.
- Perfil: lista de usuarios bloqueados con desbloquear, y «Ayuda y contacto» con el correo de soporte.
- Un reto de duelo rechazado se explica en tu idioma.
- Panel del dueño: pestaña Reportes, con los abiertos y los resueltos; resolver pide un motivo y queda en el registro. Cada reporte avisa al dueño por correo.

**EN**

- "Continue with Apple" uses the type size Apple asks for; on hover it only gains a shadow.
- League and duels: "⋯" on every learner to report them (inappropriate name, harassment, spam or other) or block them. Blocking removes them from the screen at once.
- Profile: a list of blocked users with unblock, and "Help and contact" with the support address.
- A rejected duel challenge is explained in your language.
- Owner panel: a Reports tab with open and resolved reports; resolving asks for a reason and is logged. Every report emails the owner.

## [Unreleased] — 2026-10-26 (Hoy con una sola acción, ADR-75)

**ES**

- Hoy te dice una sola cosa que hacer: repasar lo que vence, practicar el dominio que más te acerca al aprobado, la siguiente lección o una sesión adaptativa.
- «Tu estado» va en una línea; el detalle (recuentos, barra de bandas y cada dominio o módulo con su acción) se abre con «Ver detalle».
- La racha y las misiones del día van en una tira; las misiones se despliegan y se abren solas cuando completas una.
- Los hitos de racha y la compra de comodines están ahora en Yo → Cartera. Los proyectos se abren desde su ruta.
- Hoy por dominios: cada dominio del examen o módulo con su banda y un «Practicar» que acota el quiz a él.

**EN**

- Today tells you one thing to do: review what is due, practise the domain that brings you closest to passing, the next lesson or an adaptive session.
- “Your status” fits on one line; the detail (counts, band bar and each domain or module with its action) opens with “Show detail”.
- Your streak and today's missions sit in one strip; missions expand, and open by themselves when you complete one.
- Streak milestones and buying streak freezes now live in Me → Wallet. Projects open from their track.
- Today by domain: each exam domain or module with its band and a “Practise” that scopes the quiz to it.

## [Unreleased] — 2026-10-25 (serie 47: toda la app en el formato «estilo Duo», ADR-72; panel del dueño rehecho)

**ES**

- Botones, opciones de respuesta, tarjetas y nodos en relieve que se hunden al pulsarlos.
- Ajustes desde el engranaje de la barra superior, también en el móvil: tema (sistema, oscuro o claro), idioma, efectos de 0 a 4, sonido y vibración.
- Hoy: las bandas de tu ruta, las misiones del día y los hitos de racha de 7 y 30 días con los créditos que da el servidor.
- Rutas: un camino por habilidad dentro de cada módulo, con su detalle (Lección, Practicar, Repasar). El currículo y el glosario siguen ahí.
- Practicar: un centro con los modos de práctica (adaptativa, repaso, simulacro si tu ruta es de certificación, duelo).
- Liga: zonas de ascenso y descenso, y un aviso cuando subes de liga. Las compras con créditos suenan.
- El nivel que ves es el mismo que calcula el servidor.
- Panel del dueño: diez pestañas con los datos reales del servidor; donde no hay dato dice «sin dato» en vez de un cero.

**EN**

- Buttons, answer options, cards and nodes have depth and press down when you tap them.
- Settings from the gear in the top bar, on mobile too: theme (system, dark or light), language, effects from 0 to 4, sound and vibration.
- Today: your track's bands, the day's missions and the 7- and 30-day streak milestones with the credits the server grants.
- Tracks: a path of skills inside each module, with its detail (Lesson, Practice, Review). The curriculum and glossary are still there.
- Practice: a hub with the practice modes (adaptive, review, mock exam if your track is a certification, duel).
- League: promotion and relegation zones, and a notice when you move up. Credit purchases make a sound.
- The level you see is the same one the server computes.
- Owner panel: ten tabs with the server's real data; where there is no data it says "No data" instead of a zero.

## [Unreleased] — 2026-10-25 (cifras de examen y del catálogo reales; empieza el formato «estilo Duo», ADR-72)

**ES**

- Simulacro y Examen de ruta: ya no enseñan cifras inventadas. Sin las del examen no pintan ninguna, y el Examen de ruta pide las suyas al servidor (por ejemplo, 50 preguntas · 75 minutos · se aprueba con 70 %).
- Marketplace: el resumen dice «35 rutas · 12.037 preguntas», en singular cuando toca, y sale de lo que devuelve el servidor.

**EN**

- Mock exam and track exam: they no longer show made-up figures. Without the exam's own they show none, and the track exam asks the server for its own (for example, 50 questions · 75 minutes · pass mark 70%).
- Marketplace: the summary reads "35 tracks · 12,037 questions", singular when it should be, and comes from what the server returns.

## [Unreleased] — 2026-10-24 (serie 34, cierre: un solo botón en toda la app y la landing móvil enseña el producto)

**ES**

- Todas las acciones de la app usan el mismo botón: Lección, Prueba de nivel, Playground, Proyectos, Quiz, Rutas, exámenes, Liga, Preparación, Hoy, Cartera, Checkout, Marketplace, Informe, Certificado, tutor, Legal, Blog y los avisos. Los botones que se quedan propios son piezas de la interfaz (opciones, pestañas, interruptores, filas, iconos de cerrar).
- Landing en el móvil: la vista previa de una pregunta de Whetzy sale en la primera pantalla, justo debajo de los botones.
- Todo lo que se toca mide al menos 44 px en toda la app («Volver» de Proyectos medía 33), y el foco con teclado se ve siempre.
- Playground: el editor ya no empuja la pantalla 16 px al cargar.
- `/_ui` enseña también la barra superior y la inferior.

**EN**

- Every action in the app uses the same button: Lesson, Placement, Playground, Projects, Quiz, Paths, exams, League, Readiness, Today, Wallet, Checkout, Marketplace, Report, Certificate, tutor, Legal, Blog and the notices. The buttons that stay custom are interface pieces (options, tabs, switches, rows, close icons).
- Landing on mobile: the preview of a Whetzy question shows on the first screen, right below the buttons.
- Everything you tap is at least 44 px across the app (Projects' «Back» was 33), and keyboard focus is always visible.
- Playground: the editor no longer pushes the screen 16 px down when it loads.
- `/_ui` also shows the top and bottom bars.

---

## [Unreleased] — 2026-10-24 (series 34 y 46: accesibilidad en cada ruta, esqueletos, cifras que cuentan)

**ES**

- axe en cada ruta y pantalla, en español e inglés y en tema oscuro y claro. Arreglado lo que encontró: el botón común quedaba sin nombre mientras cargaba (Entrar, Olvidé/Restablecer, Borrar cuenta), contrastes de Evidencia y del tema claro (insignia naranja, pestaña activa, «Reintentar»), y Restablecer, Verificar correo y el perfil público inexistente no tenían encabezado.
- El panel de administración, sin permiso, dice que es solo del dueño en vez de «no se han podido cargar los datos».
- Liga: ▲ y ▼ dicen «zona de ascenso» y «zona de descenso»; la barra inferior se nombra en el idioma de la app; las pestañas de entrada dicen cuál está activa.
- Perfil, Liga, Duelos y Cartera enseñan su esqueleto al cargar, sin saltos. La Cartera ya no pinta «0 créditos» si falla la red, y pedir el código de invitación dos veces a la vez ya no da error.
- Estadísticas: las cifras del resumen cuentan al llegar; Cartera: el saldo cuenta cuando cambia. Con movimiento reducido, nada.

**EN**

- axe on every route and screen, in Spanish and English and in dark and light. Fixed what it found: the shared button lost its name while loading (Sign in, Forgot/Reset, Delete account), contrast on Evidence and in the light theme (orange badge, active tab, «Retry»), and Reset password, Verify email and a missing public profile had no heading.
- The admin panel, without permission, says it is owner-only instead of «could not load the data».
- League: ▲ and ▼ read «promotion zone» and «relegation zone»; the bottom bar is named in the app language; the sign-in tabs say which one is active.
- Profile, League, Duels and Wallet show their skeleton while loading, with no layout shift. The Wallet no longer shows «0 credits» on a network error, and asking for the invite code twice at once no longer fails.
- Statistics: the summary figures count up when they arrive; Wallet: the balance counts when it changes. With reduced motion, none of it.

---

## [Unreleased] — 2026-10-23 (fallos de UI de la revisión completa, ADR-71)

**ES**

- Borrar cuenta funciona con verificación en dos pasos: pide el código antes de confirmar; los errores del servidor ya no salen crudos y al terminar hay un enlace de salida.
- Hoy no dice «Evidencia insuficiente» mientras carga ni si falla la red; Estadísticas, Perfil (insignias), Proyectos y Duelos distinguen un fallo de red de «no hay nada» y dejan reintentar.
- El modal no roba el foco al escribir, se llama como su título y retiene el Tab.
- Back-office: «Reintentar» recarga la pestaña y el MRR es del mes en curso (antes, 2026-09 fijo).
- Instructor tiene estilos propios; las tarjetas de proyecto se abren con teclado.
- ADR-60: la nota del umbral en Rutas va en palabras y la prueba de nivel ya no dibuja una barra con la theta del modelo; el «75 %» de la landing se queda atado a su constante.

**EN**

- Delete account works with two-step verification: it asks for the code before confirming; server errors are no longer shown raw, and there is a way out at the end.
- Today no longer says "Insufficient evidence" while loading or on a network failure; Stats, Profile (badges), Projects and Duels tell a network failure apart from "nothing here" and offer a retry.
- The modal keeps focus while typing, is named after its title and traps Tab.
- Back-office: "Try again" reloads the tab and MRR is for the current month (was hard-coded to 2026-09).
- Instructor has its own styles; project cards open with the keyboard.
- ADR-60: the mastery-threshold note in Tracks is in words and the placement test no longer draws a bar from the model's theta; the landing "75 %" stays, tied to its constant.

## [Unreleased] — 2026-10-22 (decisiones del dueño, ADR-70)

**ES**

- Edad mínima: 16 años (antes 13) en el alta, su error, los Términos, la Privacidad y el backend; guarda `test_edad_minima.py`.
- Precios: plan anual Pro 149,99 $ y Pro Max 199,99 $ («2 meses gratis»), todavía apagado en el piloto; LatAm −40 % por país en Paddle.
- ADR-61 confirmada (con la edad corregida), ADR-62 firmada (sigue la pausa de contenido), ADR-63 firmada por delegación.
- Cola humana: H.13 y H.48 cerradas; H.20, H.25, H.27, H.35 y H.54 decididas.

**EN**

- Minimum age: 16 (was 13) on sign-up, its error, the Terms, the Privacy policy and the backend; guarded by `test_edad_minima.py`.
- Pricing: annual Pro $149.99 and Pro Max $199.99 ("2 months free"), still off during the pilot; LatAm −40 % per country in Paddle.
- ADR-61 confirmed (with the corrected age), ADR-62 signed (the content pause stays), ADR-63 signed by delegation.
- Human queue: H.13 and H.48 closed; H.20, H.25, H.27, H.35 and H.54 decided.

## [Unreleased] — 2026-10-22 (cierre de filas y ledger)

**ES**

- Filas cerradas con evidencia: 42.2, 42.4, 42.5, 42.6, 42.9, 42.11, 42.12, 39.13, 28.0, 28.3, 46.4.
- 46.14: las pantallas usan el esqueleto `Loading`, sin «Cargando…» suelto; guarda que lo impide.
- 24.6: el informe de dominio no se compra con créditos en la app nativa.
- Ledger: series 44 y 45 (completas) pasan a `LEDGER_HISTORY` §B.

**EN**

- Rows closed with evidence: 42.2, 42.4, 42.5, 42.6, 42.9, 42.11, 42.12, 39.13, 28.0, 28.3, 46.4.
- 46.14: screens use the `Loading` skeleton, with no stray «Loading…»; a guard enforces it.
- 24.6: the domain report is not bought with credits in the native app.
- Ledger: series 44 and 45 (complete) moved to `LEDGER_HISTORY` §B.

## [Unreleased] — 2026-10-22 (PR unificado y decisiones delegadas)

**ES**

- **Inicio de sesión más seguro por dentro.** Los tokens de sesión y el acceso con Apple usan ahora PyJWT en lugar
  de una librería con un fallo conocido sin arreglo.
- **La oferta de pilotos para empresas** ya no promete un panel de equipo que todavía no existe.

---

**EN**

- **Safer sign-in under the hood.** Session tokens and Sign in with Apple now use PyJWT instead of a library with a
  known, unfixed flaw.
- **The company pilot offer** no longer promises a team dashboard that doesn't exist yet.

---

## [Unreleased] — 2026-10-21 (Google en producción, apps móviles y coherencia de la documentación)

**ES**

- **Entrar con Google** ya funciona en whetzy.com.
- **Las apps de Android e iOS** ya pueden llamar a la API: sus orígenes están aprobados en producción.
- **El correo de «ticket resuelto»** en español apuntaba a `soporte@whetzy.com`; ahora usa `support@whetzy.com`,
  como el resto de la app. Además, la prueba de idiomas cubre las 9 plantillas de correo y no solo 3.
- **Documentación al día con el código.** El dueño fija que todo PR va contra `master`.

---

**EN**

- **Sign in with Google** now works on whetzy.com.
- **The Android and iOS apps** can now reach the API: their origins are approved in production.
- **The Spanish "ticket resolved" email** pointed to `soporte@whetzy.com`; it now uses `support@whetzy.com`, like the
  rest of the app. The language-parity test now covers all 9 email templates, not just 3.
- **Docs brought in line with the code.** The owner sets that every PR targets `master`.

---

## [Unreleased] — 2026-10-20 (Serie 46: analítica de efectos y movimiento en toda la app)

**ES**

- **Plan de movimiento para las 33 pantallas** (ADR-68, `docs/PLAN_UI_AVANZADA.md` §7): qué se mueve en cada una, con
  qué dato y qué se queda quieto a propósito. También levanta el veto a la analítica: los efectos se medirán de forma
  anónima, sin usuario ni IP. Es solo documentación; el código va en sus PR.

---

**EN**

- **Motion plan for all 33 screens** (ADR-68, `docs/PLAN_UI_AVANZADA.md` §7): what moves on each one, driven by which
  data, and what stays still on purpose. It also lifts the analytics veto: effects will be measured anonymously, with
  no user or IP. Documentation only; the code comes in its own PRs.

---

## [Unreleased] — 2026-10-19 (Serie 46: decisiones del dueño D1–D4)

**ES**

- **Decisiones de la experiencia avanzada** (ADR-67, `docs/PLAN_UI_AVANZADA.md` §4): el piloto de widgets sale sin
  contenido nuevo; habrá mascota (SVG + Lottie), dibujada por un ilustrador y con la guía de diseño enmendada; el sonido viene encendido por
  defecto; y la app nativa vibrará con `@capacitor/haptics`. Es solo documentación; el código va en sus PR.

---

**EN**

- **Advanced-experience decisions** (ADR-67, `docs/PLAN_UI_AVANZADA.md` §4): the widget pilot ships without new
  content; there will be a mascot (SVG + Lottie), drawn by an illustrator, with the design guide amended; sound is on by default; and the
  native app will vibrate through `@capacitor/haptics`. Documentation only; the code comes in its own PRs.

---

## [Unreleased] — 2026-10-17 (Plan del flujo del alumno)

**ES**

- **Plan para dejar la app lista para probadores** (`docs/PLAN_FLUJO_ALUMNO.md`, ADR-65, serie 43): sesión en
  iPhone, registro, onboarding con prueba de nivel, ruta activa, lección primero, proyectos y playground. Es solo
  documentación; el código va en PR posteriores.

---

**EN**

- **Plan to make the app ready for testers** (`docs/PLAN_FLUJO_ALUMNO.md`, ADR-65, series 43): iPhone sessions,
  sign-up, onboarding with a placement test, active route, lesson first, projects and playground. Documentation
  only; the code comes in later PRs.

---

## [Unreleased] — 2026-10-16 (Sincronización total de la documentación)

**ES**

- **La documentación dice lo que hace el código.** Se contrastaron 1.532 afirmaciones de 115 documentos vivos. Las
  correcciones van en sitio, cada una revisada por un segundo agente:
  - créditos que ya no compran simulacros ni cursos (ADR-58);
  - el motor no lo decide un «bandit»: la skill sale del dominio y la pregunta del Elo;
  - forma de track 32 × 10 (ADR-54);
  - duelos por turnos, no en vivo;
  - cifras del catálogo, rutas de la API y límites de tasa al día.
- **Nueve guardas nuevas en `check_docs.py` ([15]-[23]):**
  - ADR citadas que no existen;
  - el molde viejo de track;
  - el precio de la certificación;
  - el «bandit»;
  - créditos;
  - duelos;
  - STATUS y CHANGELOG al día;
  - inventario completo;
  - evidencia de cada DONE.
- **Decisiones:** ADR-61 (decisiones del dueño del 2026-10-09, transcritas del #89) y ADR-62/63 como propuestas.
  119 preguntas para el dueño (H.58).
- **Sin cambios de producto ni de contenido.**

---

**EN**

- **The docs now say what the code does.** 1,532 claims from 115 live documents were checked. Corrections are in
  place, each reviewed by a second agent:
  - credits no longer buy mock exams or courses (ADR-58);
  - no "bandit" picks the question: the skill comes from mastery and the question from Elo;
  - 32 × 10 track shape (ADR-54);
  - turn-based, not live, duels;
  - current catalog figures, API routes and rate limits.
- **Nine new guards in `check_docs.py` ([15]-[23]):**
  - cited ADRs that don't exist;
  - the old track mould;
  - the certification price;
  - the "bandit";
  - credits;
  - duels;
  - STATUS and CHANGELOG up to date;
  - a complete inventory;
  - evidence for every DONE.
- **Decisions:** ADR-61 (owner decisions of 2026-10-09, transcribed from #89) and ADR-62/63 as proposals. 119
  questions for the owner (H.58).
- **No product or content changes.**

---

## [Unreleased] — 2026-10-01 (pago web, textos legales y ejercicios que ya no se aprueban solos)

**ES**

- **Ejercicios honestos**: 216 ejercicios daban «correcto» pulsando Ejecutar sin escribir nada y 13 no se podían acertar nunca. Los «¿qué imprime?» ahora se responden escribiendo la salida, con el código a la vista; los demás tienen un hueco de verdad.
- **El servidor corrige**: un ejercicio ejecutable cuenta como correcto solo si la salida del código coincide con la respuesta, y un ejercicio de escribir, solo si el texto coincide. Antes bastaba con que el navegador dijera «correcto».
- **Comprar Pro, Pro Max y la certificación en la web** (`/checkout`, con Paddle como comerciante registrado), con renuncia expresa al desistimiento antes de pagar y cancelación desde Perfil al final del periodo pagado.
- **Textos legales**: la política de privacidad dice quién trata tus datos (Railway, Cloudflare, Groq, Resend, Sentry y Paddle), que algunos están fuera del EEE, tu derecho a reclamar ante la autoridad, las cookies y la edad mínima. Nueva página `/refund`. Los Términos dicen Paddle en lugar de Stripe.

**EN**

- **Honest exercises**: 216 exercises returned "correct" when you pressed Run with nothing typed, and 13 could never be answered. "What does it print?" items are now answered by typing the output, with the code in view; the rest have a real blank.
- **The server grades**: an executable exercise counts as correct only if the code's output matches the answer, and a typed one only if the text matches. Before, the browser saying "correct" was enough.
- **Buy Pro, Pro Max and the certification on the web** (`/checkout`, with Paddle as Merchant of Record), with an explicit withdrawal waiver before paying and cancellation from Profile at the end of the paid period.
- **Legal texts**: the privacy policy now says who processes your data (Railway, Cloudflare, Groq, Resend, Sentry and Paddle), that some are outside the EEA, your right to complain to the authority, cookies and the minimum age. New `/refund` page. The Terms say Paddle instead of Stripe.

---

## [Unreleased] — 2026-09-30 (plan del catálogo por cobertura, ADR-53 — rama `claude/eloquent-davinci-47pbpf`)

**ES**

- **Nuevo plan del catálogo** (ADR-53): cada track se mide contra un suelo de 50 skills y 800 preguntas y contra el ideal de su temario de referencia, en lugar de «≥ 50 cursos por track». Las certificaciones se miden por sus objetivos oficiales y por un banco de simulacro reservado.
- **Informe de cobertura**: `python scripts/catalog_coverage.py` muestra, por track y por certificación, cuánto falta para el suelo y para el ideal; sus denominadores tienen fuente y fecha.
- **Los tracks planificados ya no reutilizan ids de certificaciones existentes** (MLOps, Solidity, videojuegos, IoT, Matemáticas y Soporte IT pasan a track51–56).
- **Fichas de tienda al día**: 35 tracks y 723 habilidades; los simulacros se describen por dominios oficiales.
- **Simulacros con el formato real del examen** (37.19): AWS AI Practitioner (AIF-C01) pasa a 65 preguntas y 90 minutos, y Machine Learning Engineer (MLA-C01) a 65 preguntas y 130 minutos, como los publica AWS. Azure Fundamentals y Azure Data Fundamentals figuran con 45 minutos.

**EN**

- **New catalogue plan** (ADR-53): each track is measured against a floor of 50 skills and 800 questions and against the ideal of its reference syllabus, instead of "≥ 50 courses per track". Certifications are measured by their official objectives and by a reserved mock-exam pool.
- **Coverage report**: `python scripts/catalog_coverage.py` shows, per track and per certification, how far each is from the floor and from the ideal; its denominators carry a source and a date.
- **Planned tracks no longer reuse the ids of existing certifications** (MLOps, Solidity, games, IoT, Maths and IT support move to track51–56).
- **Store listings updated**: 35 tracks and 723 skills; mock exams are described by official domains.
- **Mock exams in the real exam format** (37.19): AWS AI Practitioner (AIF-C01) moves to 65 questions and 90 minutes, and Machine Learning Engineer (MLA-C01) to 65 questions and 130 minutes, as AWS publishes them. Azure Fundamentals and Azure Data Fundamentals show 45 minutes.

---

## [Unreleased] — 2026-09-26 (noche tardía, control total — rama `claude/gallant-tesla-fnzy1g`, PR #34)

**ES**

- **Cupo diario del plan Free, apagado por defecto** (39.4, ADR-50a/51): 30 preguntas nuevas y 5 lecciones al día (UTC); el repaso espaciado, el placement y los exámenes no cuentan. Se enciende con `FREE_DAILY_QUOTA_ENABLED` cuando abra el cobro.
- **La insignia «Perfeccionista» ya se concede** (39.5): nunca se otorgaba, y en la décima respuesta perfecta llegaba tarde. Prueba de punta a punta con capturas de XP, racha, liga e insignia.
- **Pruebas e2e**: el registro de prueba no marcaba la casilla de «13 años o más» y dejaba rotos todos los recorridos que crean un usuario.
- **Inicio de sesión social**: sus pruebas exigen ahora la sesión en cookies HttpOnly y ningún token en la URL.
- **Lecciones al listón** en JavaScript (14), Ciencia de Datos (21), Azure (22), Google Cloud (23) y PCAP (41), con fuentes oficiales comprobadas.
- **Guarda de coletillas ampliada** a una tercera familia de relleno en las opciones.
- **Tracks 18-22 sin coletillas** (39.28): 18, 19, 20, 21 y 22 a cero, con revisión adversaria completa por módulo. Varias claves falsas encontradas y corregidas en su sitio: un comando de Docker que no existe, una pregunta de Gradle que se citaba a sí misma, una desventaja de PCA al revés y dos comandos de Bicep inventados.
- **El limitador de peticiones ya no falla en abierto** (39.35): si Redis no responde, limita en memoria en vez de dejar pasar todo — el login en producción no tenía límite.
- **Política de modelos actualizada** (ADR-52): el hilo de una sesión interactiva pasa a Sonnet 5.

**EN**

- **Free plan daily quota, off by default** (39.4, ADR-50a/51): 30 new questions and 5 lessons per UTC day; spaced review, placement and exams do not count. Turned on with `FREE_DAILY_QUOTA_ENABLED` once billing opens.
- **The "Perfectionist" badge is now awarded** (39.5): it was never granted, and on the tenth perfect answer it arrived late. End-to-end test with screenshots of XP, streak, league and badge.
- **E2E tests**: the test sign-up did not tick the "13 or older" box, which broke every journey that creates a user.
- **Social login**: its tests now require the session in HttpOnly cookies and no token in the URL.
- **Lessons brought up to the bar** in JavaScript (14), Data Science (21), Azure (22), Google Cloud (23) and PCAP (41), with official sources checked.
- **Filler-ending guard extended** to a third family of padding in answer options.
- **Tracks 18-22 free of filler endings** (39.28): 18, 19, 20, 21 and 22 at zero, each with a full adversarial review. Several false keys found and fixed in place: a non-existent Docker command, a Gradle question that quoted itself, a PCA disadvantage stated backwards, and two invented Bicep commands.
- **The rate limiter no longer fails open** (39.35): when Redis is unreachable it now limits in memory instead of letting every request through — production login had no limit.
- **Model policy updated** (ADR-52): an interactive session's main thread moves to Sonnet 5.

## [Unreleased] — 2026-09-26 (noche, control total)

**ES**

- **Producción recuperada** (#28): el backend no arrancaba desde `ec97405` por contenido fuera del esquema del loader; test nuevo `test_loader_schema.py`.
- **Deploy web recuperado** (#29 y siguientes): dependencias de dependabot revertidas (`@vitejs/plugin-react` 4.x, pyodide 0.26.2) y prerender compatible con Node 20.
- **Sentry activo** en el backend (ADR-50k).
- **Recuperar contraseña ya no finge**: sin proveedor de correo, la API responde 503 y la pantalla lo dice (H.30).
- **ADR-50**: aprobación en bloque del dueño (Free, anuncios, precios, analítica PostHog, staging, protección de `master`).
- **Conectores de Claude** documentados en `docs/CONECTORES.md`.
- **Track42: claves de verdadero/falso corregidas** (153) y 110 duplicadas reescritas; guarda `test_tf_consistency.py`.
- **1.404 explicaciones de plantilla sustituidas** por explicaciones reales (track41-46, track23); 0 huellas de generador en el banco vivo.
- **Distractores reales** en tracks 26, 28, 29 y 30 (sin coletillas de relleno; la correcta ya no es casi siempre la más larga).
- **Lecciones de 18, 19, 20 y 26-30** al listón (150-300 palabras por idioma, fuente real, código que imprime lo que dice); fallos de `tests/content` 792 → 440.
- **Guardas nuevas**: coletillas por track, casi-duplicados, huellas de generador, verdadero/falso coherente y datos personales en el contenido.
- **Herramientas de revisión de contenido** en `scripts/content_qa/`.

**EN**

- **Production restored** (#28): the backend failed to boot after `ec97405` because content did not match the loader schema; new `test_loader_schema.py`.
- **Web deploy restored** (#29 onward): dependabot majors reverted and the prerender made Node 20 safe.
- **Sentry live** on the backend (ADR-50k).
- **Password reset stops pretending**: with no email provider, the API answers 503 and the page says so (H.30).
- **ADR-50**: owner's blanket approval (Free tier, ads, pricing, PostHog analytics, staging, `master` protection).
- **Claude connectors** documented in `docs/CONECTORES.md`.
- **Track42 true/false answer keys fixed** (153) and 110 duplicates rewritten; new `test_tf_consistency.py` guard.
- **1,404 placeholder explanations replaced** with real ones (track41-46, track23); 0 generator traces left in the live bank.
- **Real distractors** in tracks 26, 28, 29 and 30 (no filler endings; the correct option is no longer usually the longest).
- **Lessons for tracks 18, 19, 20 and 26-30** meet the bar (150-300 words per language, real source, code prints what it claims); `tests/content` failures 792 → 440.
- **New guards**: per-track filler endings, near-duplicates, generator traces, consistent true/false keys and personal data in content.
- **Content review tools** in `scripts/content_qa/`.

---

## [Unreleased] — 2026-09-18 (sesión bc)

**ES**

- **Frontend desplegado a producción** (H.11 cerrado): `whetzy.com` sirve el build `8015fe4` vía `wrangler pages deploy --branch main`.
- **Documentación unificada**: estrategia v3 y runbook de backups a `docs/archive/`; ARCHITECTURE, README, RELEASE, ORCHESTRATOR y CLAUDE sincronizados; tabla de invariantes del ledger restaurada.
- **Política de fuentes** (ADR-11): solo gratuitas y legales; biblioteca por área en `CATALOGO_MAESTRO.md` §2.1.
- **Teardown §11**: Educative.io evaluado en vivo (≈ 51/100); Whetzy 44/100; qué falta para vender en web, App Store y Play Store.
- **Serie 19** abierta: social login (Sign in with Apple obligatorio — ADR-13), bootcamps, playground, biblioteca RAG de autoría, landing, assets, vídeo con Remotion.

**EN**

- **Frontend deployed to production** (H.11 closed): `whetzy.com` serves build `8015fe4` via `wrangler pages deploy --branch main`.
- **Docs unified**: v3 strategy and backup runbook moved to `docs/archive/`; ARCHITECTURE, README, RELEASE, ORCHESTRATOR and CLAUDE synced; ledger invariants table restored.
- **Sources policy** (ADR-11): free and legal only; per-area library in `CATALOGO_MAESTRO.md` §2.1.
- **Teardown §11**: Educative.io assessed live (≈ 51/100); Whetzy 44/100; what each sales channel (web, App Store, Play Store) still needs.
- **Serie 19** opened: social login (Sign in with Apple mandatory — ADR-13), bootcamps, playground, authoring RAG library, landing, store assets, Remotion video post-production.

---

## [1.2.0] — 2026-09-18

### Sesiones ay–bb

**ES**

- **Runtime JavaScript real**: sandbox Web Worker (Blob URL, sin eval en el hilo principal, console capturado, timeout via `terminate()`). Tipo `js_exec` añadido al banco; EXEC_FLOOR ratchet para track14.
- **Track14 Frontend JS** (stub): 12 preguntas bilingües (10 MCQ + 2 `js_exec`), 1 lección, 6 términos de glosario. Habilidades: variables, tipos de datos y alcance. Fuente: MDN Web Docs.
- **Track13 Ciberseguridad + track40**: 79 preguntas `fill_blank_exec` nuevas (Python stdlib: `hashlib`, `hmac`, `secrets`, `html`, `re`, `ipaddress`). Ambos tracks alcanzan ≥ 15 % ejecutable.
- **Blueprints certificaciones corregidos**: PCEP (4 dominios correctos), SAA-C03 (4 dominios sin duplicado), AIF-C01 (5 dominios). `test_certification_blueprints.py` 8 passed / 0 xfail.
- **Readiness por dominio**: `GET /exams/certification/{track_id}/readiness` — «listo / no listo» por dominio × peso oficial.
- **Niveles de curso**: cada módulo gana `level 1|2|3`; `TracksScreen` agrupa en Fundamentos/Intermedio/Avanzado.
- **Tildes en todo el catálogo**: 202 cadenas corregidas en `tracks.json`, preguntas, lecciones y glosario. Guard `test_spanish_accents.py` extendido a `tracks.json`.
- **Banco**: 5.715 preguntas / 15 tracks / 342 skills / 342 lecciones / 586 términos. Deploy automático verificado (H.16).

**EN**

- **Real JavaScript runtime**: Blob-URL Web Worker sandbox (no eval on main thread, console captured, timeout via `terminate()`). `js_exec` type added to bank; EXEC_FLOOR ratchet for track14.
- **Track14 Frontend JS** (stub): 12 bilingual questions (10 MCQ + 2 `js_exec`), 1 lesson, 6 glossary terms. Skills: variables, data types and scope. Source: MDN Web Docs.
- **Track13 Cybersecurity + track40**: 79 new `fill_blank_exec` questions (Python stdlib: `hashlib`, `hmac`, `secrets`, `html`, `re`, `ipaddress`). Both tracks reach ≥ 15% executable.
- **Certification blueprints fixed**: PCEP (4 correct domains), SAA-C03 (4 domains, no duplicate), AIF-C01 (5 domains). `test_certification_blueprints.py` 8 passed / 0 xfail.
- **Domain readiness**: `GET /exams/certification/{track_id}/readiness` — "ready / not ready" per domain × official weight.
- **Course levels**: each module gains `level 1|2|3`; `TracksScreen` groups under Fundamentals/Intermediate/Advanced.
- **Spanish accents across catalog**: 202 strings fixed in `tracks.json`, questions, lessons, and glossary. `test_spanish_accents.py` guard extended to `tracks.json`.
- **Bank**: 5,715 questions / 15 tracks / 342 skills / 342 lessons / 586 terms. Auto-deploy verified (H.16).

---

## [1.0.0] — 2026-09-15

### Primera versión pública

**ES — Lo que incluye esta versión**

- **Motor adaptativo**: BKT (Bayesian Knowledge Tracing) + FSRS para programar las repeticiones, Elo para la dificultad por pregunta, UCB1 para el bandido multi-brazo de selección de preguntas, y DKT (Deep Knowledge Tracing) con fallback automático.
- **Banco de contenido**: 4.512 preguntas bilingües (ES/EN) en 11 tracks — Python avanzado, arquitectura de software, IA/ML, AWS CLF-C02, SAA-C03, AIF-C01, PCEP, y más. Todas con fuente canónica y al menos el 15 % ejecutables en CPython o sqlite3.
- **Lecciones**: 281 lecciones (una por habilidad) con ejemplo ejecutable y salida verificada automáticamente en CI.
- **Glosario**: 443 términos bilingües con definición y fuente.
- **Ejecución en navegador**: Python (Pyodide/WASM) y SQL (sqlite3 vía WASM) corren localmente — sin servidor, sin latencia, sin pérdida de datos de aprendizaje durante la ejecución.
- **Certificaciones**: simulacros cronometrados de 65 preguntas para AWS CLF-C02, SAA-C03, AIF-C01 y PCEP.
- **Gamificación**: XP, ligas semanales, rachas, misiones, duelos 1v1.
- **Tutor IA**: explicaciones por Groq (qwen3.8-27b) con RAG BM25 sobre el contenido del track.
- **Accesibilidad**: WCAG 2.2 AA, axe 0 violaciones en todas las rutas, `prefers-reduced-motion` respetado.
- **Modo oscuro**: respeta `prefers-color-scheme`; toggle en ajustes.
- **Bilingüe nativo**: ES e IN escritos por separado, con guardia de paridad en CI.
- **Offline**: las respuestas se encolan en IndexedDB y se sincronizan al reconectar.
- **GDPR**: exportación de datos, borrado de cuenta, política de privacidad, sin terceros en el bundle.
- **Android** (Google Play — pendiente H.3): APK/AAB generado con Capacitor. Target API 35. Deep links `https://whetzy.com`.
- **iOS** (App Store — pendiente H.2 + H.14): proyecto Capacitor preparado. PrivacyInfo.xcprivacy incluido. Requiere macOS para compilar.

---

**EN — What this version includes**

- **Adaptive engine**: BKT + FSRS for spaced repetition, Elo for per-question difficulty, UCB1 multi-armed bandit for question selection, and DKT (Deep Knowledge Tracing) with automatic fallback.
- **Content bank**: 4,512 bilingual (ES/EN) questions across 11 tracks — advanced Python, software architecture, AI/ML, AWS CLF-C02, SAA-C03, AIF-C01, PCEP, and more. All with canonical sources and at least 15% runnable in CPython or sqlite3.
- **Lessons**: 281 lessons (one per skill) with runnable examples whose output is verified automatically in CI.
- **Glossary**: 443 bilingual terms with definition and source.
- **In-browser execution**: Python (Pyodide/WASM) and SQL (sqlite3 via WASM) run locally — no server, no latency, no learning data loss during execution.
- **Certifications**: timed 65-question mock exams for AWS CLF-C02, SAA-C03, AIF-C01, and PCEP.
- **Gamification**: XP, weekly leagues, streaks, missions, 1v1 duels.
- **AI tutor**: explanations via Groq (qwen3.8-27b) with BM25 RAG over the track's content.
- **Accessibility**: WCAG 2.2 AA, axe 0 violations on all routes, `prefers-reduced-motion` respected.
- **Dark mode**: respects `prefers-color-scheme`; toggle in settings.
- **Natively bilingual**: ES and EN written separately, with CI parity guard.
- **Offline**: answers queued in IndexedDB and synced on reconnect.
- **GDPR**: data export, account deletion, privacy policy, no third parties in the bundle.
- **Android** (Google Play — pending H.3): APK/AAB built with Capacitor. Target API 35. Deep links `https://whetzy.com`.
- **iOS** (App Store — pending H.2 + H.14): Capacitor project prepared. PrivacyInfo.xcprivacy included. Requires macOS to build.

---

## Versiones futuras / Future versions

- **1.3.0**: social login (GitHub + Google web; Sign in with Apple tras H.2), bootcamps, playground libre, TTFQ medido en prod (Serie 19 / 11.6).
- **1.4.0**: Linux, Algoritmos y Redes (18.4, con Erickson y Peterson/Davie CC BY), certificaciones P1 (18.5).
- **2.0.0**: proyectos multi-paso con tests en runtime (18.8), vídeos Manim + Remotion (19.10), resto del catálogo de 27 tracks.


**Integración #481 — 2026-11-28:** se preservaron 46 artefactos de QA del piloto Sonnet v2 como evidencia NO-GO; se incorporaron los gates de integración, compatibilidad Windows, pruebas deterministas de XP y correcciones de seguridad para refresh legacy y expiración de entitlements. Las dependencias de #489 ya eran más recientes que las de #481. El reporte de pruebas de #481 no se atribuye al HEAD integrador.


### 2026-11-29 — remediación de confianza y rescate selectivo de PRs cerradas

- **#407:** accesibilidad de inputs de respuesta y foco visible en el buscador de Rutas; se elimina el claim “sin límite/unlimited” del plan Free sin cambiar sus derechos.
- **#410 / ADR-98:** el tamaño del banco deja de ser un claim público para Free/anónimos; `total_questions` nullable en la API; el API conserva la cantidad y duración del examen para el flujo del simulacro; no se muestran como cifras en las listas del catálogo Free.
- **#408/#409:** precios de compra como Decimal, índice parcial del ledger y revocación auditable de compras con protección frente a webhook repetido tras reembolso.
- Integridad de progreso en proyectos, duelos, preferencias push, estados públicos de verificación, tutor contextual, transparencia de Evidence/Status y primera adaptación de misiones.

Todo está en la rama #489 y pendiente de ejecución de suites, migraciones y revisión final. No equivale a aceptación ni release.

## [Unreleased] — 2026-11-29 (deadlines por superficie y baja Push segura)

**ES**
- Se extienden los budgets HTTP a flags de experimentos, Web Push, newsletter, analítica de campaña y health status; la lectura JSON también está bajo deadline.
- Newsletter diferencia un timeout con resultado incierto y evita sugerir un reenvío a ciegas.
- Perfil confirma la baja de Push antes de apagar la preferencia; un DELETE no confirmado conserva el estado y permite reintentar.
- Se añaden pruebas para flags/health/newsletter/push y el orden de baja en Perfil; escritas, no ejecutadas.

**EN**
- Added bounded deadlines to experiment flags, Web Push, newsletter, campaign analytics and health status; response-body parsing is included.
- Newsletter distinguishes an uncertain timeout from a confirmed registration and avoids a blind resend.
- Profile confirms Push unsubscription before disabling the preference; an unconfirmed DELETE preserves the previous state for retry.
- Added timeout and ordering regression tests; written, not executed.

### Actualización de validación — estabilidad frontend y worker (2026-11-29)

- El cliente API y rutas no estándar de flags/push/newsletter/telemetría/health tienen deadlines explícitos y manejo de resultado incierto/cancelación.
- Perfil confirma la baja de Push antes de guardar la preferencia apagada; las operaciones de navegador que no aceptan AbortSignal tienen cleanup de suscripciones tardías.
- Worker opera con lote de uno; cancela de forma fail-closed y distingue claim cancelado de handler interrumpido; no hay retry automático de outcome_unknown.
- Se añadieron tests de regresión; están escritos, no ejecutados por el bloqueo de GitHub Actions sin steps.
- CI exacto del corte: run 46272384695, cuatro jobs sin steps.


---
## [Unreleased] — 2026-11-30 (aprobación del alcance World-Class Whetzy, ADR-101)

**ES**
- Se aprueba como alcance estratégico de roadmap D01–D15, Whetzy Cognitive Engine (7 motores; C0–C10), expansiones de producto y nueve dimensiones nuevas de assurance.
- Se integra el inventario en las doce oleadas W0–W11 sin crear series paralelas ni alterar estados del ledger.
- Se documentan límites explícitos: aprobación de alcance no equivale a implementación, nuevas dependencias, cambios comerciales, producción, merge o deploy.

**EN**
- Approved D01–D15, Whetzy Cognitive Engine, product expansions and nine new assurance dimensions as strategic roadmap scope.
- Integrated the scope into existing W0–W11 waves without creating parallel workstreams or changing ledger states.
- Scope approval does not authorize implementation, new dependencies, commercial changes, production changes, merge or deployment.
