"""GDPR data-export endpoint — P.7; completa desde P0-C (2026-11-01).

Un solo JSON con todo lo del alumno. Qué sale y qué no lo decide
`services/data_export.py` (toda tabla con clave a `users`, clasificada). Cada
exportación deja una fila `gdpr_requests` de tipo `export`.
"""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.services import data_export

router = APIRouter()


@router.get(
    "/data",
    summary="GDPR data export — download all your data as JSON",
    response_class=Response,
)
async def export_data(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    payload = await data_export.build_export(db, current_user)
    await data_export.record_export(db, current_user)
    body = json.dumps(payload, ensure_ascii=False, indent=2)
    return Response(
        content=body,
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="whetzy-data.json"',
        },
    )
