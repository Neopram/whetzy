"""Bandeja de reportes entre usuarios (App Store 1.2: «timely responses to concerns»).

Un alumno reporta a otro desde un duelo o una liga (`moderation.py`); el dueño
recibe un correo y lo ve aquí. Resolver exige un motivo y deja fila en
`admin_action_log` (`resolve_report`), como las acciones de `admin_users.py`;
suspender al reportado es una de esas acciones, desde su ficha. Solo el dueño y
solo con la verificación en dos pasos (B7): la bandeja muestra a personas.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.api.v1.endpoints.admin import require_owner_2fa
from app.api.v1.endpoints.admin_users import PAGE_SIZE
from app.core.db import get_db
from app.core.security_middleware import client_ip
from app.models.moderation import UserReport
from app.models.user import User
from app.services import account_lifecycle
from app.services.admin_action_idempotency import (
    complete_admin_action,
    fail_admin_action,
    reserve_admin_action,
)

router = APIRouter()


def _item(
    report: UserReport, reporter: User, reported: User, open_reports: int, status_label: str
) -> dict[str, Any]:
    return {
        "id": str(report.id),
        "reason": report.reason,
        "context": report.context,
        "created_at": report.created_at.isoformat(),
        "resolved_at": report.resolved_at.isoformat() if report.resolved_at else None,
        "reporter": {"id": str(reporter.id), "username": reporter.username},
        "reported": {
            "id": str(reported.id),
            "username": reported.username,
            "display_name": reported.display_name,
            "status": status_label,
            "open_reports": open_reports,
        },
    }


@router.get("/reports")
async def list_reports(
    state: Literal["open", "resolved"] = Query(default="open"),
    page: int = Query(default=1, ge=1, le=1000),
    _: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Del más nuevo al más viejo, 20 por página. `total` es el del estado pedido (para
    paginar); `open_count`, el de abiertos (para el contador de la pestaña)."""
    reporter, reported = aliased(User), aliased(User)
    pending = UserReport.resolved_at.is_(None)
    in_state = pending if state == "open" else UserReport.resolved_at.is_not(None)
    rows = (await db.execute(
        select(UserReport, reporter, reported)
        .join(reporter, reporter.id == UserReport.reporter_id)
        .join(reported, reported.id == UserReport.reported_id)
        .where(in_state)
        .order_by(UserReport.created_at.desc(), UserReport.id.desc())
        .limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE)
    )).all()

    # Cuántos reportes abiertos tiene cada reportado de la página: dos personas
    # que reportan al mismo nombre pesan más que una.
    ids = {r.UserReport.reported_id for r in rows}
    counts: dict[uuid.UUID, int] = {}
    if ids:
        counts = dict((await db.execute(
            select(UserReport.reported_id, func.count())
            .where(UserReport.reported_id.in_(ids), pending)
            .group_by(UserReport.reported_id)
        )).tuples().all())
    # P0-A: el estado sale del ciclo de vida, no de `is_active` (un borrado
    # pendiente no es una suspensión).
    states = await account_lifecycle.account_states(db, list({r[2].id: r[2] for r in rows}.values()))
    open_count = (await db.execute(select(func.count()).select_from(UserReport).where(pending))).scalar_one()
    total = (await db.execute(select(func.count()).select_from(UserReport).where(in_state))).scalar_one()

    return {
        "items": [
            _item(r[0], r[1], r[2], counts.get(r[0].reported_id, 0), states[r[2].id].label)
            for r in rows
        ],
        "open_count": open_count,
        "total": total,
        "page": page,
        "page_size": PAGE_SIZE,
    }


class ResolveRequest(BaseModel):
    reason: str = Field(max_length=500)

    @field_validator("reason")
    @classmethod
    def _reason_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("reason is required")
        return v.strip()


@router.post("/reports/{report_id}/resolve")
async def resolve_report(
    report_id: uuid.UUID,
    payload: ResolveRequest,
    request: Request,
    idempotency_key: uuid.UUID = Header(alias="Idempotency-Key"),
    owner: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    claim = await reserve_admin_action(
        db,
        request,
        actor_id=owner.id,
        target_user_id=None,
        target_ref=report_id,
        action="resolve_report",
        idempotency_key=idempotency_key,
        payload={"reason": payload.reason},
        reason=payload.reason,
    )
    if claim.replayed:
        return claim.replay_data or {}

    report = await db.scalar(
        select(UserReport)
        .where(UserReport.id == report_id)
        .with_for_update()
    )
    if report is None:
        await fail_admin_action(db, claim, status_code=404, reason="report_not_found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    if report.resolved_at is not None:
        await fail_admin_action(db, claim, status_code=409, reason="already_resolved")
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="already_resolved")

    report.resolved_at = datetime.now(UTC)
    report.resolved_by_id = owner.id
    response = {
        "ok": True,
        "id": str(report.id),
        "resolved_at": report.resolved_at.isoformat(),
    }
    claim.log.target_user_id = report.reported_id
    complete_admin_action(claim, response)
    await db.commit()
    return response
async def resolve_report(
    report_id: uuid.UUID,
    payload: ResolveRequest,
    request: Request,
    owner: User = Depends(require_owner_2fa),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    report = await db.get(UserReport, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    if report.resolved_at is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="already_resolved")

    report.resolved_at = datetime.now(UTC)
    report.resolved_by_id = owner.id
    db.add(
        AdminActionLog(
            actor_id=owner.id, target_user_id=report.reported_id, action="resolve_report",
            reason=payload.reason, data={"report_id": str(report.id)}, ip=client_ip(request),
        )
    )
    await db.commit()
    return {"ok": True, "id": str(report.id), "resolved_at": report.resolved_at.isoformat()}
