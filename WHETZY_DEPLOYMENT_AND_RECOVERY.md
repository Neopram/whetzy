> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Despliegue y recuperación

Complementa [`docs/RUNBOOK.md`](docs/RUNBOOK.md) (828 líneas; no se sustituye). **Esta misión no desplegó nada ni tocó producción.**

## Diagrama 15 — CI/CD real y camino a producción

```mermaid
flowchart TD
    BR["Rama de trabajo"] --> PR["PR en borrador"]
    PR --> PREV["Cloudflare Pages preview<br/>rama.whetzy.pages.dev"]
    PR --> OWN{"Dueño fusiona<br/>ADR-45, solo el dueño"}
    OWN --> MS["master"]
    MS --> RW["Railway: build Dockerfile<br/>healthcheck /health 300 s<br/>reintentos x3"]
    MS --> CP["Cloudflare Pages<br/>npx tsc -b && vite build<br/>prerender dentro de vite build"]
    RW --> MIG["start.sh: alembic upgrade head,<br/>content_loader, bootstrap_owner"]
    MIG --> UP["gunicorn 2 workers"]
    UP --> HC["~1 min de 502/503 al cambiar<br/>medido el 2026-09-24"]
    CP --> CHK["node scripts/check-deployed.mjs<br/>PASS o no está hecho"]
    MS -.-> CM["Codemagic con tag v*<br/>android-release, ios-release bloqueado H.2"]
```

## Diagrama 16 — Fallo de despliegue y recuperación

```mermaid
flowchart TD
    D["Despliegue backend"] --> M{"migración o content_loader fallan?"}
    M -->|si| X["start.sh muere antes de servir"]
    X --> PRE{"pre-deploy configurado?<br/>BOOT_TASKS_IN_PREDEPLOY=1"}
    PRE -->|si| KEEP["la versión anterior sigue activa"]
    PRE -->|no| DOWN["el servicio queda caído hasta corregir<br/>restart ON_FAILURE x3"]
    M -->|no| OK["sirve, health /health"]
    OK --> BAD{"regresión funcional?"}
    BAD -->|si| REV["revertir en master (revert) o redeploy<br/>de la imagen anterior en Railway"]
    BAD -->|"datos dañados"| RST["db_restore.sh desde pg_dump<br/>un ensayo registrado: 2026-09-26"]
    REV --> DG["downgrade de Alembic solo si la migración<br/>es reversible, #409 se niega con revocadas"]
```

**Salvedades (Verificado/No verificado):** (1) el pre-deploy es un ajuste manual del dueño que **no** está en `railway.toml`; si está activo es **no verificado**; (2) los backups automáticos de Railway **no están en el repo** ni verificados; (3) `RUNBOOK.md:209` dice que `start.sh` hace `alembic stamp head`, pero `backend/scripts/` no contiene `stamp` (búsqueda del agente) — **Contradictorio**; (4) una migración con `CREATE INDEX CONCURRENTLY` (#408) debe ejecutarse fuera de transacción; está escrita para ello, no probada con volumen real.

## Lectura de subsistema

## 1. Construcción y arranque del backend

- Imagen en dos etapas sobre `python:3.12-slim`, sin digest: builder compila wheels (`Dockerfile:7-17`), runtime instala solo wheels (`Dockerfile:21-38`). `CONTENT_DIR=/app/content` (`Dockerfile:26`); el contenido se copia dentro de la imagen (`Dockerfile:46`). Usuario no root `app` (`Dockerfile:33`, `:49`).
- `HEALTHCHECK` de Docker: `curl /health` en `$PORT` (`Dockerfile:53-54`). `CMD bash scripts/start.sh` (`Dockerfile:56`).
- `backend/scripts/start.sh` aborta si faltan `DATABASE_URL` (`:14-17`) o `ENVIRONMENT` (`:20-23`).
- Si `BOOT_TASKS_IN_PREDEPLOY=1` y `alembic current` está en `(head)`, salta las tareas (`:30-31`); si no, ejecuta `boot_tasks.sh` (`:33`).
- `boot_tasks.sh` en orden: `alembic upgrade head` (`:26`), `python -m app.services.content_loader` (`:29`), `python -m app.services.bootstrap_owner` (`:32`), y `seed` que no bloquea (`:35`). Con `set -euo pipefail` (`:14`), los tres primeros son fatales.
- Arranque: `exec gunicorn app.main:app --workers 2 --worker-class uvicorn.workers.UvicornWorker --timeout 60` en `0.0.0.0:$PORT` (`backend/scripts/start.sh:46-51`). Cada worker arranca sus propios bucles de fondo (ver §5).
- `init_db()` (creación de tablas) solo con `ENVIRONMENT=development` (`backend/app/main.py:41-42`).
- `docker-compose.yml`: `api` ejecuta `scripts/start.sh` (`:35`), `ENVIRONMENT` por defecto `production` (`:37`), `SECRET_KEY` obligatoria (`:41`), y monta `./content` en `/app/content:ro` (`:47`).
- Contraste: `docs/RUNBOOK.md:209` dice que `start.sh` ejecuta `alembic stamp head` antes de `upgrade head`. En `backend/scripts/` no aparece `stamp` (búsqueda sin resultados) → no se cumple en el código leído.

## 2. Despliegue

- **Backend, Railway.** `railway.toml:2-3` (`builder = DOCKERFILE`, `dockerfilePath = Dockerfile`), `healthcheckPath = /health`, `healthcheckTimeout = 300` (`:6-7`), `restartPolicyType = ON_FAILURE`, máx. 3 reintentos (`:8-9`). El repo no declara rama ni fuente: `RUNBOOK.md:34` dice que despliega solo desde `master`; eso no se puede ver en el repo.
- **Pre-deploy de Railway.** `RUNBOOK.md:86-93` lo describe como ajuste manual del dueño (`bash scripts/boot_tasks.sh` + `BOOT_TASKS_IN_PREDEPLOY=1`). `railway.toml` no lo declara.
- **Frontend, Cloudflare Pages.** `infra/cloudflare.tf:5-14` declara el proyecto `whetzy`, `production_branch = master`, build `npm run build` en `frontend/`, salida `dist`. La conexión Git no aparece en el `.tf`. `RUNBOOK.md:3-9` documenta despliegue manual con `wrangler pages deploy … --branch main`.
- Verificación post-deploy: `frontend/scripts/check-deployed.mjs` (existe; `RUNBOOK.md:16-17`). Ningún workflow lo ejecuta. `scripts/smoke_post_deploy.sh` (manual; apunta por defecto a `api-production-9751.up.railway.app`, `:16`) tampoco aparece en `.github/`.
- **Móvil, Codemagic** (`codemagic.yaml`): `android-release` y `ios-release` se disparan con tags `v*` (`:47-52`, `:92-97`). `android-debug` es manual (`:135-138`). `ios-release` figura como BLOQUEADO por H.2 (`:82`).

## 4. Variables de entorno (solo nombres)

Obligatorias en producción según código, marcadas **[OBLIG]**.
- **Arranque:** **[OBLIG]** `DATABASE_URL` (`start.sh:14-17`; por defecto apunta a localhost, `config.py:53-55`), **[OBLIG]** `ENVIRONMENT` (`start.sh:20-23`), **[OBLIG]** `SECRET_KEY` (`config.py:130-154`: en producción ≥ 32 caracteres y no de ejemplo), `PORT` (`start.sh:38`), `BOOT_TASKS_IN_PREDEPLOY` (`start.sh:30`), `CONTENT_DIR` (`content_loader.py:34-40`).
- **Propietario:** `OWNER_EMAIL` y `OWNER_PASSWORD` van juntos; con una sola falla (`bootstrap_owner.py:52-55`; `config.py:243-244`).
- **Auth/red:** `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS`, `COOKIE_DOMAIN`, `COOKIE_SECURE`, `TRUST_PROXY_HEADERS` (`config.py:63-71`, `:48`), `TRUSTED_PROXY_HOPS`, `BACKEND_CORS_ORIGINS`, `DEFAULT_RATE_LIMIT`, `AUTH_RATE_LIMIT`, `DEBUG`, `API_V1_PREFIX`, `APP_NAME`.
- **Base de datos y caché:** `DATABASE_ECHO`, `DATABASE_POOL_SIZE`, `DATABASE_MAX_OVERFLOW`, `REDIS_URL` (declarada; el uso real no se verificó).
- **Correo:** `EMAIL_PROVIDER`, `RESEND_API_KEY`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS`, `EMAIL_FROM_ADDRESS`, `EMAIL_FROM_NAME`, `EMAIL_REPLY_TO`, `EMAIL_OUTBOX_DIR`. Producción sin proveedor se registra como error (`main.py:59-64`, `config.py:189-208`). **[OBLIG en la práctica]** `RESEND_API_KEY` o `SMTP_USER`+`SMTP_PASSWORD`.
- **Pagos:** `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_PLUS|PRO|CREATOR`, `STRIPE_SUCCESS_URL`, `STRIPE_CANCEL_URL` (`config.py:275-279`, `:352-353`). `PADDLE_WEBHOOK_SECRET` (si falta, `webhooks.py:119` lo registra como error), `PADDLE_API_KEY`, `PADDLE_ENVIRONMENT` (por defecto `sandbox`, `config.py:379`), `PADDLE_PRICE_*`, `PADDLE_CLIENT_TOKEN`, `PADDLE_VENDOR_ID`, `PADDLE_TAX_ID`, `PADDLE_PAYOUT_WEBHOOK_URL`, `PADDLE_WEBHOOK_TOLERANCE_SECONDS` (`config.py:372-400`). `REVENUECAT_WEBHOOK_AUTHORIZATION`, `REVENUECAT_ENTITLEMENT_PLUS|PRO` (`config.py:355-371`).
- **IA:** `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_BASE_URL`, `LLM_DAILY_CALL_LIMIT`, `LLM_FALLBACK_BASE_URL`, `LLM_FALLBACK_API_KEY`, `LLM_FALLBACK_MODEL` (`config.py:176-186`).
- **Observabilidad:** `SENTRY_DSN` (vacío = desactivado, `error_tracking.py:35-37`), `SENTRY_TRACES_SAMPLE_RATE`, `OTEL_SERVICE_NAME`, `OTEL_EXPORTER_OTLP_ENDPOINT` (vacío = consola, `telemetry.py:54-71`), `METRICS_ENABLED` (`config.py:220-226`), `ANALYTICS_EVENTS_RETENTION_DAYS`.
- **Otras:** `CONTENT_ADMIN_KEY`, `OB_SIGNING_PRIVATE_KEY`, `OB_SIGNING_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_PUBLIC_KEY`, `VAPID_EMAIL`, `PUSH_MAX_SUBSCRIPTIONS_PER_USER`, `FRONTEND_BASE_URL`, `API_PUBLIC_BASE_URL`, `OAUTH_REDIRECT_BASE_URL`, `GITHUB_CLIENT_ID|SECRET`, `GOOGLE_CLIENT_ID|SECRET`, `APPLE_CLIENT_ID|TEAM_ID|KEY_ID|PRIVATE_KEY` (`config.py:231-272`, `:349-350`).
- **Flags de producto** (`config.py`): `REACTIVATION_EMAILS_ENABLED`, `NEWSLETTER_MONTHLY_ENABLED`, `CREATOR_PLAN_REQUIRED`, `REFERRALS_PAUSED`, `CERTIFICATION_PAYWALL`, `FREE_DAILY_QUOTA_ENABLED`, `MOCK_EXAM_RESERVED_POOL_ENABLED`, `ANNUAL_PLAN_ENABLED`, `INSTRUCTOR_MARKETPLACE_ENABLED`, `PUBLIC_PROFILES_ENABLED`.
- **Leídas fuera de `Settings`:** `ANTIFRAUD_SALT` (`services/antifraud.py:27`, con valor por defecto en código), `APP_START_TIME` y `RAILWAY_DEPLOYMENT_ID` (`endpoints/admin.py:1485-1486`), `TZ` no aparece.
- **Frontend (build):** `VITE_API_URL` (`frontend/src/services/api.ts:54`), `VITE_FEEDBACK_EMAIL` (`ProfileScreen.tsx:160`). `infra/cloudflare.tf:19` define `VITE_API_BASE_URL`, que el código no lee.
- **Scripts y CI:** `WHETZY_E2E_DATABASE_URL`, `WHETZY_E2E_PERMITIR_RESET`, `WHETZY_CI_LIMITE_S`, `WHETZY_NIVEL2`, `WHETZY_PYTHON`, `WHETZY_CI_LOG_HECHO`, `PW_CHROMIUM_EXECUTABLE` (`ci_local.sh`, `pre-push`); `WHETZY_REPO|API|WEB` (`scripts/estado.py:36-38`); `QA_EMAIL`, `QA_PASSWORD`, `API_BASE` (`smoke_post_deploy.sh`); `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_NAME`, `PGPASSWORD` (`db_*.sh`).

## 6. Backups y recuperación

- `scripts/db_backup.sh`: `pg_dump --format=custom --compress=9 --no-acl --no-owner` (`:33-42`). Por defecto `localhost:5433` (`:20-21`). No hay programación en el repo ni en `.github/`.
- `scripts/db_restore.sh`: `pg_restore` con `|| true` (`:38-45`), así que sus errores no cortan el script. La verificación es un `SELECT COUNT(*) FROM users` (`:48-53`).
- `scripts/db_restore_test.sh`: hace backup, restaura en una BD efímera, compara conteos de 6 tablas (`:61-73`) y comprueba que un dump truncado de 512 bytes se rechaza (`:84-103`). Al final escribe una fila en `docs/restore_log.md` (`:105-114`). El rechazo depende de que falle el `SELECT` final de `db_restore.sh`.
- Evidencia de prueba: `docs/restore_log.md:5` tiene una sola fila, de 2026-09-26, «6/6, yes, automated drill». No hay job de CI que lo ejecute.
- Recuperación de despliegue: si la migración o el contenido fallan, `start.sh` muere antes de servir (`backend/scripts/start.sh:3-10`, `boot_tasks.sh:3-8`). Con pre-deploy, la versión anterior sigue activa (`boot_tasks.sh:4-7`).
- Backups de producción en Railway: no hay configuración en el repo. NO VERIFICADO.

## 7. Observabilidad

- **Logs:** JSON a stdout con `request_id` y `user_id` (`backend/app/core/logging.py:46-71`). Línea de acceso por petición con `X-Request-ID` (`logging.py:89-117`).
- **Trazas:** OpenTelemetry con OTLP gRPC si hay endpoint, consola si no (`backend/app/core/telemetry.py:54-71`). Instrumenta FastAPI y SQLAlchemy (`:76-90`). Desactivado en `ENVIRONMENT=test` (`:34-36`).
- **Sentry (solo backend):** `error_tracking.py:35-51`, `send_default_pii=False`. Muestreo 0.1 fuera de dev (`:42-43`, `config.py:226`). `set_user_context` manda id, y email solo si se pasa (`error_tracking.py:61-75`). No hay SDK de Sentry en `frontend/src`.
- **PostHog:** no aparece en `backend/app` ni en `frontend/src`. La analítica es propia: `services/analytics.py:45` (`track`), tabla `analytics_events` (`models/analytics.py:23-24`), retención configurable (`periodic.py:368-375`).
- **Telemetría de LLM:** tabla `llm_calls`, sin texto ni persona (`services/ai/telemetry.py:1-12`), tope de 200 registros en vuelo (`:88`), vaciado de 5 s al apagar (`:89`; `main.py:86-88`).
- **Métricas:** Prometheus en `/metrics`, sin autenticación (`main.py:184`; `core/metrics.py:28-39`, `:49`, `:88-93`). Activable con `METRICS_ENABLED`.
- **Health:** `/` (`main.py:155-157`), `/health` (`:160-162`, no toca la BD), `/health/live` (`:165-168`), `/health/ready` (`:171-181`, `SELECT 1` y 503 si falla). Railway y el Dockerfile usan `/health` (`railway.toml:6`, `Dockerfile:54`).
- **Alertas:** no hay reglas en el repo. `docs/RUNBOOK.md:732-734` dice que no hay alerting de Prometheus y que Railway da uptime básico.
- **Estado manual:** `scripts/estado.py` consulta GitHub, Railway y Cloudflare (`:36-45`, `:274`, `:291`). No lo llama ningún workflow.

## 8. Infraestructura como código (`infra/*.tf`)

- `infra/main.tf:2-22`: Terraform ≥ 1.6, providers `railway ~> 0.3` y `cloudflare ~> 4.0`, estado remoto en Terraform Cloud (org `whetzy`, workspace `whetzy-production`). Tokens desde variables (`:26-32`).
- `infra/railway.tf`: solo `railway_variable` (`:15-97`): `ENVIRONMENT=production`, `SECRET_KEY`, `GROQ_API_KEY`, `STRIPE_*`, `CONTENT_ADMIN_KEY`, `SENTRY_DSN`, `VAPID_*`, `TRUST_PROXY_HEADERS=true`, `DEBUG=false`. Declara explícitamente que no crea BD ni Redis (`:3-5`). No están `DATABASE_URL`, `OWNER_*`, `PADDLE_*` ni `OTEL_*`.
- `infra/cloudflare.tf`: proyecto Pages (`:5-24`), DNS `@` y `www` proxied y `api` sin proxy hacia `api-production-9751` (`:29-56`), dominios Pages (`:60-72`), regla de cabeceras de seguridad (`:76-111`).
- Contrastes con `docs/RUNBOOK.md`:
  - `cloudflare.tf:53` apunta `api` a `api-production-9751`; `RUNBOOK.md:394-395` y `:455` dicen que `api.whetzy.com` es el dominio desde 2026-10-17.
  - `cloudflare.tf:20` fija `NODE_VERSION=20`; `ci.yml:107` usa Node 22.
  - `cloudflare.tf:79` describe «CSP frame-ancestors», pero la regla (`:83-110`) no define CSP.
- `infra/variables.tf` y `infra/outputs.tf` solo declaran variables y dos salidas.

## NO VERIFICADO

- Estado real de Railway: variables puestas, fuente y rama, pre-deploy activado, backups de Postgres. No hubo acceso a red ni a la API.
- Estado de los runners de GitHub Actions. `CLAUDE.md` afirma que no reciben runner desde 2026-10-01; no se comprobó.
- Si `core.hooksPath` apunta a `.githooks` en un clon; es config local.
- Conexión Git de Cloudflare Pages y de Codemagic; el estado aplicado de Terraform.
- Valores de producción (`OTEL_EXPORTER_OTLP_ENDPOINT`, `SENTRY_DSN`, `RESEND_API_KEY`…). `frontend/.env.production` no se leyó.
- No leídos: `services/stripe_service.py` (`verify_webhook`), `services/paddle_billing.py`, `services/economy.py` (si `REFERRALS_PAUSED` se aplica dentro del bucle), `account_deletion.purge_due`, `learning_rewards.award_recently_active`, `services/email.py` (`describe_config`), `scripts/test_migration_data.py`, `docs/RUNBOOK.md` (sección de rollback).
- Uso real de `REDIS_URL` en el código.
- Build de la imagen Docker y ejecución de los workflows: no se corrió nada.
- Si `/metrics` está protegido por red en producción.


## Cómo recuperarse según el fallo (pasos concretos)

| Situación | Acción | Quién |
|---|---|---|
| Migración que falla en el arranque | Ver logs de Railway; corregir en una rama; no ejecutar SQL a mano en producción sin copia | Dueño |
| Producción cae tras fusionar | Revertir el merge en `master` con un PR de revert (nunca forzar) | Dueño |
| Pérdida de datos | `scripts/db_restore.sh` desde un `pg_dump` (`db_backup.sh`); comprobar con `db_restore_test.sh` en una base efímera | Dueño |
| Fuga de la clave `X-Admin-Key` | Rotar `CONTENT_ADMIN_KEY` en Railway; revisar logs `admin_key_ok/rejected` | Dueño |
| Fuga de la clave de Groq | Rotar `GROQ_API_KEY` (H.12 del ledger) | Dueño |
| Rama o PR cerrado que se necesita | `git fetch origin <rama>` y reabrir el PR (ver Inventario §6) | Cualquiera con acceso |


## D12 — resiliencia de nuevas capacidades

El catálogo `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md` establece D12 como dominio transversal. Los servicios actuales siguen siendo el baseline; una nueva capacidad no justifica por sí sola una cola, base de datos o proveedor. Exigir ADR, coste, backup/restore probado, RPO/RTO, monitorización, degradación segura y rollback. Este documento sigue siendo un snapshot del entorno observado en 2026-11-02, no un estado de despliegue actual.


## Gate de operación y recuperación — 2026-11-29

La orden evolutiva y los criterios por dimensión están en docs/FINAL_EXECUTION_PROTOCOL.md; la deuda priorizada, en docs/TECHNICAL_DEBT_REGISTER_2026-11-29.md. Este documento contiene snapshots de infraestructura anteriores: no tratar una URL, variable, health o alerta histórica como estado actual sin comprobarlo en el entorno autorizado.

El nuevo timeout de frontend (30/45/60 s) limita la espera del cliente, pero no demuestra cancelación o timeout en DB, proveedor, worker ni tarea. Una mutación con resultado incierto requiere reconciliación e idempotencia; no repetir automáticamente.

El release continúa bloqueado hasta CI con runner/steps reales, migraciones validadas en DB desechable, sandbox payments, E2E, security review, backup/restore, rollback, staging smoke, observabilidad y aprobación del Owner. No ejecutar operaciones productivas desde esta PR.
