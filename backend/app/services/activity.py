"""Actividad propia del usuario (GET /progress/activity), agregada desde `responses`.

Es TIEMPO RESPONDIENDO, no tiempo de estudio total: se suma `response_time_ms` de cada respuesta,
con tope de `MAX_RESPONSE_MS` (300 000 ms) por respuesta para que una pregunta dejada abierta no
infle el tiempo. La lectura de lecciones no se mide en ningún sitio, así que no entra.

Decisiones:
- Una respuesta con `declared_unknown` (el alumno pulsó «no lo sé») CUENTA como respuesta y, al ser
  `correct=False`, resta precisión; es lo que ya hace `overall_accuracy` del dashboard.
- «Día» = día natural del usuario: `created_at` (UTC) + `tz_offset_min` minutos.
- Solo se agregan respuestas de sesiones del propio usuario (`study_sessions.user_id`); no se
  lee IP ni texto alguno.
- Una sola consulta con GROUP BY de fecha; filtro `created_at >= ahora - 31 días` (30 días
  naturales más el margen del desfase horario). Índices usables: `study_sessions.user_id`
  (ix) para acotar las sesiones del usuario y `responses.session_id` (ix) para sus respuestas;
  no hay índice compuesto por `created_at`, así que el coste es proporcional a las respuestas
  históricas del usuario (aceptable; sin migración).
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Date, case, cast, func, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.session import Response, StudySession
from app.schemas.progress import ActivityDay, ActivityPeriod, ActivityResponse

MAX_RESPONSE_MS = 300_000
DAYS = 30
WEEK_DAYS = 7
TZ_MIN = -720
TZ_MAX = 840


def _local_date_expr(db: AsyncSession, tz_offset_min: int):  # type: ignore[no-untyped-def]
    col = Response.created_at
    if db.get_bind().dialect.name == "postgresql":
        shifted = func.timezone("UTC", col) + func.make_interval(
            0, 0, 0, 0, 0, tz_offset_min
        )
        return cast(shifted, Date)
    return func.date(col, f"{tz_offset_min:+d} minutes")


def _period(days: list[tuple[int, int, int]]) -> ActivityPeriod:
    answers = sum(d[0] for d in days)
    correct = sum(d[1] for d in days)
    ms = sum(d[2] for d in days)
    return ActivityPeriod(
        answers=answers,
        correct=correct,
        accuracy=(correct / answers) if answers else None,
        answering_seconds=round(ms / 1000),
        active_days=sum(1 for d in days if d[0] > 0),
    )


async def get_activity(
    db: AsyncSession,
    user_id: uuid.UUID,
    tz_offset_min: int = 0,
    now: datetime | None = None,
) -> ActivityResponse:
    now = now or datetime.now(UTC)
    local_today = (now + timedelta(minutes=tz_offset_min)).date()
    first_day = local_today - timedelta(days=DAYS - 1)

    capped_ms = case(
        (Response.response_time_ms < 0, 0),
        (Response.response_time_ms > MAX_RESPONSE_MS, MAX_RESPONSE_MS),
        else_=Response.response_time_ms,
    )
    day = _local_date_expr(db, tz_offset_min).label("day")
    stmt = (
        select(
            day,
            func.count(Response.id),
            func.coalesce(func.sum(case((Response.correct.is_(True), 1), else_=0)), 0),
            func.coalesce(func.sum(capped_ms), 0),
        )
        .join(StudySession, StudySession.id == Response.session_id)
        .where(
            StudySession.user_id == user_id,
            Response.created_at >= now - timedelta(days=DAYS + 1),
        )
        .group_by(literal_column("day"))
    )
    by_day: dict[date, tuple[int, int, int]] = defaultdict(lambda: (0, 0, 0))
    for d, n, ok, ms in (await db.execute(stmt)).all():
        key = d if isinstance(d, date) else date.fromisoformat(str(d))
        by_day[key] = (int(n), int(ok), int(ms))

    series: list[tuple[date, tuple[int, int, int]]] = []
    for i in range(DAYS):
        d = first_day + timedelta(days=i)
        series.append((d, by_day.get(d, (0, 0, 0))))

    daily = [
        ActivityDay(
            date=d.isoformat(),
            answers=v[0],
            correct=v[1],
            answering_seconds=round(v[2] / 1000),
        )
        for d, v in series
    ]
    values = [v for _, v in series]
    return ActivityResponse(
        generated_at=now,
        tz_offset_min=tz_offset_min,
        today=_period(values[-1:]),
        week=_period(values[-WEEK_DAYS:]),
        month=_period(values),
        daily=daily,
    )
