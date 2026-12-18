"""Session-bound idempotency primitives for privileged admin mutations.

Database-only actions keep reservation, state transition and result in one
transaction. External effects must explicitly commit the pending reservation
before contacting the provider. A pending result is never auto-replayed.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security_middleware import client_ip
from app.models.admin import AdminActionLog


@dataclass(slots=True)
class AdminActionClaim:
    log: AdminActionLog
    actor_session_id: uuid.UUID
    replayed: bool = False
    replay_data: dict[str, Any] | None = None


def _session_id(request: Request) -> uuid.UUID:
    raw = getattr(request.state, "auth_session_id", None)
    try:
        return uuid.UUID(str(raw))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="owner_session_required",
        ) from exc


def _fingerprint(
    *,
    actor_id: uuid.UUID,
    actor_session_id: uuid.UUID,
    method: str,
    route: str,
    target_ref: str,
    action: str,
    payload: dict[str, Any],
) -> str:
    canonical = {
        "actor_id": str(actor_id),
        "actor_session_id": str(actor_session_id),
        "method": method.upper(),
        "route": route,
        "target_ref": target_ref,
        "action": action,
        "payload": payload,
    }
    encoded = json.dumps(
        canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _existing_claim(
    existing: AdminActionLog,
    *,
    fingerprint: str,
    actor_session_id: uuid.UUID,
) -> AdminActionClaim:
    if (
        existing.actor_session_id == actor_session_id
        and existing.request_fingerprint == fingerprint
    ):
        if existing.result == "success":
            return AdminActionClaim(
                log=existing,
                actor_session_id=actor_session_id,
                replayed=True,
                replay_data=existing.data or {},
            )
        if existing.result == "failed":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="action_previously_failed",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="action_outcome_unknown",
        )
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="idempotency_key_reused",
    )


async def reserve_admin_action(
    db: AsyncSession,
    request: Request,
    *,
    actor_id: uuid.UUID,
    target_user_id: uuid.UUID | None,
    target_ref: uuid.UUID | str,
    action: str,
    idempotency_key: uuid.UUID,
    payload: dict[str, Any],
    reason: str | None = None,
) -> AdminActionClaim:
    """Claim a UUIDv4 key before a privileged mutation.

    The unique database index is the concurrency arbiter. The target_ref is
    fingerprinted even when the action-log target_user_id is not known yet.
    """
    if idempotency_key.version != 4:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="idempotency_key_must_be_uuid4",
        )

    session_id = _session_id(request)
    target_text = str(target_ref)
    fingerprint = _fingerprint(
        actor_id=actor_id,
        actor_session_id=session_id,
        method=request.method,
        route=request.url.path,
        target_ref=target_text,
        action=action,
        payload=payload,
    )

    existing = await db.scalar(
        select(AdminActionLog).where(AdminActionLog.idempotency_key == idempotency_key)
    )
    if existing is not None:
        return _existing_claim(
            existing, fingerprint=fingerprint, actor_session_id=session_id
        )

    row = AdminActionLog(
        actor_id=actor_id,
        target_user_id=target_user_id,
        actor_session_id=session_id,
        action=action,
        result="pending",
        reason=reason,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        ip=client_ip(request),
    )
    db.add(row)
    try:
        # A concurrent duplicate blocks here on the unique index until the
        # first transaction commits or rolls back.
        await db.flush()
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(
            select(AdminActionLog).where(AdminActionLog.idempotency_key == idempotency_key)
        )
        if existing is None:
            raise
        return _existing_claim(
            existing, fingerprint=fingerprint, actor_session_id=session_id
        )

    return AdminActionClaim(log=row, actor_session_id=session_id)


def complete_admin_action(claim: AdminActionClaim, response_data: dict[str, Any]) -> None:
    """Attach the non-sensitive response before the caller commits its transaction."""
    claim.log.data = response_data
    claim.log.result = "success"


async def fail_admin_action(
    db: AsyncSession,
    claim: AdminActionClaim,
    *,
    status_code: int,
    reason: str,
) -> None:
    """Durably reserve a known business failure; does not store raw payloads."""
    claim.log.result = "failed"
    claim.log.reason = reason[:500]
    claim.log.data = {"status_code": int(status_code)}
    await db.commit()
