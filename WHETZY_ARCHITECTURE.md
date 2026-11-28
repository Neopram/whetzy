> **Generado el 2026-11-02** sobre `origin/master` = `7b145b8f` (Misión final de documentación). Punto de entrada: [`WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md`](WHETZY_COMPLETE_TECHNICAL_HANDBOOK.md). Etiquetas: **Verificado** (lo observé en esta misión: lectura de código o comando), **Parcialmente verificado**, **No verificado**, **Obsoleto**, **Contradictorio**. Los apartados «Lectura de subsistema» proceden de un agente de lectura (Haiku 5.5, solo lectura) cuyas afirmaciones clave contrasté por muestreo; lo no contrastado figura en su sección *NO VERIFICADO*.

# WHETZY — Arquitectura

Documento complementario de [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (que no se reemplaza). Aquí se describe **lo que el código hace hoy**, con diagramas que representan el comportamiento real y marcan lo apagado o a medio hacer.

## 1. Resumen en una página

| Capa | Tecnología (observada) | Dónde |
|---|---|---|
| Frontend web y apps | React 19 + Vite + TypeScript, Zustand, i18next ES/EN; Capacitor para Android/iOS; enrutado manual por ruta en `frontend/src/App.tsx` (no se usa React Router aunque la dependencia está declarada) | Cloudflare Pages (`whetzy.com`) |
| API | FastAPI + SQLAlchemy 2.0 async; prefijo `/api/v1` (`backend/app/api/v1/router.py`) | Railway (`api.whetzy.com`), 2 workers de gunicorn (`backend/scripts/start.sh:46-51`) |
| Base de datos | PostgreSQL; migraciones Alembic (76 lineales, una cabeza `20261101_llm_calls`, ver [`WHETZY_DATABASE_AND_MIGRATIONS.md`](WHETZY_DATABASE_AND_MIGRATIONS.md)) | Railway |
| Contenido | Ficheros en `content/` copiados a la imagen y cargados por `content_loader` en cada arranque | repo |
| LLM | Groq, modelo `qwen/qwen3.8-27b` (tutor y generación), con cadena primario → respaldo → `NullProvider` | `backend/app/services/ai/provider.py` |
| Pagos | Paddle Billing (web, vivo); RevenueCat (esqueleto); Stripe (residual) | `backend/app/api/v1/endpoints/{webhooks,billing}.py` |
| Observabilidad | Logging JSON, `/metrics` Prometheus, Sentry (desactivado con `SENTRY_DSN=""`), PostHog (analítica del dueño) | ver [`WHETZY_DEPLOYMENT_AND_RECOVERY.md`](WHETZY_DEPLOYMENT_AND_RECOVERY.md) |

**Verificado:** monolito (ADR-1, `docs/DECISIONS.md:3`); no hay colas externas: los trabajos de fondo son bucles asyncio dentro del proceso API (ver [`WHETZY_AUTOMATIONS_AND_JOBS.md`](WHETZY_AUTOMATIONS_AND_JOBS.md)).

## 2. Diagrama 1 — Arquitectura general (real)

```mermaid
flowchart LR
    subgraph Cliente
      WEB["Web SPA<br/>whetzy.com"]
      APP["Apps Capacitor<br/>Android / iOS"]
    end
    CF["Cloudflare Pages<br/>estático + prerender"]
    subgraph Railway
      API["FastAPI x2 workers<br/>gunicorn + uvicorn"]
      LOOPS["Bucles de fondo<br/>por worker"]
      PG[("PostgreSQL")]
    end
    GROQ["Groq LLM"]
    PADDLE["Paddle MoR"]
    RC["RevenueCat<br/>esqueleto 503 sin clave"]
    STRIPE["Stripe<br/>residual"]
    MAIL["Resend / SMTP<br/>o log-only"]
    OAUTH["GitHub / Google / Apple"]
    WEB --> CF
    APP --> CF
    WEB -->|"/api/v1 cookies + Bearer"| API
    APP -->|"/api/v1"| API
    API --> PG
    LOOPS --> PG
    API --> GROQ
    API --> MAIL
    API <--> OAUTH
    PADDLE -->|"webhook firmado"| API
    RC -.->|"sin configurar"| API
    STRIPE -.->|"sin llamador en el front"| API
```

Las líneas punteadas son rutas que existen en el código pero no están activas en producción (**Verificado** por lectura de `billing.py:149-191` y `lib/billing/index.ts`; el estado real de las variables de Railway **no está verificado**: no se leyeron).

## 3. Diagrama 2 — Frontend → API → servicios → BD

```mermaid
flowchart TD
    UI["Pantalla React<br/>frontend/src/pages/*"] --> SVC["services/api.ts<br/>2120 líneas, cliente único"]
    SVC -->|"fetch credentials include"| MW["Middlewares<br/>CSRF Origin, rate limit, cabeceras, logging"]
    MW --> RT["Router /api/v1<br/>endpoints/*.py"]
    RT --> DEP["Dependencias<br/>get_current_user, require_tier, require_owner"]
    DEP --> SRV["services/*<br/>reglas de negocio"]
    SRV --> ENG["services/engine/*<br/>BKT, FSRS, Elo, evidencia"]
    SRV --> ORM["SQLAlchemy 2.0 async<br/>models/*"]
    ORM --> PG[("PostgreSQL")]
    SRV --> EXT["Proveedores externos<br/>Groq, Paddle, correo"]
```

Orden real de middlewares y montaje: `backend/app/main.py` (CSRF en `:105-110`, límite de tasa `:125-129`, HSTS `:132`, `/metrics` sin autenticación `:184`).

## 4. Arranque y ciclo de vida del proceso

**Verificado** (`backend/scripts/start.sh`, `boot_tasks.sh`, `main.py:68-81`):

```mermaid
flowchart TD
    A["Contenedor arranca<br/>scripts/start.sh"] --> B{"DATABASE_URL y ENVIRONMENT definidos?"}
    B -->|no| X["aborta"]
    B -->|si| C{"BOOT_TASKS_IN_PREDEPLOY=1 y alembic en head?"}
    C -->|si| E["salta tareas de arranque"]
    C -->|no| D["boot_tasks.sh: alembic upgrade head,<br/>content_loader, bootstrap_owner, seed"]
    D -->|"fallo en las tres primeras"| X
    D --> E
    E --> F["gunicorn 2 workers, timeout 60"]
    F --> G["lifespan: rag.build_bg, registry.load,<br/>job_worker_loop, account_purge_loop,<br/>referral_program_loop, periodic_jobs_loop"]
```

Dos workers implican **dos copias de cada bucle**; un lock consultivo de Postgres deja pasar a una por vuelta (`periodic_jobs_loop` 290304, `referral_program_loop` 290303, `account_purge_loop` 290305). En el snapshot de `master` de 2026-11-02, los contadores de rate limit y los nonces HMAC no tenían estado compartido. **Cambio propuesto solo en PR #488 (rama actual, no fusionado ni desplegado):** rate limit, anti-replay y cuota LLM pasan a operaciones atómicas PostgreSQL; la migración `20261128_shared_controls` aún no se ha ejecutado en producción y las pruebas multi-pool no se han podido ejecutar. Ver [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md) y `docs/TRANSFORMATION_RECONCILIATION_2026-11-28.md`.

## 5. Entornos y diferencias

La tabla completa de diferencias `ENVIRONMENT=production` frente a `development` está en [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md#8-diferencias-entre-environmentproduction-y-development). **Hecho relevante (comunicado por el dueño, no verificable desde el repo):** en Railway no está fijado `ENVIRONMENT=production`; el dueño se comprometió a fijarlo. Hasta entonces el código se comporta como `development` en lo que depende de esa variable (por ejemplo, `init_db()` crea tablas, `oauth` permite el proveedor `test`, CORS conserva localhost). `start.sh` aborta si falta `ENVIRONMENT`, por lo que la variable existe con algún valor; **cuál es: no verificado**.

## 6. Flujos transversales documentados en otros ficheros

| Flujo | Documento |
|---|---|
| Autenticación, autorización, sesiones | [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md) §Diagramas |
| Alta, suscripción, créditos, reembolsos, ciclo de vida de la cuenta | [`WHETZY_BUSINESS_LOGIC.md`](WHETZY_BUSINESS_LOGIC.md) |
| Motor académico, tutor IA, credenciales | [`WHETZY_ACADEMIC_ENGINE.md`](WHETZY_ACADEMIC_ENGINE.md) |
| Trabajos de fondo | [`WHETZY_AUTOMATIONS_AND_JOBS.md`](WHETZY_AUTOMATIONS_AND_JOBS.md) |
| CI/CD, ramas y PR, despliegue y recuperación | [`WHETZY_DEPLOYMENT_AND_RECOVERY.md`](WHETZY_DEPLOYMENT_AND_RECOVERY.md) |
| Command Center (administración) | [`WHETZY_BACKEND_MAP.md`](WHETZY_BACKEND_MAP.md#4-administración-y-command-center) |

## 7. Límites arquitectónicos conocidos (Verificado salvo indicación)

1. **Estado compartido — diferencia por revisión:** el snapshot base (2026-11-02) tenía rate limit y nonces en memoria por worker. La rama del PR #488 introduce PostgreSQL compartido para nonce HMAC, cuota diaria LLM y rate limit, y deja Redis opcional solo para desarrollo local. Esta solución aún no está fusionada, probada ni desplegada; no asumir que producción la ejecuta. El valor real de `REDIS_URL` en Railway no se ha inspeccionado.
2. **Bucles dentro del API:** un despliegue o reinicio los interrumpe; no hay cola persistente salvo la tabla `jobs`, que ningún código del repo alimenta (ver Automatizaciones).
3. **Despliegue = migración:** `alembic upgrade head` corre en el arranque (o pre-deploy si el dueño lo configuró); una migración lenta retrasa el servicio (ver riesgos en [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md)).
4. **Dos «verdades» de despliegue:** Railway despliega desde `master` (documentado en `docs/RUNBOOK.md:34`, no visible en el repo) y Cloudflare publica `master` a producción; cada rama genera un preview.


## Addendum de transformación — 2026-11-28 (rama #488)

Este documento conserva como referencia histórica el snapshot generado el 2026-11-02 sobre `7b145b8f`; sus conteos, cabeza Alembic y observaciones describen aquella revisión y no deben interpretarse como estado del commit actual.

La rama `feat/whetzy-reconciled-transform-2026-11-28` propone tres controles compartidos sobre PostgreSQL: anti-replay HMAC (hash SHA-256 del nonce), cuota diaria LLM y rate limit por ventanas con clave HMAC. `backend/alembic/versions/20261128_shared_controls.py` agrega las tablas. `docker-compose.yml` ya no arranca Redis y `REDIS_URL` queda vacío por defecto. El adaptador Redis solo puede activarse explícitamente en desarrollo local.

**Estado de verificación:** código y tests escritos; no ejecutados de forma verificable. Los runners de GitHub Actions consultados terminaron con `steps=[]`, por lo que no existe resultado funcional. No se ha aplicado migración ni se ha consultado Railway. El `master` y la producción no han cambiado.
