"""Admin panel endpoints (23.4): 7 panels with language segmentation for metrics, security, content, ops, GDPR, revenue, economy."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_db
from app.core.security import (
    LOCKOUT_MIN_FAILURES,
    LOCKOUT_WINDOW_MINUTES,
    get_current_user,
    user_has_2fa,
)
from app.core.security_middleware import client_ip
from app.models.admin import AdminActionFailure, AdminActionLog, GDPRRequest
from app.models.auth import AuditLog, LoginAttempt
from app.models.content import Question, Skill
from app.models.duel import Duel
from app.models.economy import CreditLedger, CreditReasonEnum, PromoCode, Referral
from app.models.payment_provider_event import BillingProviderEvent
from app.models.question_report import QuestionReport
from app.models.session import Response, StudySession
from app.models.user import User
from app.services import account_deletion, account_lifecycle, admin_log
from app.services.admin_action_idempotency import (
    complete_admin_action,
    fail_admin_action,
    reserve_admin_action,
)

logger = logging.getLogger("whetzy.admin")

router = APIRouter()

# 47.9 (ronda 11): «gastado» es lo que el alumno gasta (los sumideros
# `spend_*` de CreditReasonEnum). Caducar, el clawback de un referido y el
# ajuste del dueño también restan, pero no son gasto.
_SPEND_REASONS = [r.value for r in CreditReasonEnum if r.value.startswith("spend_")]


async def require_owner(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> User:
    """El panel de administración es solo del dueño (decisión del 2026-10-15,
    34.7/30.8). El rol `admin` ya no abre nada: si algún día hay staff, se le
    abre ruta a ruta, no con este guardia.

    Y solo con la verificación en dos pasos activa (PLAN_BACKOFFICE B7). Hasta
    el 2026-10-31 la exigían tres pestañas de once: Operación y Seguridad
    enseñaban correos e IP sin ella, y RGPD reactivaba cuentas. Ahora la pide
    todo `/admin/*`; el 403 lleva `2fa_required` para que el panel lo explique.
    """
    if user.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner access required",
        )
    if not await user_has_2fa(user.id, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="2fa_required")
    return user


async def require_admin(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> User:
    """Mismo guardia que `require_owner`; el nombre queda por las rutas que lo citan."""
    if user.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    if not await user_has_2fa(user.id, db):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="2fa_required")
    return user


# La 2FA vive ya en `require_owner`/`require_admin` para todo `/admin/*` (#363); el nombre
# queda por los módulos que lo importan.
require_owner_2fa = require_owner


_OptionalReason = Query(default=None, max_length=500, description="Motivo; queda en el registro")


class ReasonRequest(BaseModel):
    """Motivo obligatorio de una acción del titular: queda en `admin_action_log`."""

    reason: str = Field(max_length=500)

    @field_validator("reason")
    @classmethod
    def _reason_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("reason is required")
        return v.strip()


@router.get("/metrics/users", dependencies=[Depends(require_admin)])
async def get_metrics_users(
    range_days: int = Query(default=7, ge=1, le=365),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    # 47.9 (verificador §7, ronda 7): «dau» usaba range_days como ventana y con
    # 30 días daba los activos del mes. DAU es el último día; los activos del
    # periodo pedido van aparte, en active_range.
    async def _active(days: int) -> int:
        q = select(func.count(func.distinct(StudySession.user_id))).where(
            StudySession.started_at >= datetime.now(UTC) - timedelta(days=days)
        )
        if segment != "all":
            q = q.select_from(StudySession).join(User).where(User.language == segment)
        return (await db.execute(q)).scalar() or 0

    dau = await _active(1)
    active_range = await _active(range_days)
    
    query_wau = select(func.count(func.distinct(StudySession.user_id))).where(
        StudySession.started_at >= datetime.now(UTC) - timedelta(days=7)
    )
    if segment != "all":
        query_wau = query_wau.select_from(StudySession).join(User).where(User.language == segment)
    
    wau_result = await db.execute(query_wau)
    wau = wau_result.scalar() or 0
    
    query_mau = select(func.count(func.distinct(StudySession.user_id))).where(
        StudySession.started_at >= datetime.now(UTC) - timedelta(days=30)
    )
    if segment != "all":
        query_mau = query_mau.select_from(StudySession).join(User).where(User.language == segment)
    
    mau_result = await db.execute(query_mau)
    mau = mau_result.scalar() or 0
    
    return {
        "dau": dau,
        "wau": wau,
        "mau": mau,
        "active_range": active_range,
        "range_days": range_days,
        "segment": segment,
    }


@router.get("/metrics/funnel", dependencies=[Depends(require_admin)])
async def get_metrics_funnel(
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Conversion funnel (signup -> active 7d -> active 1d) by language segment.
    
    Segment: 'all' (default), 'es' (Spanish), 'en' (English)
    """
    day_1 = datetime.now(UTC) - timedelta(days=1)
    day_7 = datetime.now(UTC) - timedelta(days=7)
    
    # Total users in segment
    query_total = select(func.count(User.id))
    if segment != "all":
        query_total = query_total.where(User.language == segment)
    total_users = await db.execute(query_total)
    total = total_users.scalar() or 0
    
    # Active in past 7 days
    query_active = (
        select(func.count(func.distinct(StudySession.user_id)))
        .select_from(StudySession)
        .join(User)
        .where(StudySession.started_at >= day_7)
    )
    if segment != "all":
        query_active = query_active.where(User.language == segment)
    active_users = await db.execute(query_active)
    active = active_users.scalar() or 0
    
    # Active in past 1 day
    query_d1 = (
        select(func.count(func.distinct(StudySession.user_id)))
        .select_from(StudySession)
        .join(User)
        .where(StudySession.started_at >= day_1)
    )
    if segment != "all":
        query_d1 = query_d1.where(User.language == segment)
    d1_users = await db.execute(query_d1)
    d1 = d1_users.scalar() or 0
    
    return {
        "total_users": total,
        "active_7d": active,
        "active_1d": d1,
        # 47.9: sin usuarios no hay retención que medir: null, no 0.
        "retention_d1": round((d1 / total * 100), 2) if total > 0 else None,
        "retention_d7": round((active / total * 100), 2) if total > 0 else None,
        "segment": segment,
    }


@router.get("/metrics/ttfq", dependencies=[Depends(require_admin)])
async def get_metrics_ttfq(
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Time-to-first-question (signup to first study session) percentiles by segment."""
    # 47.9: solo la PRIMERA sesión de cada alumno (antes entraban todas y la
    # décima, un mes después, inflaba los percentiles). La resta se hace aquí
    # para que valga igual en Postgres y en SQLite.
    query = (
        select(User.created_at, func.min(StudySession.started_at))
        .select_from(StudySession)
        .join(User)
        .group_by(User.id, User.created_at)
    )
    if segment != "all":
        query = query.where(User.language == segment)

    def _aware(d: datetime) -> datetime:
        return d if d.tzinfo else d.replace(tzinfo=UTC)

    result = await db.execute(query)
    seconds = [
        int((_aware(first) - _aware(created)).total_seconds())
        for created, first in result
        if created is not None and first is not None
    ]
    
    # 47.9: un percentil sin alumnos suficientes es None, no 0 s.
    seconds.sort()
    n = len(seconds)
    return {
        "p50": seconds[n // 2] if n else None,
        "p90": seconds[int(n * 0.9)] if n >= 10 else None,
        "p95": seconds[int(n * 0.95)] if n >= 20 else None,
        "p99": seconds[int(n * 0.99)] if n >= 100 else None,
        "count": n,
        "segment": segment,
    }


@router.get("/security/auth-events", dependencies=[Depends(require_admin)])
async def get_security_auth_events(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    action: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    query = select(AuditLog).order_by(desc(AuditLog.timestamp))
    if action:
        query = query.where(AuditLog.action == action)
    
    result = await db.execute(query.limit(limit).offset(offset))
    events = result.scalars().all()
    
    return {
        "events": [
            {
                "id": str(e.id),
                "user_id": str(e.user_id) if e.user_id else None,
                "action": e.action,
                "result": e.result,
                "ip": e.ip,
                "timestamp": e.timestamp.isoformat(),
            }
            for e in events
        ],
        "limit": limit,
        "offset": offset,
    }


@router.get("/security/lockouts", dependencies=[Depends(require_admin)])
async def get_security_lockouts(
    active_only: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    # La misma regla que aplica el login (`core/security.check_lockout`): por
    # pareja correo + IP, a partir de LOCKOUT_MIN_FAILURES fallos en 15 min.
    # Hasta el 2026-10-31 esto contaba por correo desde 3 fallos: enseñaba
    # gente que no estaba bloqueada y ocultaba la IP que sí lo estaba.
    threshold = datetime.now(UTC) - timedelta(minutes=LOCKOUT_WINDOW_MINUTES)

    query = (
        select(LoginAttempt.email, LoginAttempt.ip, func.count(LoginAttempt.id).label("fail_count"))
        .where(LoginAttempt.success == False, LoginAttempt.created_at >= threshold)
        .group_by(LoginAttempt.email, LoginAttempt.ip)
        .having(func.count(LoginAttempt.id) >= LOCKOUT_MIN_FAILURES)
        .order_by(desc("fail_count"))
    )
    lockouts = (await db.execute(query)).all()

    return {
        "lockouts": [
            {"email": e[0], "ip": e[1], "failed_attempts": e[2]}
            for e in lockouts
        ],
        "active_only": active_only,
        "rule": {"window_minutes": LOCKOUT_WINDOW_MINUTES, "min_failures": LOCKOUT_MIN_FAILURES},
    }


@router.get("/security/ip-analysis", dependencies=[Depends(require_admin)])
async def get_security_ip_analysis(
    ip: str = Query(...),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    failed_logins = await db.execute(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.ip == ip,
            LoginAttempt.success == False,
        )
    )
    failed = failed_logins.scalar() or 0
    
    successful_logins = await db.execute(
        select(func.count(LoginAttempt.id)).where(
            LoginAttempt.ip == ip,
            LoginAttempt.success == True,
        )
    )
    successful = successful_logins.scalar() or 0
    
    return {
        "ip": ip,
        "failed_logins": failed,
        "successful_logins": successful,
        "reputation": "clean" if failed == 0 else "suspicious",
    }


@router.get("/security/rate-limit-hits", dependencies=[Depends(require_admin)])
async def get_rate_limit_hits() -> dict[str, Any]:
    from app.core.rate_limiter import get_rate_limit_stats

    return get_rate_limit_stats().summary()


@router.get("/content/gaps", dependencies=[Depends(require_admin)])
async def get_content_gaps(
    language: str = Query(default="es", pattern="^(es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    skills = await db.execute(select(Skill))
    all_skills = skills.scalars().all()
    # 47.9: el recuento era un 0 fijo. Preguntas de práctica con enunciado en el
    # idioma pedido; el banco reservado del simulacro no cuenta (ADR-53 §4).
    text_col = Question.question_es if language == "es" else Question.question_en
    counts: dict[str, int] = {
        row[0]: row[1]
        for row in (
            await db.execute(
                select(Question.skill_id, func.count(Question.id))
                .where(Question.pool == "practica", func.length(text_col) > 0)
                .group_by(Question.skill_id)
            )
        ).all()
    }

    return {
        "language": language,
        "total_skills": len(all_skills),
        "coverage": {
            s.id: {
                "name_es": getattr(s, "name_es", ""),
                "name_en": getattr(s, "name_en", ""),
                "question_count": counts.get(s.id, 0),
            }
            for s in all_skills
        },
    }


@router.get("/content/parity", dependencies=[Depends(require_admin)])
async def get_content_parity(
    segment: str = Query(default="questions", pattern="^(questions|lessons)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Verify parity between ES and EN content (all questions should have both versions)."""
    # 47.9: antes «asumía» que todas tenían los dos idiomas y devolvía 100 %.
    # Se cuentan los enunciados no vacíos de cada idioma; sin preguntas, no hay dato.
    es = (await db.execute(select(func.count(Question.id)).where(func.length(Question.question_es) > 0))).scalar() or 0
    en = (await db.execute(select(func.count(Question.id)).where(func.length(Question.question_en) > 0))).scalar() or 0
    top = max(es, en)

    return {
        "segment": segment,
        "es_count": es,
        "en_count": en,
        "parity_percent": round(min(es, en) / top * 100, 2) if top else None,
    }


@router.get("/ops/health", dependencies=[Depends(require_admin)])
async def get_ops_health(
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    try:
        await db.execute(select(func.now()))
        db_status = "ok"
    except Exception:  # el health responde siempre, pero deja traza en el log
        logger.exception("admin /ops/health: la consulta a la base de datos fallo")
        db_status = "error"
    
    return {
        "status": "healthy" if db_status == "ok" else "unhealthy",
        "database": db_status,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/ops/errors", dependencies=[Depends(require_admin)])
async def get_ops_errors(
    window: str = Query(default="1h", pattern="^(1h|24h)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    # 47.9 (verificador §7, ronda 6): contaba filas de AuditLog con «error» en
    # la acción, y ninguna acción de auditoría lo lleva (core/security.py):
    # salía 0 siempre, en verde. Los errores viven en Sentry, no en la base, así
    # que aquí no hay recuento que dar.
    return {
        "window": window,
        "error_count": None,
        # 47.9: era la cadena fija «low». No hay recuento de peticiones con el que
        # dividir, así que no hay tasa que dar.
        "error_rate": None,
    }


@router.get("/ops/database", dependencies=[Depends(require_admin)])
async def get_ops_database(
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    user_count = await db.execute(select(func.count(User.id)))
    users = user_count.scalar() or 0
    
    session_count = await db.execute(select(func.count(StudySession.id)))
    sessions = session_count.scalar() or 0
    
    response_count = await db.execute(select(func.count(Response.id)))
    responses = response_count.scalar() or 0
    
    return {
        "tables": {
            "users": users,
            "study_sessions": sessions,
            "responses": responses,
        },
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/gdpr/exports", dependencies=[Depends(require_owner)])
async def get_gdpr_exports(
    status: str = Query(default="pending", pattern="^(pending|completed)$"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    query = select(GDPRRequest).where(
        GDPRRequest.request_type == "export",
        GDPRRequest.status == status,
    ).order_by(desc(GDPRRequest.created_at)).limit(limit).offset(offset)
    
    result = await db.execute(query)
    requests = result.scalars().all()
    
    return {
        "exports": [
            {
                "id": str(r.id),
                "user_id": str(r.user_id),
                "status": r.status,
                "export_url": r.export_url,
                "created_at": r.created_at.isoformat(),
            }
            for r in requests
        ],
        "limit": limit,
        "offset": offset,
    }


@router.get("/gdpr/deletions", dependencies=[Depends(require_owner)])
async def get_gdpr_deletions(
    status: str = Query(default="pending", pattern="^(pending|completed|cancelled)$"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    query = select(GDPRRequest).where(
        GDPRRequest.request_type == "deletion",
        GDPRRequest.status == status,
    ).order_by(desc(GDPRRequest.created_at)).limit(limit).offset(offset)
    
    result = await db.execute(query)
    requests = result.scalars().all()
    
    return {
        "deletions": [
            {
                "id": str(r.id),
                "user_id": str(r.user_id),
                "status": r.status,
                "created_at": r.created_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in requests
        ],
        "limit": limit,
        "offset": offset,
    }


@router.post("/gdpr/deletions/{user_id}/cancel")
async def cancel_gdpr_deletion(
    user_id: uuid.UUID,
    payload: ReasonRequest,
    request: Request,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Cancel pending deletion requests once; identical retries recover the result."""
    claim = await reserve_admin_action(
        db,
        request,
        actor_id=owner.id,
        target_user_id=None,
        target_ref=user_id,
        action="cancel_deletion",
        idempotency_key=idempotency_key,
        payload={"reason": payload.reason},
        reason=payload.reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    # Preserve the deletion lifecycle lock order: user first, then GDPR requests.
    user = await account_deletion.lock_user_for_lifecycle(db, user_id)
    if user is None:
        await fail_admin_action(db, claim, status_code=404, reason="user_not_found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    pending_result = await db.execute(
        select(GDPRRequest)
        .where(
            GDPRRequest.user_id == user_id,
            GDPRRequest.request_type == "deletion",
            GDPRRequest.status == "pending",
        )
        .order_by(desc(GDPRRequest.created_at), desc(GDPRRequest.id))
        .with_for_update()
    )
    pending_rows = list(pending_result.scalars().all())
    if not pending_rows:
        await fail_admin_action(
            db, claim, status_code=404, reason="no_pending_deletion_request"
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No pending deletion request found",
        )

    pending = pending_rows[0]
    cancelled_at = datetime.now(UTC)
    for row in pending_rows:
        row.status = "cancelled"
        row.completed_at = cancelled_at

    # Canceling a deletion does not lift an independent suspension.
    state = await account_lifecycle.after_deletion_cancelled(db, user)
    response = {
        "id": str(pending.id),
        "status": "cancelled",
        "reactivated": state.active,
    }
    claim.log.target_user_id = user_id
    complete_admin_action(claim, response)
    await db.commit()
    return response

@router.get("/billing/provider-events", dependencies=[Depends(require_owner)])
async def list_billing_provider_events(
    event_status: Literal["manual_review", "reviewed"] = Query(default="manual_review"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Owner-only queue of minimal Stripe/RevenueCat event metadata.

    It deliberately does not return webhook bodies, customer email, card data or
    provider credentials. 'reviewed' means a human inspected the event, not that
    an external refund/cancellation was performed.
    """
    base = select(BillingProviderEvent).where(BillingProviderEvent.status == event_status)
    total = await db.scalar(
        select(func.count()).select_from(BillingProviderEvent).where(
            BillingProviderEvent.status == event_status
        )
    ) or 0
    rows = (
        await db.execute(
            base.order_by(
                BillingProviderEvent.processed_at.desc(),
                BillingProviderEvent.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return {
        "events": [
            {
                "id": str(row.id),
                "provider": row.provider,
                "event_id": row.event_id,
                "event_type": row.event_type,
                "user_id": str(row.user_id),
                "entity_id": row.entity_id,
                "occurred_at": row.occurred_at.isoformat(),
                "processed_at": row.processed_at.isoformat(),
                "status": row.status,
            }
            for row in rows
        ],
        "total": int(total),
        "limit": limit,
        "offset": offset,
    }


@router.post("/billing/provider-events/{provider_event_id}/review")
async def mark_billing_provider_event_reviewed(
    provider_event_id: uuid.UUID,
    payload: ReasonRequest,
    request: Request,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Mark one event as inspected; this never performs an external payment action."""
    claim = await reserve_admin_action(
        db,
        request,
        actor_id=owner.id,
        target_user_id=None,
        target_ref=provider_event_id,
        action="review_billing_provider_event",
        idempotency_key=idempotency_key,
        payload={"reason": payload.reason},
        reason=payload.reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    event = await db.scalar(
        select(BillingProviderEvent)
        .where(BillingProviderEvent.id == provider_event_id)
        .with_for_update()
    )
    if event is None:
        await fail_admin_action(db, claim, status_code=404, reason="billing_event_not_found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Billing event not found")
    if event.status != "manual_review":
        await fail_admin_action(
            db, claim, status_code=409, reason="billing_event_not_pending_review"
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Billing event is not pending review",
        )

    event.status = "reviewed"
    response = {
        "id": str(event.id),
        "event_id": event.event_id,
        "status": event.status,
    }
    claim.log.target_user_id = event.user_id
    complete_admin_action(claim, response)
    await db.commit()
    return response

def _billing_mode() -> str:
    """Con qué cuenta de Paddle corre el servidor (H.29: web = Paddle, sin Stripe).

    Hasta el 2026-10-31 esto leía `STRIPE_SECRET_KEY`, así que con Paddle en
    live seguía rotulando los ingresos como «modo prueba». Sin clave = sin
    cobro configurado; `PADDLE_ENVIRONMENT=production` con clave = cobros
    reales; cualquier otra cosa = sandbox. El panel lo enseña junto a cada
    cifra para que nadie lea una cifra de sandbox como ingreso.
    """
    if not settings.PADDLE_API_KEY:
        return "unconfigured"
    return "live" if settings.PADDLE_ENVIRONMENT == "production" else "sandbox"


def _billing_fields() -> dict[str, str]:
    mode = _billing_mode()
    return {
        "source": "db",
        "billing_provider": "paddle",
        "billing_mode": mode,
        "status": "live" if mode == "live" else "test_mode",
    }


# P0-D (2026-11-01): una sola definición de «de pago» y de «cliente» para todas
# las cifras de negocio del panel (MRR, de pago, conversión, bajas, KPI).
# Antes contaban también las suscripciones en prueba, que no han cobrado nada,
# y la cuenta del dueño.
PAYING_STATUSES: tuple[str, ...] = ("active",)


def _paying() -> Any:
    return User.subscription_status.in_(PAYING_STATUSES)


def _real_users() -> Any:
    """Fuera el dueño (por su rol) y las cuentas marcadas internas (pruebas, equipo)."""
    return and_(User.role != "owner", User.is_internal.is_(False))


def _price_for(tier: str | None) -> float:
    return {
        "plus": settings.PLAN_PRICE_PLUS_USD,
        "pro": settings.PLAN_PRICE_PRO_USD,
        "creator": settings.PLAN_PRICE_CREATOR_USD,
    }.get(tier or "", 0.0)


def _segment_filter(query: Any, segment: str) -> Any:
    if segment != "all":
        query = query.where(User.language == segment)
    return query


@router.get("/revenue/mrr", dependencies=[Depends(require_owner)])
async def get_revenue_mrr(
    month: str = Query(default=None),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Monthly recurring revenue, optionally filtered by language segment.

    Counted from the DB: one row per user whose ``subscription_status`` is
    ``active`` or ``trialing``, priced with the tier table in settings.
    Returns real zeros while nobody has subscribed — never a constant.
    """
    query = select(User.subscription_tier, func.count()).where(
        _paying(), _real_users()
    )
    query = _segment_filter(query, segment).group_by(User.subscription_tier)
    rows = (await db.execute(query)).all()

    by_tier = {tier or "unknown": count for tier, count in rows}
    mrr = round(sum(_price_for(tier) * count for tier, count in rows), 2)
    trialing_q = _segment_filter(
        select(func.count()).select_from(User)
        .where(User.subscription_status == "trialing", _real_users()),
        segment,
    )
    trialing = (await db.execute(trialing_q)).scalar() or 0

    return {
        "month": month or datetime.now(UTC).strftime("%Y-%m"),
        "mrr": mrr,
        "active_subscriptions": sum(by_tier.values()),
        "trialing_subscriptions": trialing,
        "by_tier": by_tier,
        "price_table_usd": {
            "plus": settings.PLAN_PRICE_PLUS_USD,
            "pro": settings.PLAN_PRICE_PRO_USD,
            "creator": settings.PLAN_PRICE_CREATOR_USD,
        },
        "segment": segment,
        **_billing_fields(),
    }


@router.get("/revenue/conversions", dependencies=[Depends(require_owner)])
async def get_revenue_conversions(
    range_days: int = Query(default=7, ge=1, le=365),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Registered users vs. those who ended up paying, in the same window."""
    cutoff = datetime.now(UTC) - timedelta(days=range_days)

    registered_q = _segment_filter(
        select(func.count()).select_from(User).where(User.created_at >= cutoff, _real_users()), segment
    )
    registered = (await db.execute(registered_q)).scalar() or 0

    converted_q = _segment_filter(
        select(func.count())
        .select_from(User)
        .where(User.created_at >= cutoff)
        .where(_paying(), _real_users()),
        segment,
    )
    converted = (await db.execute(converted_q)).scalar() or 0

    return {
        "range_days": range_days,
        "registered": registered,
        "conversions": converted,
        "conversion_rate": round(converted / registered, 4) if registered else None,
        "segment": segment,
        **_billing_fields(),
    }


@router.get("/revenue/churn", dependencies=[Depends(require_owner)])
async def get_revenue_churn(
    window: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Cancelled subscriptions in the window over (active now + cancelled in the window).

    47.9 (ronda 8): el docstring decía «la base de pago al empezar»; la cuenta
    real es esta, y el panel la rotula así."""
    days = int(window.removesuffix("d"))
    cutoff = datetime.now(UTC) - timedelta(days=days)

    cancelled_q = _segment_filter(
        select(func.count())
        .select_from(User)
        .where(User.subscription_status == "canceled", _real_users())
        # Ronda 10: sin tope, una baja programada para el mes que viene contaba
        # ya como baja del periodo.
        .where(User.subscription_expires_at >= cutoff)
        .where(User.subscription_expires_at <= datetime.now(UTC)),
        segment,
    )
    cancelled = (await db.execute(cancelled_q)).scalar() or 0

    active_q = _segment_filter(
        select(func.count())
        .select_from(User)
        .where(_paying(), _real_users()),
        segment,
    )
    active = (await db.execute(active_q)).scalar() or 0

    base = active + cancelled
    return {
        "window": window,
        "churn_rate": round(cancelled / base, 4) if base else None,
        "cancelled_subscriptions": cancelled,
        "active_subscriptions": active,
        "segment": segment,
        **_billing_fields(),
    }


@router.get("/economy/credits", dependencies=[Depends(require_admin)])
async def get_economy_credits(
    user_id: uuid.UUID | None = Query(default=None),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    cutoff = datetime.now(UTC) - timedelta(days=days)

    def _segment_filter(q: Any) -> Any:
        if segment != "all":
            return q.select_from(CreditLedger).join(User).where(
                User.language == segment, CreditLedger.created_at >= cutoff,
            )
        return q.where(CreditLedger.created_at >= cutoff)

    emitted_q = _segment_filter(
        select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(CreditLedger.amount > 0)
    )
    spent_q = _segment_filter(
        select(func.coalesce(func.sum(func.abs(CreditLedger.amount)), 0)).where(
            CreditLedger.amount < 0, CreditLedger.reason.in_(_SPEND_REASONS),
        )
    )
    expired_q = _segment_filter(
        select(func.coalesce(func.sum(func.abs(CreditLedger.amount)), 0)).where(
            CreditLedger.reason == "expire",
        )
    )
    by_reason_q = _segment_filter(
        select(CreditLedger.reason, func.sum(CreditLedger.amount).label("total"))
    ).group_by(CreditLedger.reason)

    emitted = (await db.execute(emitted_q)).scalar() or 0
    spent = (await db.execute(spent_q)).scalar() or 0
    expired = (await db.execute(expired_q)).scalar() or 0

    sink_source_ratio = round(spent / emitted, 4) if emitted else None
    inflation_alert = emitted > spent * 3 and days >= 30

    by_reason_rows = (await db.execute(by_reason_q)).all()
    by_reason = {r.reason: int(r.total) for r in by_reason_rows}

    # 47.9 (ronda 7): la lista iba sin periodo bajo «Créditos en N días».
    query = (
        select(CreditLedger)
        .where(CreditLedger.created_at >= cutoff)
        .order_by(desc(CreditLedger.created_at))
    )
    if user_id:
        query = query.where(CreditLedger.user_id == user_id)
    if segment != "all":
        query = query.select_from(CreditLedger).join(User).where(User.language == segment)

    result = await db.execute(query.limit(limit).offset(offset))
    ledger_entries = result.scalars().all()

    return {
        "summary": {
            "days": days,
            "emitted": int(emitted),
            "spent": int(spent),
            "expired": int(expired),
            "net": int(emitted) - int(spent) - int(expired),
            "sink_source_ratio": sink_source_ratio,
            "inflation_alert": inflation_alert,
            "by_reason": by_reason,
        },
        "entries": [
            {
                "id": str(e.id),
                "user_id": str(e.user_id),
                "amount": e.amount,
                "reason": e.reason,
                "ref_type": e.ref_type,
                "ref_id": e.ref_id,
                "expires_at": e.expires_at.isoformat() if e.expires_at else None,
                "created_at": e.created_at.isoformat(),
            }
            for e in ledger_entries
        ],
        "limit": limit,
        "offset": offset,
        "segment": segment,
    }


_REFERRAL_STATUS = "(pending|activated|credited|rejected|clawed_back)"


@router.get("/economy/referrals", dependencies=[Depends(require_admin)])
async def get_economy_referrals(
    # Estados reales de Referral (ADR-35): pending → activated → credited, o
    # rejected; clawed_back tras un clawback (§3.5). Uno o varios separados por
    # comas: el clawback pide «activated,credited» al servidor, porque filtrar en
    # el cliente los 100 últimos de cualquier estado dejaba fuera a los antiguos
    # (44.3, verificador de 47.9).
    status: str = Query(default="all", pattern=f"^(all|{_REFERRAL_STATUS}(,{_REFERRAL_STATUS})*)$"),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    base = select(Referral)
    if status != "all":
        base = base.where(Referral.status.in_(status.split(",")))
    if segment != "all":
        base = base.join(User, User.id == Referral.referrer_id).where(User.language == segment)

    # El total es el del filtro (con el segmento), no el de la página: el panel pagina con él.
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    result = await db.execute(base.order_by(desc(Referral.created_at), desc(Referral.id)).limit(limit).offset(offset))
    referrals = result.scalars().all()

    return {
        "referrals": [
            {
                "id": str(r.id),
                "referrer_id": str(r.referrer_id),
                "referred_id": str(r.referred_id),
                "status": r.status,
                "activated_at": r.activated_at.isoformat() if r.activated_at else None,
                "credited_at": r.credited_at.isoformat() if r.credited_at else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in referrals
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
        "segment": segment,
    }


class ClawbackRequest(BaseModel):
    reason: Literal["refund", "ban", "fraud"]


@router.post("/economy/referrals/{referral_id}/clawback")
async def clawback_referral(
    referral_id: uuid.UUID,
    body: ClawbackRequest,
    request: Request,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Reverse a credited referral once; the ledger and action result commit together."""
    from app.core.security import log_audit_event
    from app.services.economy import ReferralService

    claim = await reserve_admin_action(
        db,
        request,
        actor_id=admin.id,
        target_user_id=None,
        target_ref=referral_id,
        action="referral_clawback",
        idempotency_key=idempotency_key,
        payload={"reason": body.reason},
        reason=body.reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    try:
        result = await ReferralService.clawback(db, referral_id, body.reason)
    except ValueError as exc:
        code = status.HTTP_404_NOT_FOUND if str(exc) == "referral_not_found" else status.HTTP_409_CONFLICT
        await fail_admin_action(
            db, claim, status_code=code, reason=str(exc)[:200]
        )
        raise HTTPException(code, str(exc)) from exc

    # Read the referrer only after the service has acquired the referral lock;
    # do not let an earlier identity-map read supply stale relationship data.
    referrer_id = await db.scalar(
        select(Referral.referrer_id).where(Referral.id == referral_id)
    )
    claim.log.target_user_id = referrer_id
    response = dict(result)
    complete_admin_action(claim, response)
    await db.commit()
    # This secondary audit event is intentionally after commit. A same-key retry
    # returns above and cannot emit it a second time.
    await log_audit_event(
        admin.id,
        "referral_clawback",
        metadata={
            "referral_id": str(referral_id),
            "reason": body.reason,
            "recovered": result["recovered_credits"],
            "milestone_revoked": result["milestone_revoked"],
        },
    )
    return response

@router.get("/economy/k-factor", dependencies=[Depends(require_admin)])
async def get_economy_k_factor(
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    query_total = select(func.count(User.id))
    if segment != "all":
        query_total = query_total.where(User.language == segment)
    
    total_users = await db.execute(query_total)
    total = total_users.scalar() or 0
    
    # «completed» no lo escribe nadie: el éxito de un referido es «credited».
    query_referrals = select(func.count(Referral.id)).where(Referral.status == "credited")
    if segment != "all":
        query_referrals = query_referrals.select_from(Referral).join(User, User.id == Referral.referrer_id).where(User.language == segment)
    
    completed_referrals = await db.execute(query_referrals)
    completed = completed_referrals.scalar() or 0
    
    # 47.9: sin alumnos no hay factor K (antes 0, que se lee «nadie invita»).
    return {
        "k_factor": round(completed / total, 4) if total > 0 else None,
        "total_users": total,
        "successful_referrals": completed,
        "segment": segment,
    }

# ── Economy scorecard (29.12, ECONOMIA.md §7) ─────────────────────────────


SCORECARD_TARGETS: dict[str, dict[str, float]] = {
    "referral_registration_pct": {"m3": 5, "m6": 15, "m12": 25},
    "k_factor": {"m3": 0.1, "m6": 0.3, "m12": 0.5},
    "fraud_pct": {"m3": 2, "m6": 2, "m12": 2},
    "sink_source_ratio": {"m3": 0.6, "m6": 0.7, "m12": 0.8},
    "promo_redemption_rate": {"m3": 10, "m6": 15, "m12": 20},
}


@router.get("/economy/scorecard", dependencies=[Depends(require_admin)])
async def get_economy_scorecard(
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    days: int = Query(default=30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Economy scorecard: 5 live metrics against month 3/6/12 targets (ECONOMIA.md §7)."""
    from app.models.economy import PromoCode, PromoCodeRedemption

    cutoff = datetime.now(UTC) - timedelta(days=days)

    total_users_q = select(func.count(User.id)).where(User.created_at >= cutoff)
    if segment != "all":
        total_users_q = total_users_q.where(User.language == segment)
    total_users = (await db.execute(total_users_q)).scalar() or 0

    # % de registros vía referido: cuenta cada registro con código, esté o no activado.
    referred_q = select(func.count(Referral.id)).where(Referral.created_at >= cutoff)
    if segment != "all":
        referred_q = referred_q.join(User, User.id == Referral.referred_id).where(User.language == segment)
    referred_count = (await db.execute(referred_q)).scalar() or 0

    referral_pct = round(referred_count / total_users * 100, 2) if total_users else None

    # 47.9 (ronda 7): el K iba de todos los tiempos bajo «N días». Referidos
    # abonados en el periodo sobre las altas del periodo, como referral_pct.
    k_q = select(func.count(Referral.id)).where(
        Referral.status == "credited", Referral.created_at >= cutoff
    )
    if segment != "all":
        k_q = k_q.join(User, User.id == Referral.referrer_id).where(User.language == segment)
    k_completed = (await db.execute(k_q)).scalar() or 0
    k_factor = round(k_completed / total_users, 4) if total_users else None

    from app.models.antifraud import FraudReviewQueue

    fraud_q = select(func.count(FraudReviewQueue.id)).where(
        FraudReviewQueue.created_at >= cutoff,
    )
    total_activations_q = select(func.count(Referral.id)).where(
        Referral.created_at >= cutoff,
    )
    # 47.9 (ronda 7): sin esto, la vista de un segmento enseñaba el fraude global.
    if segment != "all":
        fraud_q = fraud_q.join(User, User.id == FraudReviewQueue.referrer_id).where(User.language == segment)
        total_activations_q = total_activations_q.join(User, User.id == Referral.referrer_id).where(
            User.language == segment
        )
    fraud_count = (await db.execute(fraud_q)).scalar() or 0
    total_activations = (await db.execute(total_activations_q)).scalar() or 0
    fraud_pct = round(fraud_count / total_activations * 100, 2) if total_activations else None

    emitted_q = select(func.coalesce(func.sum(CreditLedger.amount), 0)).where(
        CreditLedger.amount > 0, CreditLedger.created_at >= cutoff,
    )
    spent_q = select(func.coalesce(func.sum(func.abs(CreditLedger.amount)), 0)).where(
        CreditLedger.amount < 0, CreditLedger.reason.in_(_SPEND_REASONS),
        CreditLedger.created_at >= cutoff,
    )
    if segment != "all":
        emitted_q = emitted_q.select_from(CreditLedger).join(User).where(User.language == segment)
        spent_q = spent_q.select_from(CreditLedger).join(User).where(User.language == segment)
    emitted = (await db.execute(emitted_q)).scalar() or 0
    spent = (await db.execute(spent_q)).scalar() or 0
    sink_source = round(spent / emitted, 4) if emitted else None

    total_promos_q = select(func.count(PromoCode.id)).where(PromoCode.created_at >= cutoff)
    # Ronda 8: de los códigos creados en el periodo, cuántos se han canjeado
    # (antes contaba canjes de códigos viejos y la tasa podía pasar del 100 %).
    redeemed_promos_q = (
        select(func.count(func.distinct(PromoCodeRedemption.promo_code_id)))
        .join(PromoCode, PromoCode.id == PromoCodeRedemption.promo_code_id)
        .where(PromoCode.created_at >= cutoff)
    )
    # Ronda 8: con un segmento, los códigos de ese idioma (PromoCode.language);
    # la ronda 7 decía, mal, que un código no tiene idioma y devolvía None.
    if segment != "all":
        total_promos_q = total_promos_q.where(PromoCode.language == segment)
        redeemed_promos_q = redeemed_promos_q.where(PromoCode.language == segment)
    total_promos = (await db.execute(total_promos_q)).scalar() or 0
    redeemed_promos = (await db.execute(redeemed_promos_q)).scalar() or 0
    promo_rate = round(redeemed_promos / total_promos * 100, 2) if total_promos else None

    # 47.9: sin denominador el valor es None y el estado «no_data»; antes un 0
    # de fraude salía «green» y un 0 de referidos «red» sin haber nada medido.
    def _status(key: str, value: float | None) -> str:
        if value is None:
            return "no_data"
        targets = SCORECARD_TARGETS[key]
        if key == "fraud_pct":
            return "green" if value <= targets["m3"] else "red"
        return "green" if value >= targets["m3"] else "yellow" if value >= targets["m3"] * 0.5 else "red"

    metrics = [
        {"key": "referral_registration_pct", "value": referral_pct, "unit": "%", "status": _status("referral_registration_pct", referral_pct)},
        {"key": "k_factor", "value": k_factor, "unit": "", "status": _status("k_factor", k_factor)},
        {"key": "fraud_pct", "value": fraud_pct, "unit": "", "status": _status("fraud_pct", fraud_pct)},
        {"key": "sink_source_ratio", "value": sink_source, "unit": "", "status": _status("sink_source_ratio", sink_source)},
        {"key": "promo_redemption_rate", "value": promo_rate, "unit": "%", "status": _status("promo_redemption_rate", promo_rate)},
    ]

    return {
        "days": days,
        "segment": segment,
        "metrics": metrics,
        "targets": SCORECARD_TARGETS,
    }


# ── Tutor usage (22.16 / 38.6) ────────────────────────────────────────────

@router.get("/ops/tutor-usage", dependencies=[Depends(require_admin)])
async def get_tutor_usage(
    days: int = Query(default=7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    from app.models.tutor_usage import TutorUsage

    # 47.9 (ronda 11): «N días» son hoy y los N − 1 anteriores; con `days` a secas
    # entraban N + 1 fechas.
    cutoff = (datetime.now(UTC) - timedelta(days=days - 1)).date()

    rows = (
        await db.execute(
            select(
                TutorUsage.user_id,
                User.email,
                User.subscription_tier,
                func.sum(TutorUsage.explanations).label("total"),
                func.count(TutorUsage.day).label("active_days"),
            )
            .join(User, User.id == TutorUsage.user_id)
            .where(TutorUsage.day >= cutoff)
            .group_by(TutorUsage.user_id, User.email, User.subscription_tier)
            .order_by(desc("total"))
        )
    ).all()

    daily = (
        await db.execute(
            select(
                TutorUsage.day,
                func.sum(TutorUsage.explanations).label("total"),
                func.count(TutorUsage.user_id.distinct()).label("users"),
            )
            .where(TutorUsage.day >= cutoff)
            .group_by(TutorUsage.day)
            .order_by(TutorUsage.day)
        )
    ).all()

    return {
        "days": days,
        "per_user": [
            {
                "user_id": str(r.user_id),
                "email": r.email,
                "tier": r.subscription_tier,
                "total_explanations": r.total,
                "active_days": r.active_days,
            }
            for r in rows
        ],
        "per_day": [
            {"day": str(r.day), "total": r.total, "users": r.users}
            for r in daily
        ],
    }


# ── Correo (H.30) ─────────────────────────────────────────────────────────

@router.get("/email/status")
async def get_email_status(_: User = Depends(require_owner)) -> dict[str, Any]:
    """Si el correo sale de la maquina, y por donde.

    Existe porque durante un dia entero nadie pudo responder a esto sin leer el
    codigo: `POST /auth/forgot-password` devolvia 200 tanto si el correo salia
    como si se escribia en un log y se tiraba. No devuelve ninguna credencial,
    solo si la hay.
    """
    from app.services import email as email_svc

    return email_svc.describe_config()


@router.post("/email/test")
async def post_email_test(
    request: Request,
    to: str | None = Query(default=None, description="Destination; defaults to the Owner"),
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    user: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Send one test email per key; uncertain provider outcomes remain pending."""
    import asyncio

    from app.services import email as email_svc

    destino = to or user.email
    claim = await reserve_admin_action(
        db,
        request,
        actor_id=user.id,
        target_user_id=user.id,
        target_ref=user.id,
        action="email_test",
        idempotency_key=idempotency_key,
        payload={"to": destino},
    )
    if claim.replayed:
        data = claim.replay_data or {}
        return {"sent": True, "provider": data["provider"], "to": destino}

    asunto = "Whetzy: prueba de configuracion de correo"
    cuerpo = (
        "<h2>Funciona.</h2>"
        "<p>Si estas leyendo esto, el backend de Whetzy puede enviar correo y "
        "recuperar la contrasena ya no deja a nadie fuera de su cuenta.</p>"
    )

    # The pending reservation must be durable before the external side effect.
    await db.commit()
    try:
        provider = await asyncio.to_thread(email_svc._send_now, destino, asunto, cuerpo)
    except email_svc.EmailProviderRejectedError as exc:
        # Persist only a bounded provider classification; never store the raw
        # provider body, recipient details or exception text.
        rejection_reason = f"provider_rejected:{exc.provider}"
        if exc.status_code is not None:
            rejection_reason += f":{exc.status_code}"
        await fail_admin_action(
            db, claim, status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            reason=rejection_reason,
        )
        logger.warning(
            "email_test_provider_rejected provider=%s status_code=%s to=%s",
            exc.provider, exc.status_code, email_svc.mask_email(destino),
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "El proveedor rechazó explícitamente el envío. "
                "El fallo queda registrado y no se repetirá automáticamente."
            ),
        ) from exc
    except Exception as exc:
        # A transport exception or ambiguous provider response cannot prove
        # non-acceptance. Keep the durable action pending; never auto-send again.
        logger.error(
            "email_test_outcome_unknown to=%s error_type=%s",
            email_svc.mask_email(destino),
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No se pudo confirmar el resultado del envío. "
                "La operación queda pendiente y no se repetirá automáticamente."
            ),
        ) from exc

    complete_admin_action(
        claim,
        {"provider": provider, "to_self": destino == user.email},
    )
    await db.commit()
    return {"sent": True, "provider": provider, "to": destino}

# ── KPI dashboard (38.0) ────────────────────────────────────────────────────

_KPI_OBJECTIVES = {
    "registered":    {"m3": 500, "m6": 2_000, "m12": 10_000},
    "paying":        {"m3": 25,  "m6": 200,   "m12": 1_000},
    "mrr_usd":       {"m3": 375, "m6": 3_000, "m12": 15_000},
    "retention_d30": {"m3": 5.0, "m6": 8.0,   "m12": 10.0},
    "nps":           {"m3": None, "m6": None, "m12": None},
    "k_factor":      {"m3": 0.1, "m6": 0.3,  "m12": 0.5},
    "referral_pct":  {"m3": 5.0, "m6": 15.0, "m12": 25.0},
}


@router.get("/kpi/dashboard", dependencies=[Depends(require_owner)])
async def get_kpi_dashboard(
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Consolidated KPI dashboard (38.0 / ADR-32).

    Returns each KPI with its current value, the query source, and
    M3/M6/M12 objectives. `value` is None where there is no data (47.9: it
    used to be the Spanish string "sin dato", which the contract could not tell
    apart from any other invented placeholder).
    """
    now = datetime.now(UTC)

    total_q = select(func.count(User.id)).where(_real_users())
    if segment != "all":
        total_q = total_q.where(User.language == segment)
    total = (await db.execute(total_q)).scalar() or 0

    paying_q = select(func.count(User.id)).where(
        _paying(), _real_users()
    )
    if segment != "all":
        paying_q = paying_q.where(User.language == segment)
    paying = (await db.execute(paying_q)).scalar() or 0

    mrr_q = select(User.subscription_tier, func.count()).where(
        _paying(), _real_users()
    )
    if segment != "all":
        mrr_q = mrr_q.where(User.language == segment)
    mrr_q = mrr_q.group_by(User.subscription_tier)
    mrr_rows = (await db.execute(mrr_q)).all()
    mrr = round(sum(_price_for(tier) * cnt for tier, cnt in mrr_rows), 2)

    # D30 retention: users created >= 30 days ago who had a session in last 7 days.
    d30_cutoff = now - timedelta(days=30)
    eligible_q = select(func.count(User.id)).where(User.created_at <= d30_cutoff)
    if segment != "all":
        eligible_q = eligible_q.where(User.language == segment)
    eligible = (await db.execute(eligible_q)).scalar() or 0

    if eligible > 0:
        retained_q = (
            select(func.count(func.distinct(StudySession.user_id)))
            .select_from(StudySession)
            .join(User)
            .where(User.created_at <= d30_cutoff, StudySession.started_at >= now - timedelta(days=7))
        )
        if segment != "all":
            retained_q = retained_q.where(User.language == segment)
        retained = (await db.execute(retained_q)).scalar() or 0
        d30: float | None = round(retained / eligible * 100, 2)
    else:
        d30 = None

    referral_q = select(func.count(Referral.id)).where(Referral.status == "credited")
    if segment != "all":
        referral_q = (
            referral_q.select_from(Referral)
            .join(User, User.id == Referral.referrer_id)
            .where(User.language == segment)
        )
    completed_refs = (await db.execute(referral_q)).scalar() or 0
    k_factor = round(completed_refs / total, 4) if total > 0 else None
    referral_pct = round(completed_refs / total * 100, 2) if total > 0 else None

    def _val_or_none(v: Any) -> Any:
        return None if total == 0 else v

    kpis = {
        "registered":    {"value": _val_or_none(total), "query": "SELECT count(*) FROM users WHERE role <> 'owner' AND NOT is_internal", "objectives": _KPI_OBJECTIVES["registered"]},
        "paying":        {"value": _val_or_none(paying), "query": "SELECT count(*) FROM users WHERE subscription_status = 'active' AND role <> 'owner' AND NOT is_internal", "objectives": _KPI_OBJECTIVES["paying"]},
        "mrr_usd":       {"value": _val_or_none(mrr), "query": "SUM(tier_price) WHERE subscription_status = 'active' AND role <> 'owner' AND NOT is_internal", "objectives": _KPI_OBJECTIVES["mrr_usd"]},
        "retention_d30": {"value": d30, "query": "users created>=30d ago with session in last 7d / total eligible", "objectives": _KPI_OBJECTIVES["retention_d30"]},
        "nps":           {"value": None, "query": "no NPS survey model yet", "objectives": _KPI_OBJECTIVES["nps"]},
        "k_factor":      {"value": k_factor, "query": "completed_referrals / total_users", "objectives": _KPI_OBJECTIVES["k_factor"]},
        "referral_pct":  {"value": referral_pct, "query": "completed_referrals / total_users * 100", "objectives": _KPI_OBJECTIVES["referral_pct"]},
    }

    return {"segment": segment, "generated_at": now.isoformat(), "kpis": kpis}


# --- 22.1 gap closers: engagement, reports, deploy info -----------------


@router.get("/metrics/engagement", dependencies=[Depends(require_admin)])
async def get_metrics_engagement(
    range_days: int = Query(default=7, ge=1, le=365),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    cutoff = datetime.now(UTC) - timedelta(days=range_days)

    sess_q = select(func.count(StudySession.id)).where(StudySession.started_at >= cutoff)
    resp_q = select(func.count(Response.id)).where(Response.created_at >= cutoff)
    correct_q = select(func.count(Response.id)).where(
        Response.created_at >= cutoff, Response.correct.is_(True)
    )
    duel_q = select(func.count(Duel.id)).where(Duel.created_at >= cutoff)
    duel_completed_q = select(func.count(Duel.id)).where(
        Duel.created_at >= cutoff, Duel.status == "completed"
    )

    if segment != "all":
        sess_q = sess_q.select_from(StudySession).join(User).where(User.language == segment)
        resp_q = (
            resp_q.select_from(Response)
            .join(StudySession)
            .join(User, User.id == StudySession.user_id)
            .where(User.language == segment)
        )
        correct_q = (
            correct_q.select_from(Response)
            .join(StudySession)
            .join(User, User.id == StudySession.user_id)
            .where(User.language == segment)
        )
        duel_q = (
            duel_q.select_from(Duel)
            .join(User, User.id == Duel.challenger_id)
            .where(User.language == segment)
        )
        duel_completed_q = (
            duel_completed_q.select_from(Duel)
            .join(User, User.id == Duel.challenger_id)
            .where(User.language == segment)
        )

    sessions = (await db.execute(sess_q)).scalar() or 0
    total_resp = (await db.execute(resp_q)).scalar() or 0
    correct_resp = (await db.execute(correct_q)).scalar() or 0
    duels_total = (await db.execute(duel_q)).scalar() or 0
    duels_completed = (await db.execute(duel_completed_q)).scalar() or 0

    # 47.9: sin respuestas o sin alumnos elegibles no hay porcentaje: null, no 0.
    accuracy = round(correct_resp / total_resp * 100, 2) if total_resp > 0 else None

    d30_cutoff = datetime.now(UTC) - timedelta(days=30)
    d7_cutoff = datetime.now(UTC) - timedelta(days=7)
    eligible_q = select(func.count(User.id)).where(User.created_at <= d30_cutoff)
    retained_q = (
        select(func.count(func.distinct(StudySession.user_id)))
        .where(
            StudySession.started_at >= d7_cutoff,
            StudySession.user_id.in_(select(User.id).where(User.created_at <= d30_cutoff)),
        )
    )
    if segment != "all":
        eligible_q = eligible_q.where(User.language == segment)
        retained_q = retained_q.where(
            StudySession.user_id.in_(
                select(User.id).where(User.created_at <= d30_cutoff, User.language == segment)
            )
        )
    eligible = (await db.execute(eligible_q)).scalar() or 0
    retained = (await db.execute(retained_q)).scalar() or 0
    retention_d30 = round(retained / eligible * 100, 2) if eligible > 0 else None

    top_skills_q = (
        select(Skill.id, Skill.name_es, Skill.name_en, func.count(Response.id).label("attempts"))
        .select_from(Response)
        .join(Question, Question.id == Response.question_id)
        .join(Skill, Skill.id == Question.skill_id)
        .where(Response.created_at >= cutoff)
        .group_by(Skill.id, Skill.name_es, Skill.name_en)
        .order_by(desc("attempts"))
        .limit(10)
    )
    # 47.9 (verificador §7, ronda 8): la lista ignoraba el segmento.
    if segment != "all":
        top_skills_q = (
            top_skills_q.join(StudySession, StudySession.id == Response.session_id)
            .join(User, User.id == StudySession.user_id)
            .where(User.language == segment)
        )
    rows = (await db.execute(top_skills_q)).all()
    # 47.9: con name_en, para que el panel en inglés no enseñe el nombre en español.
    top_skills = [
        {"skill_id": r[0], "name_es": r[1], "name_en": r[2], "attempts": r[3]} for r in rows
    ]

    return {
        "range_days": range_days,
        "segment": segment,
        "quiz_sessions": sessions,
        "total_responses": total_resp,
        "correct_responses": correct_resp,
        "accuracy_pct": accuracy,
        "retention_d30": retention_d30,
        "duels_total": duels_total,
        "duels_completed": duels_completed,
        "top_skills": top_skills,
    }


@router.get("/reports/recent", dependencies=[Depends(require_admin)])
async def get_recent_reports(
    limit: int = Query(default=50, ge=1, le=200),
    reason: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Los últimos reportes de alumnos, con su nota: la cola que se revisa a mano.
    Incluye los de explicaciones del tutor IA (`ai_explanation`), que llevan el
    texto que vio el alumno. Sin esto, los reportes solo existían como recuento."""
    q = select(QuestionReport).order_by(desc(QuestionReport.created_at)).limit(limit)
    if reason:
        q = q.where(QuestionReport.reason == reason)
    reports = (await db.execute(q)).scalars().all()
    return {
        "reports": [
            {
                "id": str(r.id),
                "question_id": r.question_id,
                "reason": r.reason,
                "notes": r.notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in reports
        ]
    }


@router.get("/metrics/reports", dependencies=[Depends(require_admin)])
async def get_metrics_reports(
    range_days: int = Query(default=30, ge=1, le=365),
    segment: str = Query(default="all", pattern="^(all|es|en)$"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    cutoff = datetime.now(UTC) - timedelta(days=range_days)

    def _seg(q: Any) -> Any:
        if segment != "all":
            return q.select_from(QuestionReport).join(User, QuestionReport.user_id == User.id).where(User.language == segment)
        return q

    total_q = _seg(select(func.count(QuestionReport.id)).where(QuestionReport.created_at >= cutoff))
    total = (await db.execute(total_q)).scalar() or 0

    by_reason_q = _seg(
        select(QuestionReport.reason, func.count(QuestionReport.id).label("count"))
        .where(QuestionReport.created_at >= cutoff)
        .group_by(QuestionReport.reason)
        .order_by(desc("count"))
    )
    by_reason = {r[0]: r[1] for r in (await db.execute(by_reason_q)).all()}

    most_reported_q = _seg(
        select(QuestionReport.question_id, func.count(QuestionReport.id).label("count"))
        .where(QuestionReport.created_at >= cutoff)
        .group_by(QuestionReport.question_id)
        .order_by(desc("count"))
        .limit(10)
    )
    most_reported = [
        {"question_id": r[0], "reports": r[1]}
        for r in (await db.execute(most_reported_q)).all()
    ]

    return {
        "range_days": range_days,
        "segment": segment,
        "total_reports": total,
        "by_reason": by_reason,
        "most_reported": most_reported,
    }


@router.get("/ops/deploy-info", dependencies=[Depends(require_admin)])
async def get_deploy_info(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    import importlib
    import os
    import sys

    # 47.9: lo que no se sabe va como null, no como la cadena «unknown» (el panel
    # la pintaba como fecha: «Invalid Date»).
    # 47.9 (verificador §7, ronda 9): era el fichero que ordena último por nombre
    # (20261022_track_blueprint), no la cabeza (20261022_perfil_publico). Ahora
    # la revisión que la base tiene aplicada, que es lo que interesa al dueño.
    from sqlalchemy import inspect, text

    alembic_head: str | None = None
    # Sin la tabla (base creada sin Alembic, como en los tests) no hay dato.
    if await db.run_sync(lambda s: inspect(s.connection()).has_table("alembic_version")):
        alembic_head = (
            await db.execute(text("SELECT version_num FROM alembic_version"))
        ).scalar()

    app_version = getattr(importlib.import_module("app"), "__version__", None)
    start_time = os.environ.get("APP_START_TIME") or None
    railway_deployment = os.environ.get("RAILWAY_DEPLOYMENT_ID") or None

    return {
        "alembic_head": alembic_head,
        "app_version": app_version,
        "railway_deployment_id": railway_deployment,
        "app_start_time": start_time,
        "python_version": sys.version,
    }


# ── Promo code batch generation (29.4) ──────────────────────────────────────

@router.post("/promo/batch")
async def generate_promo_batch(
    request: Request,
    code_type: str = Query(pattern="^(onboarding|campaign|reactivation|referral_bonus|instructor)$"),
    credits: int = Query(ge=1, le=10_000),
    count: int = Query(ge=1, le=1000),
    max_uses: int | None = Query(default=1, ge=1),
    language: str | None = Query(default=None, pattern="^(es|en)$"),
    campaign_id: str | None = Query(default=None),
    expires_days: int | None = Query(default=None, ge=1, le=365),
    reason: str | None = _OptionalReason,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_owner_2fa),
) -> dict[str, Any]:
    from app.services.economy import PromoCodeService

    payload = {
        "code_type": code_type,
        "credits": credits,
        "count": count,
        "max_uses": max_uses,
        "language": language,
        "campaign_id": campaign_id,
        "expires_days": expires_days,
        "reason": reason,
    }
    claim = await reserve_admin_action(
        db,
        request,
        actor_id=user.id,
        target_user_id=user.id,
        target_ref=user.id,
        action="promo_batch",
        idempotency_key=idempotency_key,
        payload=payload,
        reason=reason,
    )

    if claim.replayed:
        ids = (claim.replay_data or {}).get("promo_code_ids", [])
        if not ids:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="action_result_unavailable",
            )
        rows = (
            await db.execute(select(PromoCode).where(PromoCode.id.in_([uuid.UUID(x) for x in ids])))
        ).scalars().all()
        by_id = {str(row.id): row for row in rows}
        if len(by_id) != len(ids):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="action_result_unavailable",
            )
        codes = [by_id[x] for x in ids]
    else:
        expires_at = (
            datetime.now(UTC) + timedelta(days=expires_days)
            if expires_days
            else None
        )
        codes = await PromoCodeService.generate_batch(
            db,
            code_type=code_type,
            credits=credits,
            count=count,
            max_uses=max_uses,
            expires_at=expires_at,
            language=language,
            campaign_id=campaign_id,
            created_by=user.email,
        )
        complete_admin_action(
            claim,
            {
                # Store only row identifiers, never redeemable code strings.
                "promo_code_ids": [str(promo.id) for promo in codes],
                "count": len(codes),
            },
        )
        await db.commit()

    csv_lines = ["code,type,credits,max_uses,language,expires_at"]
    for promo in codes:
        csv_lines.append(
            f"{promo.code},{promo.code_type},{promo.credits},{promo.max_uses or ''},"
            f"{promo.language or ''},{promo.expires_at.isoformat() if promo.expires_at else ''}"
        )
    return {
        "count": len(codes),
        "csv": "\n".join(csv_lines),
        "codes": [promo.code for promo in codes],
    }




@router.patch("/instructor/courses/{course_id}/status")
async def admin_update_course_status(
    course_id: uuid.UUID,
    request: Request,
    new_status: str = Query(pattern="^(draft|published|archived|rejected)$"),
    reason: str | None = _OptionalReason,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Update an instructor course status with a row lock and replay protection."""
    from app.models.instructor import InstructorCourse

    claim = await reserve_admin_action(
        db,
        request,
        actor_id=owner.id,
        target_user_id=None,
        target_ref=course_id,
        action="course_status",
        idempotency_key=idempotency_key,
        payload={"new_status": new_status, "reason": reason},
        reason=reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    course = await db.scalar(
        select(InstructorCourse)
        .where(InstructorCourse.id == course_id)
        .with_for_update()
    )
    if course is None:
        await fail_admin_action(db, claim, status_code=404, reason="course_not_found")
        raise HTTPException(status_code=404, detail="Course not found")

    old_status = course.status
    if old_status == new_status:
        await fail_admin_action(db, claim, status_code=409, reason="course_status_unchanged")
        raise HTTPException(status_code=409, detail="course_status_unchanged")

    course.status = new_status
    response = {
        "id": str(course.id),
        "title": course.title,
        "old_status": old_status,
        "new_status": new_status,
    }
    complete_admin_action(claim, response)
    await db.commit()
    return response

@router.get("/instructor/payouts", dependencies=[Depends(require_admin)])
async def admin_list_payouts(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """List all instructor payouts for management."""
    from app.models.instructor import Instructor, InstructorPayout

    q = (
        select(InstructorPayout)
        .join(Instructor)
        .order_by(desc(InstructorPayout.created_at))
    )
    if status_filter:
        q = q.where(InstructorPayout.status == status_filter)

    count_q = select(func.count()).select_from(q.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    rows = (
        await db.execute(q.offset((page - 1) * per_page).limit(per_page))
    ).scalars().all()

    payouts = []
    for p in rows:
        instructor = await db.get(Instructor, p.instructor_id)
        payouts.append({
            "id": str(p.id),
            "instructor_name": instructor.display_name if instructor else None,
            "instructor_id": str(p.instructor_id),
            "period_start": p.period_start.isoformat(),
            "period_end": p.period_end.isoformat(),
            "earnings_cents": p.earnings_cents,
            "status": p.status,
            "payout_date": p.payout_date.isoformat() if p.payout_date else None,
            "created_at": p.created_at.isoformat() if p.created_at else None,
        })

    return {"total": total, "page": page, "per_page": per_page, "payouts": payouts}


@router.patch("/instructor/payouts/{payout_id}/status")
async def admin_update_payout_status(
    payout_id: uuid.UUID,
    request: Request,
    new_status: str = Query(pattern="^(pending|processing|completed|failed)$"),
    reason: str | None = _OptionalReason,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Update payout metadata once; the handler does not transfer money."""
    from app.models.instructor import InstructorPayout

    claim = await reserve_admin_action(
        db,
        request,
        actor_id=owner.id,
        target_user_id=None,
        target_ref=payout_id,
        action="payout_status",
        idempotency_key=idempotency_key,
        payload={"new_status": new_status, "reason": reason},
        reason=reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    payout = await db.scalar(
        select(InstructorPayout)
        .where(InstructorPayout.id == payout_id)
        .with_for_update()
    )
    if payout is None:
        await fail_admin_action(db, claim, status_code=404, reason="payout_not_found")
        raise HTTPException(status_code=404, detail="Payout not found")

    old_status = payout.status
    if old_status == new_status:
        await fail_admin_action(db, claim, status_code=409, reason="payout_status_unchanged")
        raise HTTPException(status_code=409, detail="payout_status_unchanged")

    payout.status = new_status
    if new_status == "completed":
        payout.payout_date = datetime.now(UTC)
    response = {
        "id": str(payout.id),
        "old_status": old_status,
        "new_status": new_status,
        "payout_date": payout.payout_date.isoformat() if payout.payout_date else None,
    }
    complete_admin_action(claim, response)
    await db.commit()
    return response

@router.get("/actions/{action}/status")
async def admin_action_status(
    action: str,
    request: Request,
    idempotency_key: uuid.UUID = Query(...),
    owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Read the recorded state of an Owner mutation; never retries its effect."""
    row = await db.scalar(
        select(AdminActionLog).where(
            AdminActionLog.idempotency_key == idempotency_key,
            AdminActionLog.actor_id == owner.id,
            AdminActionLog.action == action,
        )
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="action_not_found")

    current_session = getattr(request.state, "auth_session_id", None)
    same_session = (
        current_session is not None
        and row.actor_session_id is not None
        and str(row.actor_session_id) == str(current_session)
    )
    data = row.data or {}
    # Never expose the identifiers used internally to reconstruct a promo batch.
    if action == "promo_batch":
        data = {"count": data.get("count", 0)}
    return {
        "status": row.result,
        "data": data,
        "reason": row.reason,
        "same_session": same_session,
    }


@router.get("/action-failures", dependencies=[Depends(require_owner)])
async def list_admin_action_failures(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Owner + 2FA view of independent admin 5xx evidence; never returns request payloads."""
    total = await db.scalar(
        select(func.count()).select_from(AdminActionFailure)
    ) or 0
    rows = (
        await db.execute(
            select(AdminActionFailure)
            .order_by(
                desc(AdminActionFailure.created_at),
                desc(AdminActionFailure.id),
            )
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(row.id),
                "request_id": row.request_id,
                "method": row.method,
                "route": row.route,
                "status_code": row.status_code,
                "error_type": row.error_type,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ],
        "total": int(total),
        "limit": limit,
        "offset": offset,
    }
