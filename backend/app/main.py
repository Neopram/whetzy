"""FastAPI application entry point."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import api_router
from app.core.background import cancel_background_tasks, track_background_task
from app.core.config import settings
from app.core.csrf import CSRFOriginMiddleware
from app.core.db import close_db, get_db, init_db
from app.core.error_tracking import configure_sentry
from app.core.logging import RequestIDMiddleware, configure_logging
from app.core.admin_failure_audit import AdminFailureAuditMiddleware
from app.core.metrics import MetricsMiddleware, metrics_endpoint
from app.core.security_middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.core.telemetry import configure_telemetry

configure_logging(level=logging.DEBUG if settings.DEBUG else logging.INFO)
configure_telemetry(settings.OTEL_SERVICE_NAME, settings.OTEL_EXPORTER_OTLP_ENDPOINT)
configure_sentry(
    dsn=settings.SENTRY_DSN,
    environment=settings.ENVIRONMENT,
    traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,
)
logger = logging.getLogger("whetzy")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    import asyncio

    logger.info("Starting %s (env=%s, debug=%s)", settings.APP_NAME, settings.ENVIRONMENT, settings.DEBUG)
    background_tasks: set[asyncio.Task[Any]] = set()
    if settings.ENVIRONMENT == "development":
        await init_db()
        logger.info("Development mode: ensured all tables exist")

    from app.core.db import AsyncSessionLocal
    from app.ml.registry import registry
    from app.services import email as email_svc
    from app.services.account_deletion import account_purge_loop
    from app.services.ai import rag
    from app.services.economy import referral_program_loop
    from app.services.job_worker import job_worker_loop
    from app.services.periodic import periodic_jobs_loop

    # Si el correo no sale, que se sepa al arrancar y no cuando alguien pierda
    # su cuenta. En produccion es un error, no un aviso (ledger H.30).
    _correo = email_svc.describe_config()
    if _correo["configured"]:
        logger.info("Email: proveedor %s, remitente %s", _correo["provider"], _correo["from"])
    elif settings.ENVIRONMENT == "production":
        logger.error(
            "email_not_configured — verificacion de cuenta y reset de contrasena NO "
            "se envian; se escriben en el log y se pierden. Define RESEND_API_KEY "
            "(o SMTP_USER y SMTP_PASSWORD). Ledger H.30"
        )
    else:
        logger.info("Email: sin proveedor, los mensajes van al log (entorno %s)", settings.ENVIRONMENT)

    track_background_task(background_tasks, rag.build_bg(AsyncSessionLocal), name="rag-index-build")
    logger.info("RAG: background index build scheduled")
    track_background_task(background_tasks, registry.load(), name="dkt-registry-load")
    logger.info("DKT registry: background model load scheduled")

    # G1 (BUILD-08): per-skill BKT parameters. They live in the database and
    # are loaded into the engine's registry, so `get_params` returns the
    # skill's own prior instead of the shared default.
    from app.services.engine.bkt_params import load_registry as load_bkt_registry
    from app.services.quiz import bkt as bkt_model

    async def _load_bkt_parameters() -> None:
        async with AsyncSessionLocal() as session:
            await load_bkt_registry(session, bkt_model)

    track_background_task(background_tasks, _load_bkt_parameters(), name="bkt-parameters-load")
    logger.info("BKT parameters: registry load scheduled")
    track_background_task(background_tasks, job_worker_loop(AsyncSessionLocal), name="job-worker")
    logger.info("Job worker: background poll loop started")
    track_background_task(background_tasks, account_purge_loop(AsyncSessionLocal), name="account-purge")
    logger.info("Account purge: background loop started (19.12, every 6 h)")
    track_background_task(background_tasks, referral_program_loop(AsyncSessionLocal), name="referral-program")
    logger.info("Referrals: background loop started (ADR-35, every 6 h)")

    # Recordatorio de renovación, reactivación y liquidación del día 15. Antes la
    # liquidación iba con APScheduler, que no está instalado: nunca se programó.
    track_background_task(background_tasks, periodic_jobs_loop(AsyncSessionLocal), name="periodic-jobs")
    logger.info("Periodic jobs: background loop started (every hour)")

    try:
        yield
    finally:
        logger.info("Shutting down %s", settings.APP_NAME)
        try:
            # Stop producers/workers before flushing telemetry and closing their DB pool.
            await cancel_background_tasks(background_tasks)
        finally:
            from app.services.ai import telemetry

            try:
                await telemetry.drain()  # las llamadas LLM en vuelo aún necesitan la base
            finally:
                await close_db()


app = FastAPI(
    title=settings.APP_NAME,
    description="Adaptive learning platform backend — Python to AI Engineering.",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan,
)

# S.13: con cookie de sesión, solo los orígenes de CORS pueden cambiar estado.
# Va antes que CORS en el código, así que queda por dentro: el 403 sale con las
# cabeceras de CORS que correspondan y los preflight no llegan aquí.
app.add_middleware(
    CSRFOriginMiddleware,
    allowed_origins=settings.active_cors_origins,
    # 19.2: el form_post de Sign in with Apple (ver csrf.py).
    exempt_posts=[f"{settings.API_V1_PREFIX}/auth/oauth/apple/callback"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.active_cors_origins,  # 22.2: sin loopback en produccion
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus RED metrics (outermost so it captures total latency).
if settings.METRICS_ENABLED:
    app.add_middleware(MetricsMiddleware)

# ASVS 5.0 (L2): per-IP anti-automation + hardened security response headers.
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    RateLimitMiddleware,
    default_limit=settings.DEFAULT_RATE_LIMIT,
    auth_limit=settings.AUTH_RATE_LIMIT,
)
app.add_middleware(
    SecurityHeadersMiddleware,
    enable_hsts=settings.ENVIRONMENT != "development",
)
# Outermost user middleware: persist admin 5xx evidence in a fresh DB transaction.
app.add_middleware(AdminFailureAuditMiddleware)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Never echo the request body — it may contain passwords or PII (ASVS V7.1).
    # `exc.errors()` sí lo hacía: cada error lleva `input` (el valor enviado, una
    # contraseña corta incluida) y `ctx`, que con un `ValueError` de un validador
    # no se serializa y convertía el 422 en un 500 (2026-10-02).
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": [
                {"type": e.get("type"), "loc": list(e.get("loc", ())), "msg": e.get("msg")}
                for e in exc.errors()
            ]
        },
    )


@app.get("/", tags=["health"])
async def root() -> dict[str, str]:
    return {"name": settings.APP_NAME, "status": "ok", "version": "1.0.0"}


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/health/live", tags=["health"])
async def health_live() -> dict[str, str]:
    """Liveness probe — returns 200 as long as the process is running."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def health_ready(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Readiness probe — verifies the DB connection before accepting traffic."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not ready",
        ) from exc
    return {"status": "ready"}


app.add_route("/metrics", metrics_endpoint, include_in_schema=False)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
# Force redeploy
