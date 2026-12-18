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

Dos workers implican **dos copias de cada bucle**; un lock consultivo de Postgres deja pasar a una por vuelta (`periodic_jobs_loop` 290304, `referral_program_loop` 290303, `account_purge_loop` 290305). Lo que **no** tiene lock compartido: los contadores de límite de tasa y el almacén de nonces HMAC (en memoria por proceso) — ver [`WHETZY_SECURITY_AUDIT.md`](WHETZY_SECURITY_AUDIT.md).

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

1. **Estado por proceso:** límite de tasa (`InMemoryRateLimiter`, `rate_limiter.py:60-79`) y nonces HMAC; con 2 workers el límite efectivo se duplica. Redis opcional (`REDIS_URL`); si en producción existe es **no verificado**.
2. **Bucles dentro del API:** un despliegue o reinicio los interrumpe; no hay cola persistente salvo la tabla `jobs`, que ningún código del repo alimenta (ver Automatizaciones).
3. **Despliegue = migración:** `alembic upgrade head` corre en el arranque (o pre-deploy si el dueño lo configuró); una migración lenta retrasa el servicio (ver riesgos en [`WHETZY_OPEN_RISKS.md`](WHETZY_OPEN_RISKS.md)).
4. **Dos «verdades» de despliegue:** Railway despliega desde `master` (documentado en `docs/RUNBOOK.md:34`, no visible en el repo) y Cloudflare publica `master` a producción; cada rama genera un preview.

---

## Addendum 2026-11-29 — arquitectura cognitiva objetivo

Whetzy Cognitive Engine (WCE) se define como evolución futura en docs/WHETZY_COGNITIVE_ENGINE_ARCHITECTURE_2026-11-29.md. Este documento sigue describiendo arquitectura observada en su corte original. WCE no está implementado ni activo; BKT/FSRS/Elo/IRT existentes permanecen como baseline y cualquier transición requiere modo sombra, evaluación y aprobación.



## Product-wide architecture scope — 2026-11-29

The fifteen-domain capability catalog is maintained in `docs/WHETZY_WORLD_CLASS_CAPABILITY_CATALOG_2026-11-29.md`. It is a logical capability map, not an instruction to create fifteen services. Keep the existing modular architecture as baseline; introduce a new bounded context, datastore, queue or provider only after a documented need, ADR, security/privacy review, migration/rollback plan and operating-cost analysis.


## Snapshot de arquitectura observada — 2026-11-30 (PR #489)

Este addendum supersede cualquier dato operativo o de esquema de la fotografía del 2026-11-02 cuando exista diferencia. El diagrama general de módulos se mantiene, pero la punta de código fuente y los controles descritos han evolucionado.

| Área | Estado en el árbol de trabajo | Límite que no debe confundirse |
|---|---|---|
| Frontend | React/TypeScript/Vite; ES/EN; clientes API con deadlines; runtimes locales Python/Pyodide, SQL/sql.js y JavaScript Worker dedicado | El Worker JS tiene CSP de respuesta y retorno por MessagePort. No es una VM ni un aislamiento fuerte demostrado; no publicar secretos al ejercicio |
| Proyectos | SQL verificado por un servicio aislado en servidor; Python/JavaScript se ejecutan localmente | `passed=true` del navegador no concede progreso para Python/JS; esos pasos permanecen sin verificación de servidor |
| Motor académico | BKT, FSRS, Elo, Placement CAT/EAP, snapshots y replay versionados; calibración BKT dry-run-first | Replay prueba consistencia con snapshots persistidos, no exhaustividad del pool vivo ni resistencia a un administrador que reescriba la BD |
| Backend y jobs | FastAPI/SQLAlchemy/PostgreSQL; worker con claim UUID, lease, heartbeat y fencing; timeouts y estado `outcome_unknown` | El worker no vuelve a encolar automáticamente side-effects inciertos; varios handlers siguen deshabilitados. `run_payouts` prepara filas, no transfiere fondos |
| Pagos | Paddle es el rail web elegido; conflictos entre rails se almacenan en ledger mínimo y pasan a revisión Owner | Stripe heredado está desactivado por defecto; RevenueCat no se activa hasta compras en apps. No se verificaron claves/estado productivo ni operaciones externas |
| Auditoría y privacidad | `admin_action_log` para acciones exitosas; `admin_action_failures` para excepciones y HTTP 5xx de rutas admin, sesión independiente, retención 90 días | No cubre todos los 4xx ni cada error externo. TTL del evento exitoso y decisiones legales siguen pendientes |
| Migraciones | 94 archivos Alembic fuente; cadena actual termina en `20261130_admin_failure_audit` | El test estático espera esa punta, pero no se ha ejecutado. PostgreSQL deployed `alembic_version` permanece desconocido |

### Evidencia exacta de CI de este corte

PR #489 está OPEN / DRAFT / unmerged. En el SHA `9e5c522cf0b5a5a329e2998653ba30528944ec00`, run [46365686879](https://github.com/Neopram/whetzy/actions/runs/46365686879) terminó los cuatro jobs en 1–2 segundos con `runner_id=0`, runner vacío y `steps=[]`. No hubo checkout, build ni tests. No se clasifica como PASS ni como fallo funcional del código.

### Estado de entorno y autorización

El repositorio remoto informa `master.protected=false`. La conexión no pudo leer branch protection y el endpoint de rulesets devuelve una restricción de plan/repositorio privado. No se ha modificado plan, visibilidad, protección, `master`, producción o base desplegada. Este documento describe código de rama, no garantiza que sus cambios estén desplegados.


## Estado de arquitectura — reconciliación de corte 2026-11-30

**Corte de código:** `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2` (PR #489, rama feature, no integrado). Este addendum supersede la fila de pagos, la punta de migraciones y la descripción de workers de la fotografía de noviembre 2.

- El árbol de la rama contiene 94 archivos Alembic y su punta fuente es `20261130_admin_failure_audit`, después de `20261130_provider_event_log` y `20261130_job_claim_token`. El test AST/ScriptDirectory apunta a esa punta. No se han ejecutado Alembic heads ni migraciones PostgreSQL; no se conoce aquí el `alembic_version` desplegado.
- Pago web: Paddle. Stripe está en modo legacy y deshabilitado por defecto por `STRIPE_LEGACY_BILLING_ENABLED=false`. RevenueCat sigue inactivo hasta activar compras de tiendas. No se han inspeccionado secretos/variables productivas ni ejecutado transacciones externas.
- El runtime JavaScript activo es `/js-worker.js`, no el Blob Worker de las fotografías anteriores. Tiene CSP propia, retorno por MessagePort y límites a conexiones/importaciones/workers hijos. Python y SQL continúan cargándose localmente; CSP no los convierte en una VM.
- Proyectos: SQL tiene verificación en servidor. Python/JavaScript son ejercicios locales y el backend no concede progreso por `passed=true` del navegador.
- El worker persistente usa claim UUID, heartbeat, lease y fencing; efectos externos inciertos se marcan para reconciliación manual, no se reencolan automáticamente. `run_payouts` prepara filas, no ejecuta transferencias. El marketplace/payout permanece desactivado.
- Auditoría: `admin_action_log` registra acciones exitosas; `admin_action_failures` persiste excepciones/HTTP 5xx administrativas en una transacción independiente y tiene purga a 90 días. No cubre cada 4xx ni todos los errores de proveedores.

**Validación:** run [46366111315](https://github.com/Neopram/whetzy/actions/runs/46366111315) corresponde al SHA `1fb31fa5e7bc00bd0a44bb32b342b7d93aa47af2`; backend, frontend, E2E y Android acabaron sin runner (`runner_id=0`, `steps=[]`). No hubo checkout, compilación ni tests. La implementación descrita en esta rama no equivale a despliegue o aceptación.
