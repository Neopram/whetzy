"""Un solo sitio donde se escribe `admin_action_log` (54.2).

Antes cada ruta construía su `AdminActionLog(...)`: unas guardaban la IP, otras no, y ninguna
el resultado ni un identificador de petición con el que cruzarla con los logs. Ahora todas
pasan por `audit_admin`, que añade la fila a la sesión del llamador **sin hacer commit**: va
en la misma transacción que el cambio, y si el cambio no se guarda, la fila tampoco.

`request_id` es la cabecera `X-Request-ID` de la petición si llega (proxy o cliente) y, si no,
un UUID generado aquí: sirve para cruzar esta fila con un fallo, no es un id de traza global.
"""

from __future__ import annotations

import uuid
from typing import Any, Literal

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security_middleware import client_ip
from app.models.admin import AdminActionLog

Result = Literal["ok", "denied", "error"]


def request_id_of(request: Request) -> str:
    raw = (request.headers.get("x-request-id") or "").strip()
    return raw[:64] if raw else uuid.uuid4().hex


def audit_admin(
    db: AsyncSession,
    request: Request,
    action: str,
    *,
    actor_id: uuid.UUID | None = None,
    target: uuid.UUID | None = None,
    reason: str | None = None,
    data: dict[str, Any] | None = None,
    result: Result = "ok",
) -> None:
    """Añade una fila a la sesión. `actor_id` es None en las rutas con `X-Admin-Key` (no hay usuario)."""
    db.add(
        AdminActionLog(
            actor_id=actor_id,
            target_user_id=target,
            action=action,
            reason=reason,
            data=data or None,
            ip=client_ip(request),
            result=result,
            request_id=request_id_of(request),
        )
    )
