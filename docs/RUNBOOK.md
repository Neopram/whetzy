> **Client IP / rate-limit identity — 2026-11-30:** The production API `api.whetzy.com` is a Railway CNAME configured DNS-only in Cloudflare (see §C below). Resolve client identity from Railway's overwritten `X-Real-IP` header; do not parse `X-Forwarded-For` hop counts. Missing/malformed `X-Real-IP` falls back to the immediate socket peer, never to the forwarded chain. Railway documents that its public edge overwrites `X-Real-IP` and recommends it for rate limiting; private-network requests bypass that edge, so this header is not an authentication mechanism. See [Railway ingress guidance](https://station.railway.com/questions/express-trust-proxy-1-can-railway-ingress-prevent-x-forwarded-for-spoofing) and the [Railway networking documentation](https://docs.railway.com/networking/edge-networking).

Current Alembic HEAD: `20261130_admin_failure_audit` (94 migrations; source graph expectation updated in the current PR head, but the graph test and PostgreSQL migration cycle have not executed; deployed PostgreSQL state remains unverified).
Observed recent chain: `20261128_shared_controls` → `20261128_glossary_skill_id` → `20261129_cert_price_numeric` → `20261129_credit_ledger_lot_idx` → `20261129_cert_purchase_revoked` → `20261130_exam_question_snapshots` → `20261130_session_delivery_snapshots` → `20261130_engine_transition_snapshots` → `20261130_test_out_engine_ledger` → `20261130_bkt_parameter_provenance` → `20261130_learning_assistance_events` → `20261130_admin_action_log_context` → `20261130_job_claim_token` → `20261130_provider_event_log` → `20261130_admin_failure_audit`.
The expected head is a source-level expectation only. Do not treat it as runtime validation: CI still has no executed job steps, PostgreSQL `alembic_version` remains unknown, and no migration has been applied.
The #408/#409 changes were selectively rescued from closed, unmerged PRs and rebased onto #489. The 89-revision static audit described in older entries is a historical checkpoint, not the current inventory. The current #489 source inventory has 94 Alembic revision files and the expected source head is `20261130_admin_failure_audit` (after `20261130_provider_event_log`, itself after `20261130_job_claim_token`). The graph AST and Alembic ScriptDirectory expectations were corrected in the branch, but are not executed. The deployed PostgreSQL `alembic_version` and runtime upgrade/downgrade remain unverified. Before release: fresh upgrade, protected downgrade/re-upgrade and PostgreSQL validation.

Historical chain below remains a snapshot of the earlier `20261113_questions_is_active` cut:
which chains after `20261012_question_elo_updates` (59), then `20261012_paddle_events` (58), which chains
after `20261010_tutor_tokens`, which chains after `20261010_oauth_pkce` (#177: both were
born from the same parent and their merges left two heads, which took production down on
2026-10-11); before that, `20261004_current_question_id` (#127, renamed from
`20261004_study_session_current_question` by the #165 hotfix — the original
39-char id overflowed `alembic_version`'s `varchar(32)` and crashed
production; 55 migrations, from 2026-10-10); before that this line said
`20261004_tracks_is_active`, 54 migrations, from 2026-10-04)

Always recompute — never trust this line:

```bash
cd backend && alembic heads     # must print exactly ONE head
```

**First deploy to a DB with no alembic_version:** `start.sh` calls `scripts/boot_tasks.sh`, which runs `alembic upgrade head` (fatal on failure). There is no `alembic stamp` step; a pre-existing schema without `alembic_version` must be stamped by hand before the first deploy.

## Local DB (Docker)

```bash
docker compose up -d          # start postgres at :5433
docker compose down           # stop (data persists in volume)
docker compose down -v        # stop + wipe data
```

Connection: `postgresql+asyncpg://neurium:neurium_dev@localhost:5433/neurium`

## Run tests

```bash
cd backend
# Windows:
$env:COVERAGE_FILE = "C:\Temp\.coverage_whetzy"
python -m pytest tests/ --tb=short

# Linux/Mac:
COVERAGE_FILE=/tmp/.coverage_whetzy python -m pytest tests/ --tb=short
```

No external services needed. 1966+ tests against SQLite in-memory (Alembic migrations are Postgres-only; tests use `Base.metadata.create_all` on SQLite).

## Load question bank (dev)

```bash
cd backend
python -m app.services.content_loader   # loads questions from content/questions/**/*.json
```

This is the same command `start.sh` runs at every deploy. It is idempotent — safe
to run multiple times. In prod, a new deploy automatically re-runs it.
To see how many questions loaded: check the log line `questions loaded`.

## Environment variables (production checklist)

```bash
SECRET_KEY=<random 64 char hex>
DATABASE_URL=postgresql+asyncpg://<user>:<pass>@<host>/<db>
GROQ_API_KEY=<groq key>
ENVIRONMENT=production
DEBUG=false
RESEND_API_KEY=<key>         # basta esta para que el correo salga
EMAIL_FROM_ADDRESS=noreply@whetzy.com
EMAIL_REPLY_TO=support@whetzy.com   # por defecto; las respuestas van aquí (noreply@ no tiene regla: se descarta)
FRONTEND_BASE_URL=https://whetzy.com
OWNER_EMAIL=<tu email>        # cuenta de dueño (rol owner); ver «Cuenta de dueño»
OWNER_PASSWORD=<≥ 12 caracteres, solo aquí>
# Pago web con Paddle (H.29). Ver docs/legal/README.md para lo publicado.
PADDLE_ENVIRONMENT=production          # o sandbox
PADDLE_API_KEY=<pdl_live_apikey_…>     # cancelar suscripciones (perfil y borrado de cuenta)
PADDLE_WEBHOOK_SECRET=<pdl_ntfset_…>   # el del destino https://<api>/api/v1/webhooks/paddle
PADDLE_CLIENT_TOKEN=<live_…>           # público: lo usa Paddle.js en /checkout
PADDLE_PRICE_PLUS=<pri_…>              # Pro 14,99 $/mes
PADDLE_PRICE_PRO=<pri_…>               # Pro Max 19,99 $/mes
PADDLE_PRICE_CERTIFICATION=<pri_…>     # certificación 39,99 $, pago único
# EMAIL_PROVIDER=auto        # por defecto; solo para forzar smtp|resend|log
# SMTP_USER=... SMTP_PASSWORD=...   # alternativa a Resend (hacen falta las dos)
# Correos de marketing programados: ambos apagados por defecto (39.13, 26.10); solo los enciende el dueño
# REACTIVATION_EMAILS_ENABLED=false   # código de 200 créditos a quien lleva ≥ 14 días sin estudiar
# NEWSLETTER_MONTHLY_ENABLED=false    # newsletter mensual a suscritos confirmados (doble opt-in) y sin baja
```

`EMAIL_OUTBOX_DIR` **no se pone en producción**: es el buzón de prueba del e2e (45.4). Con el proveedor `log`, cada
correo se guarda como JSON en esa carpeta para que `e2e/correoAlta.spec.ts` lea el enlace de verificación
(`playwright.config.ts` la pasa al backend; por defecto `<tmp>/whetzy-e2e-outbox`, o `E2E_OUTBOX_DIR`). Con
`ENVIRONMENT=production` no escribe aunque esté puesta.

### Cuenta de dueño (acceso a `/admin`)

`scripts/start.sh` corre `python -m app.services.bootstrap_owner` en cada arranque.
Con `OWNER_EMAIL` y `OWNER_PASSWORD` en las variables de Railway crea esa cuenta, o
la actualiza: rol `owner`, email verificado y **esa** contraseña. Cambiar la variable
y redesplegar cambia la contraseña. Con las dos vacías no hace nada; con una sola, el
arranque falla a propósito. El log dice `[owner] created|updated|unchanged: <email>`,
nunca la contraseña.

Historia (2026-09-24): hasta entonces la cuenta `admin@whetzy.com` la insertaba la
migración `20260922_setup_admin` con un hash **versionado en el repo** y rol
`superuser`, que `/admin` rechaza con 403. `20260924_owner_role` pasa ese rol a
`owner` y anula el hash filtrado (queda sin contraseña hasta que `OWNER_*` la fije).

### Qué hace el arranque, y por qué falla en vez de seguir

`alembic upgrade head` → `content_loader` → `bootstrap_owner` son **fatales**; el seed
de gamificación no. Entre el 2026-09-22 y el 2026-09-24 el script seguía adelante
aunque todo fallara y `content_loader` ni se ejecutaba: producción arrancó con los 18
tracks vacíos («Track not found») y `/health` decía 200. Probado en local contra
Postgres 16: base vacía → 18 tracks, 6.305 preguntas y 622 términos en ~10 s;
`CONTENT_DIR` roto → `exit 1` y gunicorn no arranca.

Gunicorn arranca con `--no-control-socket` (2026-10-02). Desde gunicorn 25.1 abre un socket de
control en `$HOME/.gunicorn/` y el usuario `app` del Dockerfile (`adduser --system`) tiene
`HOME=/nonexistent`: cada arranque escribía `Control server error: [Errno 13] Permission denied:
'/nonexistent'`. Reproducido con gunicorn 26.2.0 y un usuario de sistema igual; con la opción, la
línea desaparece. Nadie usa `gunicornc` en el contenedor.

### Correo: la variable que no se puede olvidar (H.30)

Sin proveedor, la verificación de cuenta y el reset de contraseña **se escriben
en el log del contenedor y se pierden**, mientras la pantalla dice que el enlace
se ha enviado. Quien olvide su contraseña pierde la cuenta. Estuvo así en
producción hasta el 2026-09-20.

El proveedor se deduce de las credenciales: **basta `RESEND_API_KEY`**. No hace
falta tocar `EMAIL_PROVIDER` (antes sí, y acertar solo una de las dos no servía
de nada, en silencio).

1. Crear cuenta en [resend.com](https://resend.com) — capa gratis: 3.000
   correos/mes, 100/día. Suficiente para la beta.
2. Verificar el dominio `whetzy.com` (añadir los registros DNS que indica, en
   Cloudflare). **Mientras no esté verificado**, Resend solo deja enviar desde
   `onboarding@resend.dev`: poner `EMAIL_FROM_ADDRESS=onboarding@resend.dev`
   temporalmente.
3. En Railway → Variables: `RESEND_API_KEY=re_...`. El contenedor se reinicia.
4. **Comprobarlo, no suponerlo:**

```bash
TOKEN=<token Owner con sesión viva y sid>
API=https://api.whetzy.com/api/v1
curl -s -H "Authorization: Bearer $TOKEN" $API/admin/email/status

# SOLO en entorno aislado autorizado: este POST envía un correo real.
# Conserva la misma UUIDv4 si pierdes la respuesta o necesitas reconciliar.
KEY=$(python -c 'import uuid; print(uuid.uuid4())')
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Idempotency-Key: $KEY" "$API/admin/email/test"

# Consulta read-only; no vuelve a enviar el correo.
curl -s -H "Authorization: Bearer $TOKEN" "$API/admin/actions/email_test/status?idempotency_key=$KEY"
```

`status` debe decir `"configured": true`. `test` envía un correo real a la
dirección del owner y exige una sesión Owner viva (`sid`) más `Idempotency-Key`
UUIDv4. Un rechazo explícito de Resend (400/401/403/404/413/415/422/429) o una
respuesta SMTP negativa conocida queda `failed`; la misma clave devuelve
`action_previously_failed` y no reenvía. Resend 408/409/425, otros estados no
clasificados, 5xx, timeouts y desconexiones quedan `pending`; la misma clave
devuelve `action_outcome_unknown`. El estado ambiguo nunca se reenvía
automáticamente. Consulta el endpoint read-only con la misma clave y no pruebes
esta ruta contra producción para validar esta PR. En los logs de arranque:
`Email: proveedor resend, remitente ...`, o `email_not_configured` si falta.

## Pendiente de firma del dueño (preparado el 2026-10-02, SIN aplicar)

Borradores de S5 (fase 0; numeración del issue #89). Nada de esta sección está decidido ni aplicado: lo firma y
lo aplica el dueño (ADR-45). Los nombres de menús de GitHub y Cloudflare son de memoria salvo
donde se cita la documentación; confírmalos en pantalla.

### A. Protección de `master` (ledger 30.2, H.16)

GitHub → repo `Neopram/whetzy` → **Settings → Rules → Rulesets → New ruleset → New branch
ruleset**:

1. Nombre `master`; **Enforcement status: Active**.
2. **Bypass list: vacía** (sin excepción para el admin; con un bypass, un commit desde la UI web
   vuelve a saltarse la puerta, que es exactamente el incidente de 30.2).
3. **Target branches → Add target → Include default branch**.
4. Reglas: **Restrict deletions**; **Block force pushes**; **Require a pull request before
   merging** con *Required approvals = 0* (el dueño es quien fusiona: si exige 1 aprobación y el
   PR sale de su cuenta, no puede aprobarse a sí mismo); **Require status checks to pass** →
   añadir **`Cloudflare Pages`** (nombre exacto del check en los PRs #87 y #88, consultado el
   2026-10-02). No añadas `backend`/`frontend`/`e2e`/`android` mientras Actions no tenga runner
   (H.13): mueren en 2-3 s y bloquearían todo PR.
5. Prueba que pide 30.2: desde un clon, `git push origin HEAD:master` con cualquier commit debe
   ser **rechazado** por la regla. Pega la salida en el PR B de S5 para cerrar 30.2.

Efecto: los commits desde la UI web de GitHub a `master` (los seis de 30.2) dejan de ser
posibles; los bots de Railway y Dependabot siguen abriendo PRs, que pasan por el mismo check.

### B. Runner propio para Actions (H.13) — propuesta, con su riesgo

Opciones:

| | Qué | Coste | Riesgo |
|---|---|---|---|
| 1 | Pagar/ajustar la facturación de Actions (GitHub → Billing) | el del plan | ninguno nuevo |
| 2 | Runner *self-hosted* en una VM efímera (una por job) | VM | bajo si la VM se destruye tras cada job |
| 3 | Runner *self-hosted* en el PC del dueño | 0 € | **alto** |

El riesgo de 2 y 3 es el mismo mecanismo: un runner propio ejecuta el código del PR. Un PR de
Dependabot cambia `package-lock.json` o `requirements.txt`, y `npm ci` / `pip install` ejecutan
los scripts de instalación del paquete nuevo **en la máquina del runner**: una dependencia
comprometida (supply chain) correría con los permisos del usuario del runner, con acceso a lo que
haya en esa máquina (claves, sesiones del navegador, `wrangler login`). El repo es privado
(consultado el 2026-10-02), lo que excluye PRs de forks de desconocidos, no PRs de bots.

**Recomendación: 1; si no, 2** con `runs-on: [self-hosted, ephemeral]`, sin secretos de
producción en el runner y con los jobs de PRs de Dependabot fuera del runner propio
(`if: github.actor != 'dependabot[bot]'`). **Nunca 3.** La puerta local (`.githooks/pre-push` +
`scripts/ci_local.sh`) sigue siendo la que vale mientras tanto.

### C. Reglas de Cloudflare para 22.5

Hecho que cambia la tarea (comprobado el 2026-10-02 con `curl -D -`): `whetzy.com` responde con
`server: cloudflare`, pero la API responde desde `api-production-9751.up.railway.app` con
`server: railway-hikari`, y `frontend/.env.production` apuntaba ahí. (2026-10-17: la API pasó a
`api.whetzy.com`, #228; es un CNAME sin proxy y responde `server: railway-hikari`, así que lo que
sigue vale igual.) **Ninguna regla WAF de la zona
`whetzy.com` ve una sola petición a `/auth/*` ni a `/tutor/*`.** Y el plan Free trae **una** regla
de rate limiting, con periodo y bloqueo de 10 s
([doc](https://developers.cloudflare.com/waf/rate-limiting-rules/), consultada el 2026-10-02);
Super Bot Fight Mode es de Pro en adelante
([doc](https://developers.cloudflare.com/bots/get-started/super-bot-fight-mode/)). Lo que
`docs/cloudflare-config.md` lista (4 reglas de rate limiting, Super Bot Fight Mode) no cabe en Free.

Opciones:

1. **API detrás de Cloudflare** — dominio propio `api.whetzy.com` en Railway con el DNS en
   *proxied*; `VITE_API_URL` y CORS pasan a ese origen (2026-10-17: el dominio y `VITE_API_URL` ya
   están, #228, pero el CNAME sigue *DNS only*: falta solo poner el proxy). Entonces, en Free: **Bot Fight Mode** on;
   la regla única de rate limiting como
   `(http.host eq "api.whetzy.com" and starts_with(http.request.uri.path, "/api/v1/auth/") and http.request.method eq "POST")`,
   característica IP, 5 peticiones / 10 s, acción Block 10 s; cache rule para `GET` públicos
   (`/api/v1/glossary/*`, `/api/v1/tracks`) solo si el backend devuelve `Cache-Control` público.
   Efecto extra: la API pasa a ser *same-site* con `whetzy.com`, lo que quita la cookie de
   terceros que dejó pendiente 30.9 (Safari/ITP). Coste 0 €; cambia CORS, cookies y la variable
   del bundle: va en su propio PR con `check-deployed` PASS.
2. **Dejar la API en `railway.app`** y confiar en el limitador del backend (`backend/app/core/
   rate_limiter.py`, Redis con respaldo en memoria). Coste 0 €, nada que mover; Cloudflare solo
   protege el estático.
3. **Plan Pro de Cloudflare** — más reglas y Super Bot Fight Mode; tiene coste mensual y sigue
   necesitando la opción 1 para ver la API.

**Recomendación: 1.** Es la única con la que 22.5 protege algo, y además cierra lo de Safari de 30.9.

### D. Enmienda a ADR-52 (uso de modelos por papel)

**Firmada como ADR-59 (2026-10-03):** escribe Sonnet 5 desde la fuente, por `Workflow`, en
paralelo al piloto con alumnos. El resto de ADR-52 sigue igual.

## Sesión en iPhone/Safari: `api.whetzy.com` (ADR-65 D1; H.59 hecha, queda H.61)

**Por qué.** Hasta el 2026-10-17 la API respondía solo en `api-production-9751.up.railway.app`, otro dominio
que `whetzy.com`. Safari (ITP) trata sus cookies como de terceros y no las manda: tras registrarse,
`GET /auth/me` daba 401 y la app volvía a la portada.

**Puente que ya trae el código (43.1).** Tras el login, el frontend prueba `/auth/me` solo con la cookie. Si da 401,
guarda los dos tokens en `sessionStorage` y los manda como `Authorization: Bearer`; el refresh va en el cuerpo
(`frontend/src/services/api.ts`). La sesión dura lo que la pestaña. Lo vigilan `e2e/sesion-entre-sitios.spec.ts` (proyecto `entre-sitios`: API en
`127.0.0.1:8000`, frontend en `localhost:5198`, Chromium bloqueando cookies de terceros),
`e2e/sesion-sin-cookies.spec.ts` y `src/test/api.puenteSesion.test.ts`. Con un Chromium propio:
`PW_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium npx playwright test e2e/sesion-entre-sitios.spec.ts`. Mientras la cookie no sea de `.whetzy.com` (H.61), Safari sigue entrando por
aquí.

Dos límites de ese e2e (verificador §7, 2026-10-17):
- **CORS de :5198.** El origen solo entra por la env del `webServer` de `playwright.config.ts`. Con
  `E2E_BASE_URL`, o con un backend ya levantado en :8000 (`reuseExistingServer`), hay que arrancarlo con
  `BACKEND_CORS_ORIGINS='["http://localhost:5199","http://127.0.0.1:5199","http://localhost:5198","http://localhost:5173","http://127.0.0.1:5173"]'`.
  Si no, el preflight de `/auth/register` da 400 y el registro se queda en el formulario.
- **Lo que no prueba.** En local las cookies salen `SameSite=Lax` (`backend/app/core/cookies.py`), así que
  ya no viajan de `localhost:5198` a `127.0.0.1:8000` aunque Chromium no las bloquee. El e2e prueba que, sin
  cookie, el puente entra. No prueba los atributos de producción (`SameSite=None; Secure`) frente a la ITP
  de Safari: eso es el recorrido a mano desde un iPhone de §6.

**Arreglo definitivo:**
1. ~~Railway: dominio propio `api.whetzy.com`; Cloudflare: `CNAME api` en «DNS only»; `VITE_API_URL`~~ — hecho por
   el dueño el 2026-10-17 (#228). Comprobado ese día: `/health` 200 y CNAME a `n8r3nbqo.up.railway.app` sin proxy.
2. **H.61, solo después del deploy de #228** (antes rompería el login de todos): en Railway, servicio `api`,
   `COOKIE_DOMAIN=.whetzy.com` (`core/cookies.py` vuelve a `SameSite=Lax`, primera parte), y según #228
   `API_PUBLIC_BASE_URL` y `OAUTH_REDIRECT_BASE_URL` = `https://api.whetzy.com`. `BACKEND_CORS_ORIGINS` debe
   seguir incluyendo `https://whetzy.com`.
3. **Comprobar.**
   - Tras el deploy, `node scripts/check-deployed.mjs` (desde `frontend/`) en PASS.
   - En un iPhone: registro → Hoy sin volver a la portada, y `sessionStorage` sin `whetzy_session_bridge`
     (la cookie ya llega; el puente no se activa).
   - En Railway, `POST /auth/register` 201 seguido de `GET /auth/me` 200.

## App Android de depuración (D.1, 2026-10-20)

Un APK de depuración se instala en cualquier Android **sin cuenta de desarrollador** y sin Play Console
(H.3). No es la versión de tienda: va firmado con la clave de depuración, así que para pasar luego a la
de tienda hay que desinstalarlo antes (mismo `app.whetzy`, otra firma).

**Antes de nada, en producción (lo hace el dueño, Railway → servicio `api` → Variables).** La app nativa
llama a la API desde `https://app.whetzy.com` (Android) y `capacitor://app.whetzy.com` (iOS), no desde
`localhost` (`frontend/capacitor.config.ts`, `server.hostname`; producción descarta los orígenes loopback,
22.2). Si `BACKEND_CORS_ORIGINS` está definida en Railway, debe incluir esos dos además de los de la web;
si no está, ya vienen en el valor por defecto de `config.py`. Comprobación, desde cualquier máquina:

    curl -s -o /dev/null -w '%{http_code}\n' -X OPTIONS https://api.whetzy.com/api/v1/auth/login \
      -H 'Origin: https://app.whetzy.com' -H 'Access-Control-Request-Method: POST'

Tiene que dar `200`. El 2026-10-20 (antes de este cambio) daba `400` también para `https://localhost` y
`capacitor://localhost`: con el APK tal cual, el login fallaba en el preflight.

**Hecho el 2026-10-21.** El dueño puso en Railway
`BACKEND_CORS_ORIGINS=["https://whetzy.com","https://www.whetzy.com","https://whetzy.pages.dev","https://app.whetzy.com","capacitor://app.whetzy.com"]`
(deploy `cfc02a67`, SUCCESS). Preflight comprobado ese día contra producción:
- `https://app.whetzy.com` → 200;
- `capacitor://app.whetzy.com` → 200;
- `https://whetzy.com` → 200;
- un origen ajeno (`https://evil.example.com`) → 400.

Un origen nuevo se añade a esa lista; borrar la variable volvería al valor por defecto de `config.py`.

**Construirlo en local** (medido el 2026-10-20 en Linux; JDK 21 y Gradle del wrapper, 8.11.1):

1. SDK de Android **fuera del proyecto** (no entra en git): descargar `commandlinetools-linux-*_latest.zip`
   de <https://dl.google.com/android/repository/repository2-3.xml>, descomprimir en
   `$ANDROID_HOME/cmdline-tools/latest` y
   `sdkmanager --sdk_root=$ANDROID_HOME "platform-tools" "platforms;android-36" "build-tools;36.0.0"`
   (≈ 450 MB; `compileSdk`/`targetSdk` 36 en `frontend/android/variables.gradle`).
2. Desde `frontend/`: `npm ci && npm run build && npx cap sync android`.
3. Desde `frontend/android/`: `ANDROID_HOME=… ./gradlew assembleDebug`.
   Si Maven Central responde `429 Too Many Requests`, es límite de peticiones: repetir; lo ya bajado queda
   en la caché de Gradle (pasó el 2026-10-20 en el primer intento).
4. El APK queda en **`frontend/android/app/build/outputs/apk/debug/app-debug.apk`** (≈ 14,8 MB).
5. `npx cap sync` reescribe `frontend/android/capacitor.settings.gradle` si `node_modules` es un enlace a otra
   ruta: ese cambio no se commitea.

**Sin máquina propia: Codemagic.** El flujo `android-debug` de `codemagic.yaml` (máquina `mac_mini_m2`, la de los
500 minutos gratis; sin keystore ni publicación) solo arranca a mano desde la web de Codemagic y deja el
mismo APK como artefacto. Límites del plan gratuito, con fuente y fecha: `docs/STORE_LISTING.md` §7.

**Comprobar el APK antes de instalarlo** (`build-tools/36.0.0/aapt2`):

    aapt2 dump badging app-debug.apk | grep -E "^package|targetSdk|uses-permission|application:"

Lo esperado (APK del 2026-10-20): `package: name='app.whetzy'`, `targetSdkVersion:'36'`, etiqueta `Whetzy`, y
solo estos permisos: `INTERNET`, `VIBRATE` (vibración), `ACCESS_NETWORK_STATE`, `POST_NOTIFICATIONS`,
`WAKE_LOCK` y `com.google.android.c2dm.permission.RECEIVE` (estos tres, del plugin de avisos y Firebase), más
`app.whetzy.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION` (interno de AndroidX). Ni cámara, ni micrófono, ni
ubicación (ADR «NO voz, NO OCR»); la guarda de la fuente es `frontend/src/test/android.permisos.test.ts`.

**Instalarlo en el teléfono.**
- Con cable: activar *Opciones de desarrollador → Depuración USB* y `adb install -r app-debug.apk`.
- Sin cable: pasar el `.apk` al teléfono (correo, Drive, descarga), abrirlo y permitir *Instalar apps
  desconocidas* para la app con la que se abre (Ajustes → Apps → acceso especial). Android avisa de que la
  app no viene de Play: es lo normal en un APK de depuración.

**Smoke en el dispositivo** (lo que decide si 17.15 pasa a `DONE`; anotar resultado por punto con fecha,
modelo de teléfono y versión de Android, y abrir fila nueva por cada fallo):

| # | Paso | Qué mirar |
|---|---|---|
| 1 | Icono y arranque | El icono del cajón es la W de Whetzy (no la de Capacitor) y el splash es el símbolo sobre `#0A0E1A` |
| 2 | Login con email | Entra y llega a Hoy; si se queda en el formulario, mirar el preflight de arriba |
| 3 | Un quiz | Contestar 1–2 preguntas, la corrección llega y vibra al acertar (si la vibración está activada) |
| 4 | Un ejercicio con Pyodide | «Ejecutar» corre el código: el WebView carga el worker y el runtime desde la propia app |
| 5 | `/certificate/<código>` | Abre la página pública del certificado (y en el idioma del dispositivo) |
| 6 | Cambio de idioma | Perfil → idioma: la interfaz cambia y se mantiene al reabrir la app |

**Lo que se sabe que no funciona aún.** Los avisos: la app solo tiene Web Push (`usePushNotifications`,
service worker + `PushManager`), que el WebView de Android no ofrece, así que el interruptor no aparece. Los
avisos nativos (FCM, `google-services.json`, `@capacitor/push-notifications`) están sin cablear: fila 17.16.

## Soporte: atender a un alumno desde el back-office (serie 44)

Admin → **Usuarios** y **Registro** (`docs/PLAN_BACKOFFICE.md`). Solo el dueño, y solo
con la verificación en dos pasos activa en su cuenta (H.62): sin ella las dos pestañas
dicen «El back-office exige la verificación en dos pasos» y el backend responde 403
`2fa_required`. La 2FA se activa en Yo → Perfil (alta con QR).

Cada vez que abres una ficha y cada acción que haces quedan en el **Registro**
(`admin_action_log`): quién, a quién, qué, resultado, cuándo y un request_id para
correlacionarlo con los logs operativos. La IP y el request_id se minimizan a los
90 días; al purgar una cuenta se desvinculan las identidades y se limpian los datos
libres de esa cuenta. El registro es append-only: no se edita ni se borra como una
acción ordinaria. Escribe el motivo como lo leería el alumno si pidiera sus datos.

| El alumno escribe… | Qué miras en la ficha | Qué haces |
|---|---|---|
| «No puedo entrar» | Seguridad: intentos fallidos recientes; «Email verificado» | Si está bloqueado: **Desbloquear inicio de sesión**. Si no verificó el correo: **Reenviar verificación**. La contraseña no se ve ni se cambia aquí: que use «¿Olvidaste tu contraseña?» |
| «No me llega el correo de verificación» | «Email verificado: No» | **Reenviar verificación** (409 si ya está verificado; 503 si en producción no hay proveedor de correo, ver «Correo» arriba) |
| «Pagué y no tengo el plan» | Plan: `subscription_tier`, estado, id de Paddle | Busca el pago en Paddle con ese id. Mientras se aclara, **Regalar plan** (1–90 días) con el motivo «pago pendiente de revisar en Paddle» |
| «Me han robado la cuenta» / «perdí el móvil» | Seguridad: últimos eventos | **Cerrar todas las sesiones** (invalida tokens de acceso y de refresco) y pídele que cambie la contraseña |
| Abuso (duelos, reportes falsos, spam) | Seguridad y progreso | **Suspender cuenta** (cierra también sus sesiones); **Reactivar cuenta** cuando esté aclarado. No puedes suspender tu propia cuenta |
| «Borrad mi cuenta» | RGPD pendiente | Va por la cola RGPD que ya existe (pestaña GDPR), no por estas acciones |

**Nunca, por diseño (B5):** ver o cambiar contraseñas, entrar como el alumno, exportar
listas de emails ni tocar su progreso o su dominio. Si una petición lo necesita, no se
atiende desde la app.

Por la API, lo mismo que hace la pantalla (`docs/API.md`, sección «GDPR & user
management»): `GET /admin/users ?q&page`, `GET /admin/users/{id}`,
`POST /admin/users/{id}/actions/{action}` con `{reason}` y `GET /admin/action-log ?page`.

## Troubleshoot

| Symptom | Check |
|---|---|
| 503 on /health/ready | DB connection — check DATABASE_URL and pg is up |
| 401 on all requests | SECRET_KEY mismatch between instances |
| Email not sending | EMAIL_PROVIDER, SMTP_USER/RESEND_API_KEY, check logs for `email_failed` |
| «No me llega el correo de verificación» | El alumno pulsa «Reenviar» en la franja de la app (45.3; 60 s entre envíos) y mira en spam. Si sigue sin llegar: logs de Railway (`email_sent ... subject='Verifica tu email en Whetzy'` o `email_failed`) y el panel de Resend (entregado, rebotado, bloqueado) |
| AI tutor returns `provider=fallback` | GROQ_API_KEY not set or invalid |
| RAG not used (`grounded=false`) | BM25 index not built yet — it starts async in `main.py`; check logs for `rag_ready` |
| Rate limit 429 in tests | Each test must use a unique X-Real-IP header (Railway ingress identity) |
| Alembic error "target database is not up to date" | Run `alembic upgrade head` |

## App iOS: lo que hay y qué falta para probarla en un iPhone (D.2, 2026-10-20)

**Lo que hay en el repo.** `frontend/ios/` es el proyecto de Xcode que genera `npx cap add ios` (Capacitor 8.5.3,
Swift Package Manager, sin CocoaPods): funciona en Linux (comprobado el 2026-10-20), pero compilarlo exige Xcode,
que solo existe en macOS. Bundle `app.whetzy`, nombre `Whetzy`, `UIUserInterfaceStyle` oscuro y ninguna clave
`NS…UsageDescription` (guarda `frontend/src/test/ios.proyecto.test.ts`). Icono de 1024 y splash los escribe
`frontend/scripts/generate-icons.mjs` desde `design/brand/`. Lo generado al sincronizar
(`App/App/public`, `capacitor.config.json`) no entra en git.

**Cuidado al sincronizar.** `npx cap sync ios` escribe en `ios/App/CapApp-SPM/Package.swift` la ruta real de
`node_modules`. Si es un enlace a otra carpeta, la ruta sale de esa máquina: tiene que quedar
`../../../node_modules/@capacitor/…` (la guarda lo vigila).

**Probarla en un iPhone propio sin pagar.** Con una cuenta de Apple gratuita, Xcode firma con un «Personal Team»:
hasta 3 dispositivos y 10 App IDs, que caducan a los 7 días; hasta 3 apps por dispositivo; el perfil caduca a los
7 días y hay que recompilar e instalar otra vez (<https://developer.apple.com/support/compare-memberships/>,
consultada el 2026-10-20). Hace falta:

1. **Un Mac con Xcode** (y el iPhone por cable la primera vez). **Si el dueño no tiene Mac, esto está bloqueado**:
   Codemagic tiene máquinas macOS en el plan gratuito, pero instalar en un iPhone exige firmar con un equipo de
   Apple y su `ios-release` necesita la clave de App Store Connect, que solo da el programa de pago (H.2).
2. En el Mac: `cd frontend && npm ci && npm run build && npx cap sync ios`, abrir
   `ios/App/App.xcodeproj` (Xcode resuelve los paquetes de Swift), *Signing & Capabilities* → Team: la cuenta
   personal. Si `app.whetzy` ya está cogido por otro equipo, cambiarlo **solo en local** (no se commitea).
3. Conectar el iPhone, elegirlo como destino y *Run*. En el iPhone: Ajustes → General → VPN y gestión de
   dispositivos → confiar en el desarrollador.
4. Mismo requisito de CORS que Android: `capacitor://app.whetzy.com` aprobado en producción (RUNBOOK, «App Android
   de depuración»; el origen lo trajo el #305 y está aprobado en producción desde el 2026-10-21).

**Sign in with Apple (19.2): preparado, no verificado (H.2).** El código está (`backend/app/services/apple_signin.py`,
`POST /auth/oauth/apple/callback`, botón en `AuthScreen` solo si `/auth/oauth/providers` lo devuelve) y probado
con claves de test, nunca contra Apple. Para encenderlo, tras H.2: crear un Services ID con el dominio
`api.whetzy.com` y la URL de retorno `https://api.whetzy.com/api/v1/auth/oauth/apple/callback`, una clave de Sign in
with Apple (.p8), y en Railway `APPLE_CLIENT_ID` (el Services ID), `APPLE_TEAM_ID`, `APPLE_KEY_ID` y
`APPLE_PRIVATE_KEY` (el PEM en una línea, con `\n`). Con las cuatro, el botón aparece solo. ADR-13 lo exige antes
de enviar a App Store porque Google está encendido en producción desde el 2026-10-21 (GitHub tiene el código pero
no credenciales).

- **Botón (2026-10-26).** Sigue la HIG para botones propios (*Creating a custom Sign in with Apple button*): título
  «Continue with Apple» al 43 % del alto (19 px en 44 px), solo blanco o negro según el tema, sin cambiar el color
  al pasar el ratón, ≥ 140 × 30 y ≥ 8 % de margen a la derecha. Lo vigila `frontend/e2e/apple-boton.spec.ts`. El
  logo es un trazado propio con las proporciones del oficial (manzana de 19 px en 44 px, medido en el SVG
  «Medium» de Apple Design Resources); el archivo oficial no está en el repo porque la licencia que lo acompaña
  dice «*solely for creating mock-ups*» y «*You may not embed the Apple Design Resources in any software*», aunque
  la HIG pide usarlo. Pendiente del dueño (H.2).
- **Correo oculto de Apple (*Hide My Email*), el mismo día de H.2.** Quien entra con Apple puede dar una dirección
  `…@privaterelay.appleid.com`; Apple rebota todo lo que llegue de un remitente no registrado, así que sin este paso
  no llegan ni la verificación ni los avisos. En Certificates, Identifiers & Profiles → Services → *Sign in with
  Apple for Email Communication* → Configure, registrar: el dominio `whetzy.com`; el subdominio de retorno de
  Resend (`send.whetzy.com` según su guía: comprobar el real en el panel de Resend); y cada dirección que envía:
  la de `EMAIL_FROM_ADDRESS` en Railway (por defecto `noreply@whetzy.com`) y cualquier otra que se use para
  escribir a alumnos. Resend ya firma con SPF y DKIM, que es lo que Apple comprueba; la tabla del portal dice si
  pasa el SPF. Límites: 32 fuentes con cuenta individual, 100 con organización. Los recibos de Paddle salen de su
  dominio, no del nuestro: [Suposición] puede hacer falta registrarlo también; comprobarlo con una compra de prueba
  desde una cuenta con correo oculto. Fuentes: <https://developer.apple.com/help/account/capabilities/configure-private-email-relay-service>
  y <https://resend.com/docs/knowledge-base/sending-apple-private-relay>, leídas el 2026-10-26.

## Inicio de sesión con Google (encendido el 2026-10-21)

El código existía desde 19.1. En producción el botón no salía porque Railway no tenía credenciales:
`GET /auth/oauth/providers` solo lista un proveedor con `client_id` no vacío (`oauth.py`, `oauth_providers`).
Lo encendió el dueño el 2026-10-21:

1. **Google Cloud → Google Auth Platform.**
   - Público: «Usuarios externos». La app empieza en modo de prueba: solo entran las cuentas de «Usuarios de
     prueba» hasta pulsar «Publicar app».
   - Cliente de OAuth, tipo «Aplicación web».
   - Origen de JavaScript: `https://whetzy.com`, sin ruta ni `/` final; Google rechaza cualquier otra forma.
   - URIs de redireccionamiento:
     - `https://api.whetzy.com/api/v1/auth/oauth/google/callback`, la que usa producción;
     - `https://api-production-9751.up.railway.app/api/v1/auth/oauth/google/callback`, de reserva.

     Sale de `_callback_uri()`: `OAUTH_REDIRECT_BASE_URL` + `/api/v1/auth/oauth/<proveedor>/callback`.
2. **Railway, servicio `api`.** `GOOGLE_CLIENT_ID` y `GOOGLE_CLIENT_SECRET`, y luego **Redeploy**. El proceso
   solo lee las variables al arrancar: con ellas guardadas y sin redeploy, `/providers` seguía en `[]`.
3. **Comprobado el 2026-10-21, tras el redeploy de las 04:55 UTC:**
   - `/providers` → `["google"]`;
   - `/google/start` → 302 a `accounts.google.com` con `redirect_uri` en `api.whetzy.com`;
   - Google responde 200 con su pantalla de elegir cuenta, sin `redirect_uri_mismatch`;
   - el dueño entró de punta a punta con su cuenta.

`/providers` va con `Cache-Control: max-age=3600`: un navegador con la página abierta tarda hasta una hora en
ver el botón; en una ventana privada sale al momento.

Qué hace al entrar (`_find_or_create_user`):
- si ya hay un vínculo con esa cuenta de Google, entra en ese usuario;
- si hay un usuario con el mismo email y verificado, vincula y entra;
- si el email existe sin verificar, rechaza con `oauth_error=email_unverified`;
- si no hay nadie con ese email, crea la cuenta.

Pendiente:
- [Suposición] Google bloquea su login dentro de un WebView embebido, así que en la app nativa haría falta el
  login nativo (19.3). Sin comprobar en dispositivo.
- Encender Google obliga a tener Sign in with Apple antes de enviar a App Store (ADR-13, fila 19.2).

## Rollback a bad deploy

**Do not run a generic `alembic downgrade -1` against production.** A code rollback and a database rollback are separate decisions. A migration may preserve evidence, contain irreversible data transforms, or explicitly refuse a destructive downgrade. The existence of a previous application deployment does not make the database safe to downgrade.

1. Stop promotion of the candidate and preserve the failed deployment's commit SHA, release/deploy ID, logs, current Alembic revision, and incident timeline.
2. Identify whether the release was code-only, schema-additive, or performed a data/destructive migration. Inspect the exact migration and all application versions still serving traffic.
3. Prefer a reviewed application rollback only when the previous application is compatible with the current database schema. Do not downgrade the database merely to match the old code.
4. If the schema/data state is uncertain or a migration is irreversible, keep the current database intact. Take a new checksummed backup, restore it into an isolated database, and compare the affected records and application invariants there.
5. Choose a forward fix, isolated recovery, or an Owner-approved traffic/database cutover only after the recovery point, data-loss window, dependencies and rollback path are understood.
6. Record the exact SHA, Alembic revisions, backup SHA-256, restore target, verification evidence, operator and explicit Owner decision. Do not call an unexecuted rehearsal a successful rollback.

Production recovery is an incident operation. It requires explicit Owner authorization and an approved plan; this runbook does not authorize replacing a production database or switching traffic.

## DB backup / restore

Scripts read `PGPASSWORD`, `DB_HOST`, `DB_PORT`, `DB_USER`, and `DB_NAME` from the environment. Defaults target the local Docker PostgreSQL service.

| Script | Purpose |
|---|---|
| `scripts/db_backup.sh [out.dump]` | Creates a PostgreSQL custom-format dump in a temporary file, validates its archive table of contents, writes a SHA-256 sidecar (`.sha256`), then publishes the archive and sidecar without overwriting existing files. Files are owner-only by default (`umask 077`). |
| `scripts/db_restore.sh <file> <empty_target_db>` | Requires an explicit target distinct from `DB_NAME`; verifies a sidecar when present, requires the target to contain no user objects, restores with `--exit-on-error --single-transaction`, then verifies the `users` table is queryable. Legacy dumps without a sidecar are accepted only with a warning. |
| `scripts/db_restore_test.sh [file]` | Destructive local smoke only: requires `WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY`, loopback host and port `5433`; creates and drops uniquely named disposable databases, compares six core table row counts and verifies a truncated dump leaves no user objects. It does not establish row checksums or full application invariants. |
| `scripts/test_db_backup_atomicity.sh` | Stub-only regression harness for backup atomic publication, checksum, cleanup and no-overwrite behavior; no database required. |
| `scripts/test_db_restore_error_handling.sh` | Stub-only regression harness for checksum, empty/distinct target, transactional restore and exit-status behavior; no database required. |

```bash
# Local only: backup and restore smoke against the disposable Docker database
PGPASSWORD=neurium_dev ./scripts/db_backup.sh
WHETZY_RESTORE_TEST_ACK=DISPOSABLE_ONLY PGPASSWORD=neurium_dev ./scripts/db_restore_test.sh

# Manual production backup: owner/operator connects through an approved Railway tunnel.
# Keep the resulting dump and .sha256 sidecar off-repository and access-controlled.
railway connect --service whetzy-db
DB_HOST=localhost DB_PORT=5432 PGPASSWORD=<railway-password> \
  ./scripts/db_backup.sh backups/prod_$(date +%Y%m%d).dump

# Restore into an isolated local target, never over the source database
PGPASSWORD=neurium_dev createdb --host=localhost --port=5433 --username=neurium neurium_recovery
PGPASSWORD=neurium_dev ./scripts/db_restore.sh backups/<file>.dump neurium_recovery
```

**Before any production migration:** the Owner/operator must take a pre-migration backup and preserve its SHA-256 sidecar outside the repository. Verify that the backup file and sidecar are both readable and access-controlled. A backup being created is not proof that its restore is valid.

**Recovery acceptance:** restore to an isolated target first; compare the six current smoke tables and then the migration-specific data invariants, row-level checksums or reconciliations required by the incident. Confirm `GET /health/ready` and application-level workflows against the isolated recovery environment. Only an explicit Owner-approved incident plan can authorize production cutover.

`docs/restore_log.md` contains a historical restore entry dated 2026-09-26. That row predates the new SHA-256 and single-transaction safeguards and is not evidence that the revised scripts have passed. All revised restore and backup contracts remain NOT_RUN until the final exact-SHA acceptance gate.

---

## Service Level Objectives (SLO) — 33.0

| SLO | Target | Prometheus metric | Window | Status |
|-----|--------|-------------------|--------|--------|
| API availability | ≥ 99.5 % | `http_requests_total{status!~"5.."}` / `http_requests_total` | 30 days rolling | **measured** — ratio of non-5xx to total requests |
| Quiz latency (p95) | < 500 ms | `http_request_duration_seconds{path="/api/v1/quiz/answer"}` (histogram_quantile 0.95) | 30 days rolling | **measured** — `/quiz/start` and `/quiz/answer` both instrumented |
| Health/ready latency (p95) | < 500 ms | — | — | **sin medir** — `/health*` excluded from metrics middleware (`_SKIP_PREFIXES`) to avoid cardinality explosion; manual checks only |
| RPO (Recovery Point Objective) | ≤ 24 h | — | — | **sin medir** — Railway Postgres daily backups assumed; no Prometheus metric; verify backup age via Railway dashboard |
| RTO (Recovery Time Objective) | ≤ 60 min | — | — | **sin medir** — recovery is manual (`db_restore.sh`); no automated measurement; monthly drill (`db_restore_test.sh`) validates the procedure |

### Alerting

No Prometheus alerting is configured. Railway provides basic uptime monitoring.
When Prometheus/Grafana is set up, add these rules:

```yaml
# Availability drops below 99.5% over 1 hour
- alert: APIAvailabilityLow
  expr: (sum(rate(http_requests_total{status!~"5.."}[1h])) / sum(rate(http_requests_total[1h]))) < 0.995

# Quiz p95 latency exceeds 500ms over 5 minutes
- alert: QuizLatencyHigh
  expr: histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{path=~"/api/v1/quiz/.*"}[5m])) by (le)) > 0.5
```

### Monthly restoration drill

Run `scripts/db_restore_test.sh` against the latest backup once per month.
The script dumps the current DB, restores to a recovery database, compares
row counts per table, and reports PASS/FAIL. A truncated dump must produce
FAIL (the script validates this). Log the result in `docs/restore_log.md`.

## Incident Management (22.7)

### Severity Levels

| Severity | Definition | Response time | Example |
|----------|-----------|---------------|---------|
| SEV-1 (Critical) | Service down, data loss risk, security breach | Immediate (< 15 min) | API returning 502, DB corruption, auth bypass |
| SEV-2 (Major) | Core feature broken, significant user impact | < 1 hour | Quiz flow broken, payments failing, login errors for subset of users |
| SEV-3 (Minor) | Non-core feature degraded, workaround exists | < 4 hours | Leaderboard stale, badge rendering broken, push notifications delayed |
| SEV-4 (Low) | Cosmetic issue, internal-only impact | Next business day | Admin panel typo, non-user-facing log noise, dev tooling broken |

### Escalation

Only the owner operates Whetzy (single-person team as of 2026-09-26):
1. Automated: Railway sends email on deploy failure or crash loop
2. Manual: owner monitors `GET /health/ready` and `/status` page
3. Runbook here is the single source of truth for recovery procedures

### Incident Response Checklist

1. **Acknowledge**: note the time and symptoms
2. **Classify**: assign severity (SEV-1 through SEV-4)
3. **Contain**: if SEV-1, immediately check Railway dashboard for crash/restart; check `/health/ready`
4. **Diagnose**: check deploy logs, `GET /admin/ops/errors`, `GET /admin/ops/health`
5. **Fix**: apply the fix, push to branch, merge via PR (ADR-45)
6. **Verify**: `scripts/smoke_post_deploy.sh` must PASS; `cd frontend && node scripts/check-deployed.mjs` must PASS
7. **Document**: fill in the postmortem template below

### Postmortem Template

```markdown
# Postmortem: [TITLE]

**Date**: YYYY-MM-DD
**Severity**: SEV-N
**Duration**: HH:MM (from detection to resolution)
**Author**: [name]

## Summary
One paragraph: what happened, who was affected, what was the impact.

## Timeline (UTC)
- HH:MM — First symptom detected
- HH:MM — Root cause identified
- HH:MM — Fix deployed
- HH:MM — Service confirmed healthy

## Root Cause
What broke and why. Be specific: commit hash, config change, external dependency.

## Impact
- Users affected: N (or %)
- Duration of degraded service: HH:MM
- Data loss: yes/no (describe if yes)

## Resolution
What was done to fix it. Link to the PR/commit.

## Lessons Learned
- What went well
- What went poorly
- Where we got lucky

## Action Items
| Action | Owner | Due | Status |
|--------|-------|-----|--------|
| [description] | [who] | [when] | TODO/DONE |
```

### Past Incidents

| Date | Severity | Title | Duration | Postmortem |
|------|----------|-------|----------|------------|
| 2026-09-18 | SEV-1 | Backend 502 for 2h30m (22.0) | 2h 30m | Recovery: redeployed with correct Alembic head |
| 2026-09-24 | SEV-1 | Login broken in production (30.0) | ~4h | Root cause: Cloudflare Pages dashboard variable overrode .env.production API URL |


## D12 — Resilience and capability operations — 2026-11-29

El catálogo `WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` formaliza D12. Para cada nuevo dominio que afecte producción, actualizar runbook, owner operativo, alertas, SLO/SLI, límites de coste, backup/restore, RPO/RTO y rollback. Un backup no está verificado hasta restaurarlo; una alerta sin acción y responsable no es un control operativo. No se crean servicios adicionales sin ADR y coste justificado.


### Estado de migraciones de transformación (2026-11-30)

La cadena reciente observada en la rama incluye `20261130_exam_question_snapshots` → `20261130_session_delivery_snapshots` → `20261130_engine_transition_snapshots` (87 ficheros Alembic). No se ha ejecutado `alembic heads`, no se ha validado PostgreSQL `alembic_version` y no se ha aplicado ninguna de estas migraciones. Antes de promover: comprobar todos los heads, ejecutar upgrade/downgrade en DB desechable y validar upgrade real con backup y rollback aprobado.

### Replay determinista de una transición adaptativa (rama #489)

El servicio interno `app.services.engine_transition_replay.replay_engine_transition(snapshot)` recibe el JSON `Response.engine_transition_snapshot` y devuelve `replay_status=verified` solo cuando coinciden todas las comprobaciones BKT/Elo/FSRS; `mismatch` incluye checks individuales. No consulta parámetros actuales. No ejecutar replay de snapshots históricos incompletos ni rellenarlos con defaults: debe fallar cerrado. El helper todavía no es endpoint ni job operativo. Antes de promoverlo, ejecutar sus tests unitarios/integración y validar con respuestas reales de entorno no productivo.


### Ledger de transición para duelos (2026-11-29)

Los duelos no tienen `Response` porque `responses.session_id` es obligatorio. El endpoint persiste el evento en el JSON de `Duel`; ahora ese evento incluye `engine_transition_snapshot` con la captura inmutable BKT/Elo/FSRS. La prueba `test_duel_answer_updates_skill_state` valida el retry idempotente, el único incremento de intentos y el replay independiente del snapshot persistido.

No tratar esto como cobertura completa de evidencia no-Quiz: verificar test-outs y otros caminos antes de cerrar el ledger. Placement requiere una captura/reconstrucción IRT versionada por paso; el replay de BKT/Elo/FSRS no sustituye el replay de CAT/IRT. Pruebas escritas, no ejecutadas; CI no asigna runners. No ejecutar migraciones ni promover hasta validar en PostgreSQL desechable y CI funcional.


### Ledger test-out y replay de Placement

Los test-outs aprobados y en plazo no tienen filas `Response`; sus transiciones BKT/Elo/FSRS se guardan por pregunta en la columna privada `MockExamAttempt.engine_transition_ledger`, separada del informe visible al alumno. Export y purga de este ledger tienen regresiones escritas; aún no ejecutadas.

Placement persiste por respuesta un ordinal `selection_policy=placement:v1:step:NNN`, un snapshot de selección CAT y `result_snapshot.placement_replay` con EAP congelado. `replay_placement_sitting` verifica la selección frente al ítem respondido, historial, módulos, frontera y posterior EAP previo. El pool almacenado es el filtrado por banda y su replay no demuestra que la consulta viva fuese exhaustiva. Antes de promover, ejecutar pruebas, probar snapshots legacy y verificar que las sesiones nuevas y reanudadas conservan el orden.


### Ledger privado de test-out — migración pendiente

Los snapshots de motor del test-out se guardan en `mock_exam_attempts.engine_transition_ledger`, separado del informe público. Migración `20261130_test_out_engine_ledger` enlazada después de `20261130_engine_transition_snapshots`; downgrade bloquea la pérdida de filas con evidencia. Antes de promover, incluir esta columna en exportación/retención/purga y ejecutar upgrade/downgrade/re-upgrade en PostgreSQL desechable.


CI HEAD `0ba79373` / run `46252802340`: backend, frontend, Android y E2E terminaron sin runner (`runner_id=0`, `steps=[]`). No se ejecutó ninguna suite. Además, el snapshot BKT ahora congela `p_guess_override` para que replay de MCQ/test-out tenga todas sus entradas. No declarar PASS.


### Provenance BKT

`skill_bkt_params` conserva versión y provenance. `bkt-content-prior-v1` registra preguntas activas, entradas y fórmula; filas legacy se marcan `legacy_unverified` sin inventar muestra/fecha. En la rama #489 ya existe un pipeline dry-run-first en `app.services.engine.bkt_calibration`: ajusta solo `p_l0/p_t`, separa usuarios mediante SHA-256, exige 200 respuestas, 30 usuarios, 25 train, 5 holdout y mejora mínima 0,005 nats/respuesta. La promoción es explícita y no sobrescribe una calibración existente. El loader revalida provenance y el collector reproduce cada posterior BKT contra outcome, guess override, slip y learning rate antes de admitir una observación.


### Último CI y cadena de migraciones

Run `46253263996` en HEAD `c546afde`: los cuatro jobs terminaron con `runner_id=0` y `steps=[]`; no hubo ejecución. La secuencia de snapshots continúa con `20261130_engine_transition_snapshots` → `20261130_test_out_engine_ledger` → `20261130_bkt_parameter_provenance`. Sigue pendiente inspeccionar `alembic heads`, ejecutar upgrade/downgrade/re-upgrade en SQLite y PostgreSQL desechable y comprobar la base PostgreSQL real antes de cualquier promoción.


### Placement CAT: selección reproducible

Cada pregunta entregada incorpora placement.selection: candidatos considerados tras el filtro de banda, congelados y ordenados, parámetros IRT, banda/módulo, política, contadores de uso por módulo, scores Fisher, resultado y semilla para la fase estratificada. sha256-rejection-v1 deriva un índice reproducible a partir de una semilla criptográfica de 128 bits y evita depender de random global o del runtime de Python. verify_cat_selection() valida la decisión histórica. Límite: verifica consistencia respecto al pool almacenado, no la exhaustividad de la consulta de elegibilidad en vivo.

El ledger de test-out se exporta como parte de mock_exam_attempts y se elimina con esa fila en _OWNED_TABLES; hay pruebas de regresión escritas para ambos recorridos. No se declaran ejecutadas.


Última evidencia CI sobre HEAD cadf459: run 46259305144, intento 2. Los cuatro jobs finalizaron sin runner (runner_id=0, steps=[]); no se ejecutó código. No registrar PASS.



## BKT parameter maintenance and calibration

- Refresh content-derived priors (dry run): `cd backend && python ../scripts/refresh_bkt_params.py --dry-run`. The write form uses `refresh_all_skill_params()`, which records the parameter version and exact content provenance; it never overwrites rows marked calibrated.
- Evaluate one skill without writing: `cd backend && python ../scripts/calibrate_bkt_params.py --skill-id <skill-id>`. The CLI is dry-run by default and reports sample counts, train/holdout split, fitted p_l0/p_t and validation log-likelihood.
- Promotion is explicit: add `--promote` only after review. The service requires ≥200 eligible responses, ≥30 users, ≥25 training users, ≥5 holdout users, and ≥0.005 nats/response holdout gain. It refuses to overwrite an existing calibrated row.
- Eligibility is fail-closed: each event needs an immutable transition snapshot, verified parameter provenance, a contiguous first-attempt practice sequence, and server-owned assistance context captured for a study/review session with `assistance_audit_version=1`. `submit_answer()` reads `LearningAssistanceEvent` by learner/question with the cutoff `answer_received_at`; the tutor endpoint writes an event only after a real non-degraded explanation is delivered. A tutor event, missing context, declared-unknown answer, or any future hint/solution event excludes that observation. No client-supplied flags are trusted. Never bypass this gate or manually set source=calibrated.
- A successful promotion writes the fitted p_l0/p_t while preserving content-derived p_g/p_s and explicit-unknown parameters, plus a SHA-256 sample digest and validation report. No production calibration is claimed until eligible real data exists and the command has been reviewed.


## Snapshot histórico de migraciones — 2026-11-29 (superado por la reconciliación de PR #489)

Última revisión añadida: `20261130_bkt_parameter_provenance` (89 archivos). La inspección estática de todos los encabezados revision/down_revision encontró una sola cadena, que termina en esa revisión. Se añadieron dos guardas: un test AST que detecta IDs duplicados, padres ausentes, ciclos y múltiples heads, y un test Alembic `ScriptDirectory.get_current_head()`. No se han ejecutado por el bloqueo de runners. El estado de `alembic_version` desplegado y las migraciones PostgreSQL siguen sin verificar.

Cadena final: `20261130_exam_question_snapshots` → `20261130_session_delivery_snapshots` → `20261130_engine_transition_snapshots` → `20261130_test_out_engine_ledger` → `20261130_bkt_parameter_provenance`.


### Privacidad de duelos compartidos

El ledger de cada respuesta de duelo se guarda en el JSON privado de la respuesta del participante. La exportación devuelve solo el lado del titular. Al purgar una cuenta, se conserva el duelo para el otro alumno, pero se limpia únicamente el array de respuestas del eliminado, su timestamp de finalización y winner_id si era suyo; el ledger y los tiempos del oponente permanecen. Hay pruebas de ambos roles y de exportación; aún no ejecutadas.

### Calibración BKT: gate operativo

CLI dry-run: `cd backend && python ../scripts/calibrate_bkt_params.py --skill-id <skill-id>`. La promoción `--promote` requiere muestra mínima, split por usuario, mejora holdout, versión/digest de provenance y contexto server-owned explícitamente ausente. Las sesiones study/review nuevas se marcan con `assistance_audit_version=1`; los eventos tutor entregados antes de responder excluyen la respuesta. Aún no se declara calibración productiva: hay que obtener suficientes respuestas reales elegibles, revisar el dry-run, ejecutar promoción en un entorno autorizado y comprobar métricas independientes. No manipular source manualmente.


Static graph status: the 89 revision headers were inspected; source metadata forms one linear chain ending at 20261130_bkt_parameter_provenance. Tests now assert a single acyclic head and Alembic ScriptDirectory.get_current_head(); not executed. PostgreSQL upgrade/downgrade and deployed alembic_version remain unverified.


### Replay operativo de Placement (solo lectura)

Ejecutar: `cd backend && python ../scripts/replay_placement_session.py --session-id <UUID>`. El servicio `replay_placement_session()` reconstruye el replay desde las filas persistidas, no desde fixtures manuales: comprueba orden/ordinal, snapshot de pregunta, CAT candidate pool, pregunta respondida, resultado correcto, historial administrado, balance de módulos, frontera y EAP anterior. Si la sesión está en curso también verifica la pregunta pendiente; devuelve `partial_verified`. Solo devuelve `verified` para una sesión cerrada con todos los pasos comprobables. Es estrictamente read-only; no corrige ni reescribe datos. Legacy snapshots ausentes devuelven `unreplayable`.


**Límite de auditoría:** el replay CAT/EAP demuestra consistencia con los snapshots almacenados, no exhaustividad del pool vivo ni resistencia criptográfica a un administrador que pueda reescribir base de datos y hashes. No llamarlo tamper-proof o no repudiable. Para eso se requiere firma/HMAC con clave externa a la base, rotación, control de acceso y verificación independiente.


## Estado consolidado de migraciones — 2026-11-29

Este párrafo es una **fotografía histórica** del corte de 91/92 revisiones, conservada para explicar cómo evolucionó la cadena. No representa el head actual.

La punta fuente vigente de PR #489 se mantiene arriba, al inicio del Runbook: `20261130_job_claim_token` → `20261130_provider_event_log` → `20261130_admin_failure_audit`; 94 archivos Alembic observados en el árbol actual. La expectativa del test AST/ScriptDirectory se actualizó a `20261130_admin_failure_audit`. Nada de esto significa que se haya ejecutado `alembic heads`, `upgrade`, `downgrade` o `re-upgrade`, ni prueba la versión de PostgreSQL desplegada. No promover hasta verificar en base desechable y con respaldo aprobado.


## Estado fuente esperado de migraciones en PR #489 — corte actualizado 2026-11-29

**Nota histórica de continuidad:** este bloque se redactó cuando el test estático esperaba `20261130_job_claim_token`. Esa expectativa quedó supersedida después por `20261130_provider_event_log` y `20261130_admin_failure_audit`. La referencia vigente es el resumen inicial de este Runbook; este párrafo no debe usarse como dato actual.

La ejecución dinámica sigue pendiente: no se ha ejecutado `alembic heads`, upgrade, downgrade ni re-upgrade en SQLite/PostgreSQL desde esta oleada. No se ha leído ni certificado la versión de Alembic desplegada. Ejecutar primero con base desechable y conservar el reporte; no aplicar a producción como parte de esta PR.

## Timeouts del cliente y recuperación de operaciones inciertas

El frontend limita requests a 30 s por defecto, 45 s para tutor y 60 s para exportación, también durante el parseo del body JSON. Si el cliente agota el tiempo tras enviar una mutación, el resultado se considera desconocido: actualizar/reconciliar antes de repetir. No interpretar un timeout como evento offline guardado. Para respuestas de Quiz se aplica esta regla; no se envía un segundo POST automáticamente.

Los timeouts del cliente no sustituyen statement/query timeout de PostgreSQL, timeout de worker/job, límite del proveedor AI ni idempotencia server-side. Esos controles deben probarse por separado. Las pruebas del cliente están escritas y pendientes de ejecución.


## Addendum 2026-11-29 — timeout de lectura JSON

Se corrigió `fetchJsonWithTimeout()`: el catch del parseo JSON ya no absorbe AbortError cuando el AbortSignal está cancelado. Un timeout durante la lectura del body puede alcanzar `withRequestTimeout()` y convertirse en `ApiError(408)` con `outcome=unknown`. Un body vacío/no JSON no causado por abort sigue siendo tolerado. La regresión está en `frontend/src/test/services.api.test.ts`; está escrita y pendiente de ejecución. Ver `docs/CONTINUITY_2026-11-29_API_WORKER.md`.


### Revisión adicional — refresh y cuerpos de error

La misma regla de propagación de AbortError se aplica también al JSON de refresh de sesión, a los cuerpos de respuestas HTTP no exitosas y al login. Un refresh con body bloqueado no puede clasificarse como renovado; un body de error bloqueado no debe ocultar un timeout como HTTP ordinario. Las regresiones están escritas en `frontend/src/test/services.api.test.ts`; ejecución pendiente. Ver `docs/CONTINUITY_2026-11-29_API_WORKER.md`.


## Addendum 2026-11-29 — hard deadline and worker cancellation

The common API deadline now uses an explicit promise race in addition to AbortController. This ensures the caller settles even if a custom/test transport ignores AbortSignal. Caller cancellation remains an AbortError and is not converted into a network failure. Timeouts remain ApiError 408 / outcome unknown; a mutation is not automatically repeated.

The job worker now claims one job per default iteration. If shutdown/cancellation interrupts an executing job or its terminal-state commit, it attempts to persist status=failed and error code `job_execution_cancelled_outcome_unknown`, clears result and re-raises cancellation. This is intentionally not an automatic retry: side effects must be reconciled first. Regression tests are written in `frontend/src/test/services.api.test.ts` and `backend/tests/test_background.py`, not executed. See `docs/CONTINUITY_2026-11-29_API_WORKER.md`.


### Claim interrumpido antes del handler

Si el commit de claim falla o se cancela antes de ejecutar el handler, el worker hace rollback e intenta devolver las filas no iniciadas a `queued`. Esto es seguro porque todavía no se han producido efectos del handler. Es distinto de una cancelación durante la ejecución: en ese caso se guarda `failed` / `job_execution_cancelled_outcome_unknown` y nunca se reencola automáticamente. Ambos caminos tienen tests escritos/no ejecutados.


### Liberación de claim con concurrencia

Si se interrumpe el commit del claim, la limpieza posterior usa `UPDATE ... WHERE id IN (...) AND status='running' AND started_at=<timestamp del claim>`. No sustituir por asignaciones ORM incondicionales tras `rollback()`: otro worker podría haber obtenido la fila entre el rollback y la limpieza. Si la actualización condicional no encuentra la marca original, no debe tocar la fila sucesora. Las pruebas de ambas rutas están escritas; ejecución pendiente.


### Claim ownership token — revisión posterior

La migración `20261130_job_claim_token` añade `jobs.claim_token UUID NULL`. Los workers nuevos generan un UUID nuevo por job al reclamar. Todas las liberaciones y transiciones terminales comparan `id + status=running + claim_token`; no uses únicamente `started_at` como identidad de propiedad. El token se limpia al devolver un claim no iniciado a `queued` o al guardar un estado terminal.

El downgrade se niega a quitar la columna mientras cualquier token no nulo permanezca. Ejecutar downgrade solo sobre una base desechable y después de confirmar cero claims; no aplicar migraciones en producción desde una PR.

Un handler que falla después de comenzar puede haber completado un efecto externo: estado `failed` con `job_execution_outcome_unknown`, sin requeue. Un ACK perdido al confirmar `done` se reconcilia mediante el token: si el commit original llegó a persistirse, el UPDATE de recuperación no coincide y no sobrescribe el estado.

Las filas `running` legacy sin token quedan sin recuperación automática y necesitan revisión operativa. Aún faltan lease/heartbeat y conciliación idempotente por handler. Tests y migración escritos/no ejecutados.


### Inspección read-only de jobs antiguos

Antes de cualquier recuperación manual, inspeccionar sin payload ni datos de usuario:

```sql
SELECT id, job_type, status, started_at,
       CASE WHEN claim_token IS NULL THEN 'legacy/no-token'
            ELSE 'uuid-claimed' END AS claim_state
FROM jobs
WHERE status = 'running'
  AND (started_at IS NULL OR started_at <= now() - interval '15 minutes')
ORDER BY started_at NULLS FIRST, id
LIMIT 50;
```

Los 15 minutos son solo un filtro de triage, no un timeout contractual. Ajustarlo a la duración real del handler. No reencolar ni cambiar el estado con esta consulta: revisar logs y reconciliar efectos externos antes de decidir.


### Minimización de mensajes de error del worker

Los errores de ejecución y confirmación de job almacenan el código de resultado y el tipo de excepción, no el texto libre de proveedor/DB. Los logs siguen la misma regla: nunca añadir `str(exc)`, tokens o payloads de usuario al error del job. Para depurar, usar el ID del job y la correlación restringida de proveedor/infraestructura; no ampliar el mensaje persistido con datos secretos.


### Claim unitario — contrato vigente desde 2026-11-29

El worker reclama exactamente una fila por ciclo. `claim_query()` y `claim_pending_jobs()` rechazan `max_jobs>1` antes de consultar la base; no se forman tails running sin heartbeat simultáneo. La cancelación del handler en curso se registra como resultado desconocido y no se reintenta automáticamente. Regresión vigente: `test_worker_rejects_multi_job_claim_without_batch_lease_heartbeats`. La solución intermedia de liberar tails por lote fue retirada y no debe usarse como instrucción operativa.


## Worker de jobs — leases y reconciliación de trabajos expirados

La rama de transformación #489 incorpora ownership por UUID con lease. Valores operativos actuales del código: lease inicial de 120 s, heartbeat cada 30 s y deadline de renovación de 15 s. El heartbeat usa una sesión de base independiente.

- Renovación válida: `id + status=running + claim_token + lease_expires_at > now`.
- Si el lease vence, el reaper ejecuta `recover_expired_job_leases()` y cambia el job a `failed` con `job_lease_expired_outcome_unknown`. No lo reencola.
- Un handler que pierde lease se cancela y su resultado es incierto. La cancelación no prueba que un proveedor externo haya revertido una operación ya aceptada.
- Los jobs terminales limpian claim token, heartbeat y expiración. El downgrade de `20261130_job_claim_token` se niega mientras exista cualquier evidencia no nula en esos campos.
- Los jobs legacy `running` sin UUID o lease no son recuperados automáticamente. Inspección read-only sugerida (no incluye payload ni datos de usuario):

```sql
SELECT id, job_type, status, started_at,
       CASE WHEN claim_token IS NULL THEN 'legacy/no-token'
            ELSE 'uuid-claimed' END AS claim_state,
       heartbeat_at, lease_expires_at
FROM jobs
WHERE status = 'running'
  AND (claim_token IS NULL OR lease_expires_at IS NULL
       OR lease_expires_at <= now())
ORDER BY started_at NULLS FIRST, id
LIMIT 50;
```

No convertir manualmente esos registros a `queued` sin revisar logs, idempotencia y estado del proveedor. Registrar la decisión, referencia externa y persona que autorizó cualquier reintento.

Índices añadidos para reaper y polling: `ix_jobs_status_lease_expires_at` y `ix_jobs_status_created_at_id`. Las pruebas de modelo/servicio y migración están escritas; siguen pendientes ejecución real en CI y validación PostgreSQL disposable.


### Restricción de claim unitario

La implementación actual solo admite un job por claim (`max_jobs=1`). Las llamadas con lotes mayores fallan antes de consultar la base. No se aumenta el lote hasta que el worker tenga heartbeat concurrente para cada lease pendiente; el procesamiento secuencial de un lote con leases iniciados en el mismo instante puede expirar trabajos que todavía no empezaron.

### Liquidaciones de instructores

`run_payouts` recibe la fecha UTC real y no puede falsear el día 15. `process_monthly_payouts` solo cambia filas elegibles de `pending` a `processing`, con mínimo de 50 € y row-lock `FOR UPDATE SKIP LOCKED`. No realiza transferencias ni pagos al proveedor; el titular revisa y ejecuta el pago por separado. El worker no debe convertirse en ejecutor de transferencias sin una nueva aprobación, clave de idempotencia externa, reconciliación de webhook y aprobación humana.


### Claim sin UUID de propiedad

La versión de la rama #489 falla de forma explícita una fila que se encuentre `running` sin `claim_token`: intenta marcarla `failed` con `job_claim_token_missing` mediante UPDATE condicional (`id + status=running + claim_token IS NULL`). Si el UPDATE no afecta exactamente una fila, no altera la fila sucesora. El handler no se ejecuta. Esto no sustituye la reconciliación de filas legacy que ya existan en producción; antes de una migración/deploy, inspeccionar registros y revisar efectos externos.


### Deadlines de jobs

Los handlers se registran con timeout positivo. Valores actuales de la rama #489:

| Handler | Deadline | Resultado al agotarse |
|---|---:|---|
| Default | 900 s | failed / job_handler_timeout_outcome_unknown |
| reactivation_check | Deshabilitado en la cola | failed / job_type_disabled |
| run_payouts | 120 s | failed / job_handler_timeout_outcome_unknown |

Un timeout del propio scope del worker se distingue de un TimeoutError del proveedor. Los dos requieren reconciliación, pero conservan códigos/causas distintos. No reencolar automáticamente. Todo handler debe propagar CancelledError; si suprime cancelaciones, el worker no puede garantizar la detención inmediata. Ningún timeout revierte una operación externa ya aceptada.


### Lease ausente o inválido

Un job `running` con claim UUID pero `lease_expires_at` nulo se considera inválido: el reaper lo marca `failed / job_lease_expired_outcome_unknown` para reconciliación manual. Una transición a `done` requiere expiración no nula y estrictamente futura. No se acepta un UUID por sí solo como autorización de éxito.


### Calibración BKT — enmienda de integridad 2026-11-29

El collector admite únicamente sesiones con `assistance_audit_version=1`; los snapshots legacy se excluyen aunque declaren asistencia ausente. Recalcula cada transición congelada a partir de outcome, `p_known_before`, `p_guess_override`, `p_s` y `p_t`, y descarta posterior incoherente. El loader/registry marca `unverified` cualquier calibración con conteos booleanos/inconsistentes, muestra/holdout incongruentes, mejora que no se derive de las log-verosimilitudes o parámetros fuera de los límites del grid. La promoción inicial se serializa bloqueando la fila Skill. Estos controles tienen regresiones escritas; aún no ejecutadas.

### Replay Placement — enmienda CAT/EAP

El replay combinado compara la configuración EAP con la configuración CAT y los parámetros exactos (dificultad, discriminación, guessing y skills) del candidato seleccionado. No declarar un sitting verified solo con dos replays independientes. El límite de exhaustividad del pool vivo y la posibilidad de modificación privilegiada de la misma base siguen aplicando.


### BKT prior por skill — restauración del pipeline y gates de contenido

El pipeline de derivación `SkillPopulation`/`collect_populations`/`derive_params` está restaurado en la rama #489 después de detectarse que sus nombres seguían exportados pero sus definiciones faltaban. Colecta solo preguntas activas `pool=practica`, congela por item tipo/opciones/discriminación/P(G)/P(S), y revalida esas entradas y sus agregados al cargar el registry. Los refresh bloquean la Skill y la fila de parámetros en orden estable; el bulk comprueba que todos los IDs de skill existen. `ensure_params` no cachea defaults cuando no hay población activa. Tests de import/export y manipulación de provenance añadidos; pendientes de ejecución real.


### Concurrencia de refresh de priors BKT

El refresh bulk descubre las skills, bloquea las filas Skill ordenadas y solo entonces vuelve a consultar/derivar la población en una única lectura MVCC. No aplica `FOR UPDATE` a las filas Question: evita bloquear ediciones de contenido durante el cálculo. Si cambia el conjunto de skills entre la detección y la lectura, el refresh aborta para reintento; no persiste un conjunto parcial. El orden de locks es Skill padre → `skill_bkt_params`, compartido con la promoción inicial de calibración.


El collector no ofrece un modo de row-lock y no bloquea las filas Question. Los refresh de escritura serializan operaciones entre sí mediante el lock de Skill padre, y las evaluaciones/dry-run son lecturas no bloqueantes.


### Restore error propagation correction — 2026-11-30

`scripts/db_restore.sh` ya no silencia errores de `pg_restore`: filtra solo la advertencia de compatibilidad `transaction_timeout`, conserva `PIPESTATUS[0]` y aborta antes de la verificación SQL si el restore falla. La regresión automatizada está en `scripts/test_db_restore_error_handling.sh` y se ejecuta en el job backend de CI. **El test todavía no tiene resultado ejecutado**; el restore drill real y la validación de backups siguen pendientes. No ejecutar restore sobre producción para validar esta corrección.

QA-18: `NativeLifecycleTest.java` comprueba únicamente el ciclo de vida del Activity nativo; no equivale a recuperar estado JavaScript tras process death. El plugin de push nativo no está cableado: `usePushNotifications` es Web Push y no debe solicitarse `POST_NOTIFICATIONS` hasta que FCM y su flujo de consentimiento existan.
