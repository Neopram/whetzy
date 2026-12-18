"""Back-office de soporte: buscar usuarios y abrir su ficha (44.1, `docs/PLAN_BACKOFFICE.md`).

Solo el dueño (B1) y solo con la verificación en dos pasos activa (B7). El
listado enmascara el email (B2); la ficha (B3) sí lo da, para «copiar email»
(B8), y abrirla queda en `admin_action_log` como `view` (B6). Nunca se ve ni se
cambia una contraseña, ni se entra como el usuario (B5). Las cinco acciones
sobre la cuenta (B4, 44.2) exigen motivo y dejan su fila en el registro.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import String, cast, delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.api.v1.endpoints.admin import require_owner
from app.api.v1.endpoints.auth import require_outbound_email, send_verification_link
from app.core.db import get_db
from app.core.security_middleware import client_ip
from app.models.admin import AdminActionLog, GDPRRequest
from app.models.auth import AuditLog, LoginAttempt, RefreshToken, UserSession
from app.models.exam import CertificationPurchase
from app.models.session import Response, StudySession
from app.models.user import User, UserSkillState
from app.services import account_lifecycle
from app.services.account_lifecycle import StatusLabel

router = APIRouter()
# `GET /admin/action-log`: la pestaña «Registro» (44.3). Router aparte porque
# `/admin/users/{user_id}` se tragaría `/admin/users/log`.
log_router = APIRouter()

PAGE_SIZE = 20
RECENT_EVENTS = 10
MAX_GRANT_DAYS = 90

# B7 vive ahora en `require_owner` para todo `/admin/*` (2026-10-31). El nombre
# se conserva porque lo importan los routers de moderación y los tests.
require_owner_2fa = require_owner


def mask_email(email: str) -> str:
    """`federica@gmail.com` → `fe***@gmail.com`; con locales de 1–2 letras, solo la primera."""
    local, _, domain = email.partition("@")
    keep = 2 if len(local) > 2 else 1
    return f"{local[:keep]}***@{domain}"


class UserListItem(BaseModel):
    id: uuid.UUID
    username: str
    email_masked: str
    created_at: datetime
    status: StatusLabel


class UserListPage(BaseModel):
    items: list[UserListItem]
    page: int
    page_size: int
    total: int


@router.get("", response_model=UserListPage)
async def search_users(
    q: str = Query(min_length=3, max_length=100),
    page: int = Query(default=1, ge=1, le=1000),
    _: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> UserListPage:
    """B2: por email, usuario o prefijo de id. La búsqueda no se registra: no abre a nadie."""
    term = q.strip().lower()
    like = f"%{term.replace('%', r'\%').replace('_', r'\_')}%"
    match = or_(
        func.lower(User.email).like(like, escape="\\"),
        func.lower(User.username).like(like, escape="\\"),
        func.lower(cast(User.id, String)).like(f"{term}%"),
    )
    total = await db.scalar(select(func.count()).select_from(User).where(match)) or 0
    rows = (
        await db.execute(
            select(User)
            .where(match)
            .order_by(User.created_at.desc(), User.id)
            .offset((page - 1) * PAGE_SIZE)
            .limit(PAGE_SIZE)
        )
    ).scalars().all()
    states = await account_lifecycle.account_states(db, list(rows))
    return UserListPage(
        items=[
            UserListItem(
                id=u.id, username=u.username, email_masked=mask_email(u.email),
                created_at=u.created_at, status=states[u.id].label,
            )
            for u in rows
        ],
        page=page,
        page_size=PAGE_SIZE,
        total=total,
    )


@router.get("/{user_id}")
async def user_detail(
    user_id: uuid.UUID,
    request: Request,
    owner: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """B3: la ficha. Abrirla deja una fila `view` en el registro (B6)."""
    u = await db.get(User, user_id)
    if u is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    skills_practiced = await db.scalar(
        select(func.count()).select_from(UserSkillState).where(
            UserSkillState.user_id == u.id, UserSkillState.attempts > 0
        )
    ) or 0
    answers = await db.scalar(
        select(func.count())
        .select_from(Response)
        .join(StudySession, StudySession.id == Response.session_id)
        .where(StudySession.user_id == u.id)
    ) or 0
    purchases = (
        await db.execute(
            select(
                CertificationPurchase.track_id,
                CertificationPurchase.source,
                CertificationPurchase.created_at,
                CertificationPurchase.revoked_at,
            )
            .where(CertificationPurchase.user_id == u.id)
            .order_by(CertificationPurchase.created_at.desc())
        )
    ).all()
    events = (
        await db.execute(
            select(AuditLog.action, AuditLog.result, AuditLog.timestamp)
            .where(AuditLog.user_id == u.id)
            .order_by(AuditLog.timestamp.desc())
            .limit(RECENT_EVENTS)
        )
    ).all()
    gdpr = (
        await db.execute(
            select(GDPRRequest.request_type, GDPRRequest.status, GDPRRequest.created_at)
            .where(GDPRRequest.user_id == u.id, GDPRRequest.status == "pending")
            .order_by(GDPRRequest.created_at.desc())
        )
    ).all()

    db.add(AdminActionLog(actor_id=owner.id, target_user_id=u.id, action="view", ip=client_ip(request)))
    await db.commit()

    return {
        "id": str(u.id),
        "account": {
            "username": u.username,
            "display_name": u.display_name,
            "email": u.email,
            "email_verified": u.email_verified,
            "language": u.language,
            "status": (await account_lifecycle.account_state(db, u)).label,
            "suspended_at": u.suspended_at,
            "role": u.role,
            "is_internal": u.is_internal,
            "created_at": u.created_at,
            "last_active": u.last_active,
        },
        "plan": {
            "subscription_tier": u.subscription_tier,
            "subscription_status": u.subscription_status,
            "subscription_expires_at": u.subscription_expires_at,
            "subscription_provider": u.subscription_provider,
            "paddle_subscription_id": u.paddle_subscription_id,
            "granted_tier": u.granted_tier,
            "granted_tier_expires_at": u.granted_tier_expires_at,
            "certification_purchases": [
                {
                    "track_id": p.track_id,
                    "source": p.source,
                    "created_at": p.created_at,
                    "revoked_at": p.revoked_at,
                }
                for p in purchases
            ],
        },
        "progress": {
            "target_track_id": u.target_track_id,
            "target_certification_id": u.target_certification_id,
            "skills_practiced": skills_practiced,
            "answers": answers,
            "level": u.level,
            "current_streak": u.current_streak,
        },
        "security": {
            "recent_events": [
                {"action": e.action, "result": e.result, "timestamp": e.timestamp} for e in events
            ],
        },
        "gdpr": {
            "pending": [
                {"type": g.request_type, "status": g.status, "created_at": g.created_at} for g in gdpr
            ],
        },
    }


# ── B4: acciones (44.2) ──────────────────────────────────────────────────────

Action = Literal[
    "resend_verification", "close_sessions", "unlock", "grant_plan", "suspend", "reactivate",
    # P0-D: cuenta de pruebas o del equipo, fuera de las métricas de negocio.
    "mark_internal", "unmark_internal",
]


class ActionRequest(BaseModel):
    reason: str = Field(max_length=500)
    # Solo `grant_plan`: plan y días (B4: como mucho 90).
    tier: Literal["plus", "pro"] | None = None
    days: int | None = Field(default=None, ge=1, le=MAX_GRANT_DAYS)

    @field_validator("reason")
    @classmethod
    def _reason_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("reason is required")
        return v.strip()


async def _close_sessions(db: AsyncSession, u: User) -> None:
    """Invalida los tokens de acceso (`jwt_version`) y revoca los de refresco."""
    u.jwt_version += 1
    await db.execute(update(RefreshToken).where(RefreshToken.user_id == u.id).values(revoked=True))
    # B8: que Ajustes tampoco las siga listando como abiertas.
    await db.execute(
        update(UserSession).where(UserSession.user_id == u.id, UserSession.revoked.is_(False)).values(revoked=True)
    )


def _action_request_fingerprint(
    owner_id: uuid.UUID,
    actor_session_id: uuid.UUID,
    target_user_id: uuid.UUID,
    action: str,
    payload: ActionRequest,
) -> str:
    canonical = {
        "actor_id": str(owner_id),
        "actor_session_id": str(actor_session_id),
        "target_user_id": str(target_user_id),
        "action": action,
        "payload": {
            "reason": payload.reason,
            "tier": payload.tier,
            "days": payload.days,
        },
    }
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


async def _record_action_attempt(
    db: AsyncSession,
    owner: User,
    target: User,
    request: Request,
    *,
    action: str,
    result: str,
    reason: str,
    actor_session_id: uuid.UUID | None,
    data: dict[str, Any] | None = None,
    idempotency_key: uuid.UUID | None = None,
    request_fingerprint: str | None = None,
) -> None:
    """Append a minimal, separately committed record for rejected/replayed attempts."""
    db.add(
        AdminActionLog(
            actor_id=owner.id,
            target_user_id=target.id,
            actor_session_id=actor_session_id,
            action=action,
            result=result,
            reason=reason,
            data=data,
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            ip=client_ip(request),
        )
    )
    await db.commit()


async def _resolve_existing_action_key(
    db: AsyncSession,
    existing: AdminActionLog,
    owner: User,
    target: User,
    request: Request,
    *,
    action: str,
    idempotency_key: uuid.UUID,
    actor_session_id: uuid.UUID,
    fingerprint: str,
) -> dict[str, Any]:
    same_request = (
        existing.actor_id == owner.id
        and existing.target_user_id == target.id
        and existing.actor_session_id == actor_session_id
        and existing.action == action
        and existing.request_fingerprint == fingerprint
    )
    if same_request and existing.result == "success":
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action="action_replayed",
            result="replayed",
            reason="idempotent_replay",
            actor_session_id=actor_session_id,
            data={"original_action": action, "original_log_id": existing.id},
        )
        return {"ok": True, "action": action, "data": existing.data or {}, "replayed": True}

    if same_request and existing.result == "failed":
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action="action_replayed",
            result="replayed",
            reason="idempotent_failure_replay",
            actor_session_id=actor_session_id,
            data={"original_action": action, "original_log_id": existing.id},
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="action_previously_failed",
        )

    code = "action_outcome_unknown" if same_request else "idempotency_key_reused"
    await _record_action_attempt(
        db,
        owner,
        target,
        request,
        action="action_rejected",
        result="failed",
        reason=code,
        actor_session_id=actor_session_id,
        data={"attempted_action": action, "idempotency_key": str(idempotency_key)},
    )
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=code)


@router.post("/{user_id}/actions/{action}")
async def user_action(
    user_id: uuid.UUID,
    action: str,
    payload: ActionRequest,
    request: Request,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if action not in Action.__args__:  # type: ignore[attr-defined]
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown action")
    target = await db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    raw_session_id = getattr(request.state, "auth_session_id", None)
    try:
        actor_session_id = uuid.UUID(str(raw_session_id))
    except (ValueError, TypeError):
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action="action_rejected",
            result="failed",
            reason="owner_session_required",
            actor_session_id=None,
            data={"attempted_action": action},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="owner_session_required",
        )

    if idempotency_key.version != 4:
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action="action_rejected",
            result="failed",
            reason="idempotency_key_must_be_uuid4",
            actor_session_id=actor_session_id,
            data={"attempted_action": action},
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="idempotency_key_must_be_uuid4",
        )

    fingerprint = _action_request_fingerprint(
        owner.id, actor_session_id, target.id, action, payload
    )
    existing = await db.scalar(
        select(AdminActionLog).where(AdminActionLog.idempotency_key == idempotency_key)
    )
    if existing is not None:
        return await _resolve_existing_action_key(
            db,
            existing,
            owner,
            target,
            request,
            action=action,
            idempotency_key=idempotency_key,
            actor_session_id=actor_session_id,
            fingerprint=fingerprint,
        )

    action_log = AdminActionLog(
        actor_id=owner.id,
        target_user_id=target.id,
        actor_session_id=actor_session_id,
        action=action,
        result="pending",
        reason=payload.reason,
        idempotency_key=idempotency_key,
        request_fingerprint=fingerprint,
        ip=client_ip(request),
    )
    db.add(action_log)
    try:
        # The unique key is claimed before any state mutation or provider call.
        # Concurrent duplicates block here; only the winner reaches the action.
        await db.flush()
    except IntegrityError:
        await db.rollback()
        await db.refresh(owner)
        await db.refresh(target)
        existing = await db.scalar(
            select(AdminActionLog).where(AdminActionLog.idempotency_key == idempotency_key)
        )
        if existing is None:
            raise
        return await _resolve_existing_action_key(
            db,
            existing,
            owner,
            target,
            request,
            action=action,
            idempotency_key=idempotency_key,
            actor_session_id=actor_session_id,
            fingerprint=fingerprint,
        )

    data: dict[str, Any] = {}
    try:
        if action == "resend_verification":
            if target.email_verified:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="already_verified")
            require_outbound_email()
            # This helper commits its token record before contacting email. If
            # delivery becomes uncertain, the idempotency row remains pending;
            # a replay is blocked instead of sending a second message.
            await send_verification_link(db, target)
        elif action == "close_sessions":
            await _close_sessions(db, target)
        elif action == "unlock":
            cleared = await db.execute(
                delete(LoginAttempt).where(
                    LoginAttempt.email == target.email,
                    LoginAttempt.success.is_(False),
                )
            )
            data["cleared"] = cleared.rowcount
        elif action == "grant_plan":
            if payload.tier is None or payload.days is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="tier and days are required",
                )
            target.granted_tier = payload.tier
            target.granted_tier_expires_at = datetime.now(UTC) + timedelta(days=payload.days)
            data = {
                "tier": payload.tier,
                "days": payload.days,
                "expires_at": target.granted_tier_expires_at.isoformat(),
            }
        elif action == "suspend":
            if target.id == owner.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="cannot_suspend_self",
                )
            state = await account_lifecycle.suspend(db, target, payload.reason)
            await _close_sessions(db, target)
            data["status"] = state.label
        elif action in ("mark_internal", "unmark_internal"):
            target.is_internal = action == "mark_internal"
            data["is_internal"] = target.is_internal
        else:  # reactivate: a pending deletion request is intentionally untouched.
            state = await account_lifecycle.reactivate(db, target)
            data["status"] = state.label
    except HTTPException as exc:
        await db.rollback()
        await db.refresh(owner)
        await db.refresh(target)
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action=action,
            result="failed",
            reason=str(exc.detail)[:200],
            actor_session_id=actor_session_id,
            data={"status_code": exc.status_code},
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
        )
        raise
    except account_lifecycle.LifecycleError as exc:
        await db.rollback()
        await db.refresh(owner)
        await db.refresh(target)
        await _record_action_attempt(
            db,
            owner,
            target,
            request,
            action=action,
            result="failed",
            reason=exc.code,
            actor_session_id=actor_session_id,
            data={"status_code": 409},
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.code) from exc
    except Exception:
        # Preserve unexpected outcome as pending if an internal helper committed
        # before failing; otherwise rollback removes the uncommitted key claim.
        await db.rollback()
        raise

    action_log.data = data or None
    action_log.result = "success"
    await db.commit()
    return {"ok": True, "action": action, "data": data, "replayed": False}


@router.get("/{user_id}/actions/{action}/status")
async def user_action_status(
    user_id: uuid.UUID,
    action: str,
    request: Request,
    idempotency_key: uuid.UUID = Query(alias="idempotency_key"),
    owner: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Read-only reconciliation for an Owner action whose browser outcome was lost.

    A new live Owner session may inspect the original result, but cannot replay
    the mutation. The record is visible only to its original actor and exact
    target/action tuple. Pending outcomes remain explicitly unknown.
    """
    if action not in Action.__args__:  # type: ignore[attr-defined]
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown action")
    existing = await db.scalar(
        select(AdminActionLog).where(AdminActionLog.idempotency_key == idempotency_key)
    )
    if (
        existing is None
        or existing.actor_id != owner.id
        or existing.target_user_id != user_id
        or existing.action != action
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="idempotency_action_not_found",
        )

    raw_session_id = getattr(request.state, "auth_session_id", None)
    try:
        current_session_id = uuid.UUID(str(raw_session_id))
    except (ValueError, TypeError):
        current_session_id = None

    return {
        "status": existing.result,
        "data": existing.data or {},
        "reason": existing.reason if existing.result == "failed" else None,
        "same_session": current_session_id is not None
        and existing.actor_session_id == current_session_id,
    }


# ── B6: leer el registro (44.3) ──────────────────────────────────────────────


def _public_action_log_data(row: AdminActionLog) -> dict[str, Any] | None:
    """Hide internal promo row IDs from the general Owner audit listing."""
    if row.data is None:
        return None
    if row.action == "promo_batch":
        return {"count": int(row.data.get("count", 0))}
    return row.data


@log_router.get("")
async def action_log(
    page: int = Query(default=1, ge=1, le=1000),
    _: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Del más nuevo al más viejo, 20 por página, con el usuario del actor y del afectado."""
    actor = aliased(User)
    target = aliased(User)
    total = await db.scalar(select(func.count()).select_from(AdminActionLog)) or 0
    rows = (
        await db.execute(
            select(AdminActionLog, actor.username, target.username)
            .outerjoin(actor, actor.id == AdminActionLog.actor_id)
            .outerjoin(target, target.id == AdminActionLog.target_user_id)
            .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id.desc())
            .offset((page - 1) * PAGE_SIZE)
            .limit(PAGE_SIZE)
        )
    ).all()
    return {
        "items": [
            {
                "id": row.id,
                "created_at": row.created_at,
                "action": row.action,
                "result": row.result,
                "request_id": row.request_id,
                "reason": row.reason,
                "data": _public_action_log_data(row),
                "actor_username": actor_name,
                "target_user_id": str(row.target_user_id) if row.target_user_id else None,
                "target_username": target_name,
            }
            for row, actor_name, target_name in rows
        ],
        "page": page,
        "page_size": PAGE_SIZE,
        "total": total,
    }
