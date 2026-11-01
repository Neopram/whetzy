"""Registro de administración: una fila por acción del dueño (PLAN_BACKOFFICE B6).

Hasta el 2026-10-31 solo escribían aquí las acciones de la ficha de usuario
(`admin_users.py`) y resolver un reporte. Cancelar un borrado, el clawback de un
referido, generar promos, aprobar cursos o pagos, el rollback del modelo y el
correo de prueba no dejaban rastro. Ahora todo lo que cambia algo desde
`/admin/*` pasa por `record`.

`is_suspended` lee `users.suspended_at` (P0-A, 2026-11-01): el estado de la
cuenta vive en `services/account_lifecycle.py`. Antes se derivaba de la última
fila `suspend`/`reactivate` de este registro, que decía lo mismo por otro
camino; con dos fuentes, una acción que no dejara fila (o una fila editada) las
habría separado. El registro sigue siendo la prueba de qué hizo el titular, no
la fuente del estado.
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.admin import AdminActionLog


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
    """True si la cuenta está suspendida ahora (`users.suspended_at`)."""
    from app.models.user import User

    return (await db.scalar(select(User.suspended_at).where(User.id == user_id))) is not None
