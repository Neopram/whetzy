"""Durable, transaction-independent audit for failed Owner/admin requests."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("whetzy.admin_audit")


class AdminFailureAuditMiddleware(BaseHTTPMiddleware):
    """Persist admin 5xx evidence after the request transaction has failed.

    Only route templates, method, status, exception class and correlation ID are
    retained. Request bodies, query strings, headers, IPs and exception messages
    are deliberately excluded. Expected 4xx responses are not failure incidents.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        from app.core.config import settings

        prefix = f"{settings.API_V1_PREFIX.rstrip('/')}/admin"
        path = request.url.path
        if path != prefix and not path.startswith(prefix + "/"):
            return await call_next(request)

        try:
            response = await call_next(request)
        except Exception as exc:
            await self._record(request, 500, type(exc).__name__)
            raise

        if response.status_code >= 500:
            await self._record(request, response.status_code, "http_5xx")
        return response

    @staticmethod
    async def _record(request: Request, status_code: int, error_type: str) -> None:
        try:
            from app.core.db import AsyncSessionLocal
            from app.models.admin import AdminActionFailure

            route_obj = request.scope.get("route")
            route_template = getattr(route_obj, "path", None)
            if not isinstance(route_template, str) or not route_template.startswith("/"):
                route_template = "/api/v1/admin/*"

            row = AdminActionFailure(
                request_id=getattr(request.state, "request_id", None),
                method=request.method[:16],
                route=route_template[:255],
                status_code=status_code,
                error_type=error_type[:128],
            )
            # This session and commit are independent from the failed request session.
            async with AsyncSessionLocal() as audit_db:
                audit_db.add(row)
                await audit_db.commit()
        except Exception:
            # Audit failure must never replace the original HTTP failure.
            logger.exception("admin_failure_audit_persist_failed")
