"""Registro de administración: una fila por acción del dueño (PLAN_BACKOFFICE B6).

Hasta el 2026-10-31 solo escribían aquí las acciones de la ficha de usuario
(`admin_users.py`) y resolver un reporte. Cancelar un borrado, el clawback de un
referido, generar promos, aprobar cursos o pagos, el rollback del modelo y el
correo de prueba no dejaban rastro. Ahora todo lo que cambia algo desde
`/admin/*` pasa por `record`.

`is_suspended` deriva la suspensión del propio registro: la última fila
`suspend`/`reactivate` sobre esa cuenta. Sin columna nueva en `users`, porque
suspender solo se puede desde la ficha y el registro es solo de añadir.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.admin import AdminActionLog

SUSPENSION_ACTIONS = ("suspend", "reactivate")


async def record(
    db: AsyncSession,
    *,
    actor_id: uuid.UUID | None,
    action: str,
    target_user_id: uuid.UUID | None = None,
    reason: str | None = None,
    data: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AdminActionLog:
    """Añade la fila; no hace commit, el llamador lo cierra con su cambio."""
    row = AdminActionLog(
        actor_id=actor_id,
        target_user_id=target_user_id,
        action=action,
        reason=reason,
        data=data or None,
        ip=ip,
    )
    db.add(row)
    return row


async def is_suspended(db: AsyncSession, user_id: uuid.UUID) -> bool:
    """True si la última acción de suspensión sobre la cuenta fue `suspend`."""
    last = await db.scalar(
        select(AdminActionLog.action)
        .where(
            AdminActionLog.target_user_id == user_id,
            AdminActionLog.action.in_(SUSPENSION_ACTIONS),
        )
        .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id.desc())
        .limit(1)
    )
    return last == "suspend"
