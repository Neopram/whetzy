"""Ciclo de vida de una cuenta: una sola regla para `is_active` (P0-A, 2026-11-01).

Tres hechos independientes deciden si una cuenta puede entrar:

- **suspendida** por el titular desde el back-office (`users.suspended_at`);
- **borrado pendiente**, pedido por el alumno (`gdpr_requests` deletion `pending`);
- **purgada**: la solicitud de borrado ya se cumplió (`completed`).

`is_active` es el resultado de los tres y solo lo escribe `_sync`. Antes era un
interruptor que compartían la suspensión y el borrado, y eso dejaba que una
cuenta suspendida se des-suspendiera recuperando su borrado (B1) o que
«reactivar» no frenara la purga (B4).

Regla del dueño (2026-11-01): manda la decisión GDPR del alumno.

- Reactivar levanta la suspensión y nada más: un borrado pedido sigue su curso.
- Recuperar la cuenta durante la gracia cancela el borrado, pero solo si la
  cuenta no está suspendida (una cuenta suspendida no puede iniciar sesión).
- La purga no mira la suspensión: lo que el alumno pidió se cumple.
- Una cuenta purgada no se suspende ni se reactiva.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.admin import GDPRRequest
from app.models.user import User

StatusLabel = Literal["active", "suspended", "deletion_pending", "suspended_deletion_pending", "purged"]


class LifecycleError(Exception):
    """Transición imposible; `code` es el `detail` que devuelve la API."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class AccountState:
    suspended: bool
    deletion_pending: bool
    purged: bool

    @property
    def active(self) -> bool:
        return not (self.suspended or self.deletion_pending or self.purged)

    @property
    def label(self) -> StatusLabel:
        if self.purged:
            return "purged"
        if self.suspended and self.deletion_pending:
            return "suspended_deletion_pending"
        if self.suspended:
            return "suspended"
        if self.deletion_pending:
            return "deletion_pending"
        return "active"


def _now() -> datetime:
    return datetime.now(UTC)


async def _deletion_statuses(db: AsyncSession, user_id: uuid.UUID) -> set[str]:
    rows = await db.execute(
        select(GDPRRequest.status).where(
            GDPRRequest.user_id == user_id, GDPRRequest.request_type == "deletion"
        )
    )
    return {s for s in rows.scalars().all()}


async def account_state(db: AsyncSession, user: User) -> AccountState:
    statuses = await _deletion_statuses(db, user.id)
    return AccountState(
        suspended=user.suspended_at is not None,
        deletion_pending="pending" in statuses,
        purged="completed" in statuses,
    )


async def account_states(db: AsyncSession, users: list[User]) -> dict[uuid.UUID, AccountState]:
    """Lo mismo para una página de usuarios, en una sola consulta."""
    ids = [u.id for u in users]
    found: dict[uuid.UUID, set[str]] = {i: set() for i in ids}
    if ids:
        rows = await db.execute(
            select(GDPRRequest.user_id, GDPRRequest.status).where(
                GDPRRequest.user_id.in_(ids), GDPRRequest.request_type == "deletion"
            )
        )
        for uid, st in rows.all():
            found[uid].add(st)
    return {
        u.id: AccountState(
            suspended=u.suspended_at is not None,
            deletion_pending="pending" in found[u.id],
            purged="completed" in found[u.id],
        )
        for u in users
    }


def _sync(user: User, state: AccountState) -> AccountState:
    user.is_active = state.active
    return state


async def suspend(db: AsyncSession, user: User, reason: str, now: datetime | None = None) -> AccountState:
    state = await account_state(db, user)
    if state.purged:
        raise LifecycleError("account_purged")
    user.suspended_at = user.suspended_at or (now or _now())
    user.suspended_reason = reason
    return _sync(user, AccountState(True, state.deletion_pending, False))


async def reactivate(db: AsyncSession, user: User) -> AccountState:
    """Levanta la suspensión. No toca un borrado pendiente (lo pidió el alumno)."""
    state = await account_state(db, user)
    if state.purged:
        raise LifecycleError("account_purged")
    user.suspended_at = None
    user.suspended_reason = None
    return _sync(user, AccountState(False, state.deletion_pending, False))


async def after_deletion_cancelled(db: AsyncSession, user: User) -> AccountState:
    """Tras cancelar un borrado (el alumno vuelve, o el titular a petición suya).

    La sesión no autoflushea (`core/db.py`): sin el flush, la consulta de estado
    seguiría viendo la solicitud recién cancelada como `pending`."""
    await db.flush()
    return _sync(user, await account_state(db, user))
