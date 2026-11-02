"""GET /api/v1/progress/activity y `services.activity` (actividad propia agregada de `responses`)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.models.session import Response, StudySession
from app.services import activity as svc

BASE = "/api/v1/progress/activity"
NOW = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)


async def _answer(
    db, user_id, at, *, correct=True, ms=4000, unknown=False, session=None
):
    if session is None:
        session = StudySession(id=uuid.uuid4(), user_id=user_id)
        db.add(session)
        await db.flush()
    db.add(
        Response(
            session_id=session.id,
            question_id=f"q-{uuid.uuid4().hex[:6]}",
            correct=correct,
            grade=3 if correct else 1,
            response_time_ms=ms,
            created_at=at,
            declared_unknown=unknown,
        )
    )
    await db.commit()
    return session


@pytest.mark.asyncio
async def test_sin_datos_todo_ceros_y_accuracy_null(db_session, user):
    r = await svc.get_activity(db_session, user.id, 0, NOW)
    assert len(r.daily) == 30
    assert r.daily[-1].date == "2026-11-01" and r.daily[0].date == "2026-10-03"
    for p in (r.today, r.week, r.month):
        assert (p.answers, p.correct, p.answering_seconds, p.active_days) == (
            0,
            0,
            0,
            0,
        )
        assert p.accuracy is None
    assert all(d.answers == 0 for d in r.daily)


@pytest.mark.asyncio
async def test_datos_repartidos_en_dias(db_session, user):
    await _answer(db_session, user.id, NOW - timedelta(hours=1), correct=True, ms=3000)
    await _answer(db_session, user.id, NOW - timedelta(hours=2), correct=False, ms=2000)
    await _answer(db_session, user.id, NOW - timedelta(days=3), correct=True, ms=10_000)
    await _answer(db_session, user.id, NOW - timedelta(days=20), correct=False, ms=1000)
    await _answer(
        db_session, user.id, NOW - timedelta(days=40), correct=True, ms=9000
    )  # fuera
    r = await svc.get_activity(db_session, user.id, 0, NOW)
    assert (r.today.answers, r.today.correct, r.today.answering_seconds) == (2, 1, 5)
    assert r.today.accuracy == 0.5 and r.today.active_days == 1
    assert (
        r.week.answers,
        r.week.correct,
        r.week.answering_seconds,
        r.week.active_days,
    ) == (
        3,
        2,
        15,
        2,
    )
    assert (r.month.answers, r.month.correct, r.month.active_days) == (4, 2, 3)
    assert (
        r.daily[-1].answers == 2
        and r.daily[-4].answers == 1
        and r.daily[-21].answers == 1
    )


@pytest.mark.asyncio
async def test_declared_unknown_cuenta_como_respuesta(db_session, user):
    await _answer(db_session, user.id, NOW, correct=False, unknown=True)
    r = await svc.get_activity(db_session, user.id, 0, NOW)
    assert r.today.answers == 1 and r.today.accuracy == 0.0


@pytest.mark.asyncio
async def test_borde_de_medianoche_con_tz_offset(db_session, user):
    # 23:30 UTC del 31-oct: con UTC+2 ya es 1-nov 01:30; con UTC-5 sigue siendo 31-oct 18:30.
    at = datetime(2026, 10, 31, 23, 30, tzinfo=UTC)
    await _answer(db_session, user.id, at)
    utc = await svc.get_activity(db_session, user.id, 0, NOW)
    east = await svc.get_activity(db_session, user.id, 120, NOW)
    west = await svc.get_activity(db_session, user.id, -300, NOW)
    by = lambda r, d: next(x for x in r.daily if x.date == d).answers
    assert by(utc, "2026-10-31") == 1 and by(utc, "2026-11-01") == 0
    assert by(east, "2026-11-01") == 1 and by(east, "2026-10-31") == 0
    assert east.today.answers == 1 and utc.today.answers == 0
    assert by(west, "2026-10-31") == 1 and west.tz_offset_min == -300


@pytest.mark.asyncio
async def test_tope_de_300s_por_respuesta(db_session, user):
    await _answer(db_session, user.id, NOW, ms=3_600_000)
    await _answer(db_session, user.id, NOW, ms=1000)
    r = await svc.get_activity(db_session, user.id, 0, NOW)
    assert r.today.answering_seconds == 301
    assert r.daily[-1].answering_seconds == 301


@pytest.mark.asyncio
async def test_aislamiento_entre_usuarios(db_session, user, plus_user):
    await _answer(db_session, user.id, NOW, ms=2000)
    await _answer(db_session, plus_user.id, NOW, ms=9000, correct=False)
    await _answer(db_session, plus_user.id, NOW, ms=9000, correct=False)
    a = await svc.get_activity(db_session, user.id, 0, NOW)
    b = await svc.get_activity(db_session, plus_user.id, 0, NOW)
    assert (a.month.answers, a.month.answering_seconds, a.month.accuracy) == (1, 2, 1.0)
    assert (b.month.answers, b.month.answering_seconds, b.month.accuracy) == (
        2,
        18,
        0.0,
    )


# ── endpoint ───────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_endpoint_401(client):
    assert (await client.get(BASE)).status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("off", [-721, 841])
async def test_endpoint_tz_fuera_de_rango_422(client, auth_headers, off):
    resp = await client.get(BASE, params={"tz_offset_min": off}, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_endpoint_sin_datos_contrato(client, auth_headers):
    resp = await client.get(BASE, headers=auth_headers)
    assert resp.status_code == 200
    d = resp.json()
    assert set(d) == {
        "generated_at",
        "tz_offset_min",
        "today",
        "week",
        "month",
        "daily",
    }
    assert d["tz_offset_min"] == 0 and len(d["daily"]) == 30
    assert set(d["today"]) == {
        "answers",
        "correct",
        "accuracy",
        "answering_seconds",
        "active_days",
    }
    assert d["today"]["accuracy"] is None
    assert set(d["daily"][0]) == {"date", "answers", "correct", "answering_seconds"}


@pytest.mark.asyncio
async def test_endpoint_solo_ve_lo_propio(
    client, db_session, user, plus_user, auth_headers
):
    now = datetime.now(UTC)
    await _answer(db_session, user.id, now - timedelta(seconds=5), ms=2000)
    await _answer(db_session, plus_user.id, now - timedelta(seconds=5), ms=2000)
    await _answer(db_session, plus_user.id, now - timedelta(seconds=5), ms=2000)
    resp = await client.get(BASE, params={"tz_offset_min": 840}, headers=auth_headers)
    assert resp.status_code == 200
    d = resp.json()
    assert d["month"]["answers"] == 1 and d["month"]["accuracy"] == 1.0
    assert d["tz_offset_min"] == 840
