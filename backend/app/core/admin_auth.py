"""Autenticación HMAC de las peticiones de administración por script (22.15 fase 3; H2, auditoría 2026-11).

Las rutas de ingesta y de métricas que usa un script sin sesión (`content.py`, `analytics.py`, `push.py`) exigen una
petición **firmada** en todos los entornos, producción incluida. La clave en claro `X-Admin-Key` **ya no se acepta
en ninguna ruta**: si llega, se rechaza con 401 y se registra (sin la clave).

El servidor comprueba:
  1. el sello de tiempo está a ±5 min del reloj del servidor;
  2. el nonce no se ha visto en los últimos 10 min (anti-repetición);
  3. la firma HMAC coincide, y cubre método, ruta, query y cuerpo (ver `admin_signing`).

En `staging` y `production`, el nonce se reclama con `SET NX EX` en Redis: la operación es atómica y compartida entre
workers y réplicas. Si Redis no está disponible, la ruta falla cerrada con 503. Solo `development` y `test` usan la
memoria local aislada.

Quien firma: `scripts/admin_request.py`, con el mismo `CONTENT_ADMIN_KEY` del servidor.
"""
from __future__ import annotations

import hmac
import logging
import time

from fastapi import HTTPException, Request, status

from app.core.admin_signing import MAX_NONCE_LENGTH, MIN_NONCE_LENGTH, compute_signature
from app.core.config import settings
from app.services.shared_controls import claim_admin_nonce

logger = logging.getLogger("whetzy.admin_key")

_CLOCK_SKEW_SECONDS = 300
_NONCE_WINDOW_SECONDS = 600
_seen_nonces: dict[str, float] = {}


def _prune_nonces() -> None:
    cutoff = time.monotonic() - _NONCE_WINDOW_SECONDS
    expired = [k for k, t in _seen_nonces.items() if t < cutoff]
    for k in expired:
        del _seen_nonces[k]


async def _claim_nonce(request: Request, nonce: str) -> bool:
    """Claim a nonce atomically across workers in staging/production.

    Local memory is deliberately limited to development/test. A Redis outage
    must not silently downgrade production replay protection to per-process
    memory.
    """
    if settings.ENVIRONMENT in {"staging", "production"}:
        try:
            # PostgreSQL's composite primary key makes this claim atomic across
            # independent processes without requiring Redis infrastructure.
            return await claim_admin_nonce(
                settings.ENVIRONMENT, nonce, ttl_seconds=_NONCE_WINDOW_SECONDS
            )
        except Exception as exc:
            _log(False, request, "nonce_store_unavailable")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Admin replay protection unavailable",
            ) from exc

    _prune_nonces()
    if nonce in _seen_nonces:
        return False
    _seen_nonces[nonce] = time.monotonic()
    return True


def _log(ok: bool, request: Request, reason: str) -> None:
    """Un registro por uso, el bueno y el malo, con método, ruta e IP; nunca la clave ni la firma."""
    from app.core.security_middleware import client_ip

    log = logger.info if ok else logger.warning
    log(
        "admin_signed_%s reason=%s method=%s path=%s ip=%s",
        "ok" if ok else "rejected", reason, request.method, request.url.path, client_ip(request),
    )


def _reject(request: Request, code: int, detail: str, reason: str) -> HTTPException:
    _log(False, request, reason)
    return HTTPException(status_code=code, detail=detail)


async def verify_signed_admin_request(
    request: Request,
    timestamp_str: str,
    nonce: str,
    signature: str,
) -> None:
    """Lanza `HTTPException` salvo que la petición venga firmada con `CONTENT_ADMIN_KEY`."""
    key = settings.CONTENT_ADMIN_KEY
    if not key:
        raise _reject(request, status.HTTP_403_FORBIDDEN, "Forbidden", "no_key_configured")

    if not signature:
        # La clave en claro (`X-Admin-Key`) ya no vale: el mensaje dice qué hacer, sin confirmar si acertó.
        reason = "plain_key_not_accepted" if request.headers.get("x-admin-key") else "unsigned"
        raise _reject(request, status.HTTP_401_UNAUTHORIZED, "HMAC signature required", reason)

    try:
        ts = int(timestamp_str)
    except ValueError:
        raise _reject(request, status.HTTP_400_BAD_REQUEST, "Invalid timestamp", "bad_timestamp") from None

    if abs(int(time.time()) - ts) > _CLOCK_SKEW_SECONDS:
        raise _reject(request, status.HTTP_401_UNAUTHORIZED, "Timestamp out of range", "stale")

    if len(nonce) < MIN_NONCE_LENGTH:
        raise _reject(request, status.HTTP_400_BAD_REQUEST, "Nonce too short", "short_nonce")
    if len(nonce) > MAX_NONCE_LENGTH:
        raise _reject(request, status.HTTP_400_BAD_REQUEST, "Nonce too long", "long_nonce")

    body = await request.body()
    expected = compute_signature(
        key, timestamp_str, nonce, request.method, request.url.path, request.url.query, body
    )
    # La firma se comprueba ANTES de gastar el nonce: un atacante sin la clave no puede quemar nonces ajenos.
    # Se comparan bytes: `compare_digest` lanza TypeError (500) con un `str` no ASCII, y la cabecera la controla el cliente.
    if not hmac.compare_digest(signature.encode(), expected.encode()):
        raise _reject(request, status.HTTP_401_UNAUTHORIZED, "Invalid signature", "bad_signature")

    if not await _claim_nonce(request, nonce):
        raise _reject(request, status.HTTP_401_UNAUTHORIZED, "Nonce already used", "replay")
    _log(True, request, "ok")
