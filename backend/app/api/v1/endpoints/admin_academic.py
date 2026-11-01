"""Academic Intelligence, lado lectura (Slice 5, `docs/COMMAND_CENTER.md`).

Dos `GET` agregados, solo dueño con 2FA (`require_owner`). No devuelven ni un id de persona
y no escriben nada.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.admin import require_owner
from app.core.db import get_db
from app.services import academic

router = APIRouter(dependencies=[Depends(require_owner)])


@router.get("/calibration")
async def calibration(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """BKT y Elo frente a las respuestas reales: Brier, ECE, AUC, tabla por tramos y si hay
    muestra suficiente (`enough`). Todo el histórico: no hay ventana."""
    return await academic.calibration(db)


@router.get("/questions")
async def question_stats(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Las 50 preguntas (≥ 30 respuestas) cuyo acierto más se aparta de lo esperado, con el
    acierto por versión de la pregunta."""
    return await academic.question_stats(db)
