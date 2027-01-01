"""`payout.completed` cierra el pago que nombra su `payout_id` (54.4).

Antes buscaba «cualquier payout `processing` de ese instructor»: con dos pagos a la vez
cerraba el que saliera primero, no el del evento. Los payouts siguen apagados (H.25);
esto cierra el hueco antes de encenderlos.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.webhooks import handle_payout_completed
from app.core.security import get_password_hash
from app.models.instructor import Instructor, InstructorPayout
from app.models.user import User


async def _instructor(db: AsyncSession) -> Instructor:
    u = User(
        id=uuid.uuid4(),
        email=f"i-{uuid.uuid4().hex[:8]}@whetzy.test",
        username=f"i{uuid.uuid4().hex[:8]}",
        hashed_password=get_password_hash("Passw0rd!"),
        display_name="I",
    )
    db.add(u)
    await db.flush()
    ins = Instructor(id=uuid.uuid4(), user_id=u.id, display_name="I")
    db.add(ins)
    await db.flush()
    return ins


async def _payout(db: AsyncSession, ins: Instructor, status: str = "processing", days: int = 0) -> InstructorPayout:
    end = datetime.now(UTC) - timedelta(days=days)
    p = InstructorPayout(
        id=uuid.uuid4(), instructor_id=ins.id, period_start=end - timedelta(days=30),
        period_end=end, earnings_cents=1000, status=status,
    )
    db.add(p)
    await db.flush()
    return p


def _evt(p: InstructorPayout | None, ins: Instructor, *, payout_id: str | None = None) -> dict:
    return {
        "payout_id": payout_id if payout_id is not None else str(p.id if p else uuid.uuid4()),
        "instructor_id": str(ins.id),
        "amount_cents": 1000,
        "payout_date": "2026-11-01T10:00:00+00:00",
    }


@pytest.mark.asyncio
async def test_dos_payouts_a_la_vez_cierra_el_del_evento(db_session: AsyncSession) -> None:
    ins = await _instructor(db_session)
    a = await _payout(db_session, ins, days=60)
    b = await _payout(db_session, ins, days=30)
    c = await _payout(db_session, ins, days=0)
    await handle_payout_completed(_evt(c, ins), db_session)
    for p in (a, b, c):
        await db_session.refresh(p)
    assert (a.status, b.status, c.status) == ("processing", "processing", "completed")
    assert c.payout_date is not None


@pytest.mark.asyncio
async def test_un_payout_de_otro_instructor_no_se_cierra(db_session: AsyncSession) -> None:
    ins, otro = await _instructor(db_session), await _instructor(db_session)
    p = await _payout(db_session, ins)
    await handle_payout_completed(_evt(p, otro), db_session)  # id de p, instructor ajeno
    await db_session.refresh(p)
    assert p.status == "processing"


@pytest.mark.asyncio
async def test_id_desconocido_o_mal_formado_no_cierra_nada(db_session: AsyncSession) -> None:
    ins = await _instructor(db_session)
    p = await _payout(db_session, ins)
    await handle_payout_completed(_evt(None, ins), db_session)  # uuid que no existe
    await handle_payout_completed(_evt(None, ins, payout_id="no-es-un-uuid"), db_session)
    await db_session.refresh(p)
    assert p.status == "processing"


@pytest.mark.asyncio
async def test_un_payout_ya_cerrado_no_se_reabre_ni_se_repite(db_session: AsyncSession) -> None:
    ins = await _instructor(db_session)
    p = await _payout(db_session, ins, status="completed")
    fecha = datetime(2026, 1, 1, tzinfo=UTC)
    p.payout_date = fecha
    await db_session.flush()
    await handle_payout_completed(_evt(p, ins), db_session)
    await db_session.refresh(p)
    assert p.status == "completed" and p.payout_date.replace(tzinfo=None) == fecha.replace(tzinfo=None)


@pytest.mark.asyncio
async def test_una_fecha_ilegible_cierra_el_pago_con_la_hora_actual(db_session: AsyncSession) -> None:
    ins = await _instructor(db_session)
    p = await _payout(db_session, ins)
    evt = _evt(p, ins)
    evt["payout_date"] = "ayer"
    await handle_payout_completed(evt, db_session)  # antes: ValueError -> 500 -> Paddle reintenta
    await db_session.refresh(p)
    assert p.status == "completed" and p.payout_date is not None


@pytest.mark.asyncio
async def test_un_importe_distinto_avisa_pero_no_frena_el_cierre(
    db_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    ins = await _instructor(db_session)
    p = await _payout(db_session, ins)
    evt = _evt(p, ins)
    evt["amount_cents"] = 999
    with caplog.at_level("WARNING"):
        await handle_payout_completed(evt, db_session)
    await db_session.refresh(p)
    assert p.status == "completed"
    # Amounts are intentionally excluded from logs; only the discrepancy signal
    # is retained so provider/customer financial details do not leak to log sinks.
    assert "payout.completed amount differs from the stored payout amount" in caplog.text
    assert "999" not in caplog.text and "1000" not in caplog.text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fecha", ["0001-01-01T00:00:00+05:00", "9999-12-31T23:59:59-05:00", "9999-12-31", "1999-12-31T00:00:00+00:00"]
)
async def test_una_fecha_extrema_o_fuera_de_rango_no_rompe_ni_se_guarda(db_session: AsyncSession, fecha: str) -> None:
    ins = await _instructor(db_session)
    p = await _payout(db_session, ins)
    evt = _evt(p, ins)
    evt["payout_date"] = fecha
    await handle_payout_completed(evt, db_session)
    await db_session.refresh(p)
    assert p.status == "completed"
    assert p.payout_date is not None and p.payout_date.year == datetime.now(UTC).year  # cayó a «ahora»
