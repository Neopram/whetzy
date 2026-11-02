"""H6 (auditoría 2026-11): un reembolso revoca la compra de certificación, no la borra.

Conserva la fila (trazabilidad financiera), retira el acceso, es idempotente y permite una compra nueva.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.content import Track
from app.models.exam import CertificationPurchase
from app.services import certification

pytestmark = pytest.mark.asyncio


@pytest.fixture()
async def cert_seed(db_session):
    db_session.add(Track(id="trkREV", name_es="C", name_en="C", order=97, is_certification=True))
    await db_session.commit()
    return {"track_id": "trkREV"}


async def _compra(db, user_id, track_id, *, ref):
    return await certification.grant(db, user_id, track_id, source="paddle", price_usd=Decimal("39.99"), external_ref=ref)


async def _filas(db, user_id):
    return (await db.scalars(select(CertificationPurchase).where(CertificationPurchase.user_id == user_id))).all()


async def test_revocar_conserva_la_fila_y_retira_el_acceso(db_session, cert_seed, user) -> None:
    tid = cert_seed["track_id"]
    await _compra(db_session, user.id, tid, ref="txn_a")
    assert await certification.purchase_for(db_session, user.id, tid) is not None

    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_a") is True

    filas = await _filas(db_session, user.id)
    assert len(filas) == 1 and filas[0].revoked_at is not None  # no se borra
    assert filas[0].price_usd == Decimal("39.99") and filas[0].external_ref == "txn_a"  # trazabilidad intacta
    assert await certification.purchase_for(db_session, user.id, tid) is None  # sin acceso


async def test_un_reembolso_repetido_es_idempotente(db_session, cert_seed, user) -> None:
    tid = cert_seed["track_id"]
    await _compra(db_session, user.id, tid, ref="txn_b")
    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_b") is True
    primero = (await _filas(db_session, user.id))[0].revoked_at
    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_b") is False
    assert (await _filas(db_session, user.id))[0].revoked_at == primero  # no se reescribe la fecha


async def test_tras_revocar_se_puede_comprar_de_nuevo(db_session, cert_seed, user) -> None:
    tid = cert_seed["track_id"]
    await _compra(db_session, user.id, tid, ref="txn_c")
    await certification.revoke_purchase_by_external_ref(db_session, "txn_c")

    nueva = await _compra(db_session, user.id, tid, ref="txn_d")

    assert nueva.revoked_at is None
    assert await certification.purchase_for(db_session, user.id, tid) is not None
    assert len(await _filas(db_session, user.id)) == 2  # la revocada y la nueva


async def test_dos_vigentes_del_mismo_track_siguen_prohibidas(db_session, cert_seed, user) -> None:
    """El índice único parcial solo permite las revocadas repetidas, no dos compras vigentes."""
    tid = cert_seed["track_id"]
    a = await _compra(db_session, user.id, tid, ref="txn_e")
    b = await _compra(db_session, user.id, tid, ref="txn_f")  # idempotente: devuelve la misma
    assert a.id == b.id
    assert len([f for f in await _filas(db_session, user.id) if f.revoked_at is None]) == 1


async def test_reembolso_de_otra_transaccion_no_toca_la_compra(db_session, cert_seed, user) -> None:
    tid = cert_seed["track_id"]
    await _compra(db_session, user.id, tid, ref="txn_g")
    assert await certification.revoke_purchase_by_external_ref(db_session, f"txn_{uuid.uuid4().hex}") is False
    assert await certification.purchase_for(db_session, user.id, tid) is not None


async def test_la_reentrega_de_una_compra_reembolsada_no_la_vuelve_a_conceder(db_session, cert_seed, user) -> None:
    """Otro event_id, misma transacción: el derecho sigue revocado y no se crea una compra nueva."""
    tid = cert_seed["track_id"]
    await _compra(db_session, user.id, tid, ref="txn_h")
    await certification.revoke_purchase_by_external_ref(db_session, "txn_h")

    otra = await _compra(db_session, user.id, tid, ref="txn_h")  # reentrega

    assert otra.revoked_at is not None
    assert await certification.purchase_for(db_session, user.id, tid) is None
    assert len(await _filas(db_session, user.id)) == 1
