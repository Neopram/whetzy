"""El examen certificador se desbloquea también con créditos (dueño, 2026-10-28).

La certificación se cobra (39,99 $ por Paddle, `CERTIFICATION_PAYWALL=true`) y,
además, se puede desbloquear con `CERTIFICATION_PRICE_CREDITS` créditos: ~2
meses de estudio constante o referidos, sin canibalizar el pago (ECONOMIA §2.3).
Aclara ADR-58 (ADR-83): los créditos no compran simulacros ni cursos, pero sí el
examen certificador de Whetzy.

Ruta: POST /api/v1/exams/certification/{track_id}/unlock-with-credits
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.economy import CreditLedger, CreditReasonEnum
from app.models.exam import CertificationPurchase
from app.services import certification
from app.services.economy import CreditsService
from tests.integration import test_mock_exam
from tests.integration.test_certification_exam import BASE, _h, _start, _user

cert_seed = test_mock_exam.cert_seed
PRICE = settings.CERTIFICATION_PRICE_CREDITS


@pytest.fixture(autouse=True)
def _banco_reservado_listo(monkeypatch):
    monkeypatch.setattr(certification, "_certification_available", lambda: True)


@pytest.fixture
def paywall(monkeypatch):
    monkeypatch.setattr(settings, "CERTIFICATION_PAYWALL", True)


async def _with_credits(db: AsyncSession, credits: int):
    u = await _user(db)
    if credits:
        await CreditsService.grant_credits(db, u.id, credits, "promo_code", ref_id="seed")
        await db.commit()
    return u


def _unlock(client, user, track_id: str, request_id: uuid.UUID | None = None):
    return client.post(
        f"{BASE}/certification/{track_id}/unlock-with-credits",
        json={"request_id": str(request_id or uuid.uuid4())},
        headers=_h(user),
    )


async def _purchases(db: AsyncSession, user_id: uuid.UUID) -> list[CertificationPurchase]:
    return list((await db.scalars(
        select(CertificationPurchase).where(CertificationPurchase.user_id == user_id)
    )).all())


async def _spends(db: AsyncSession, user_id: uuid.UUID) -> int:
    return (await db.scalar(
        select(func.count()).select_from(CreditLedger).where(
            CreditLedger.user_id == user_id,
            CreditLedger.reason == CreditReasonEnum.SPEND_CERTIFICATION.value,
        )
    )) or 0


def test_el_precio_es_una_constante_de_3000() -> None:
    # Recomendación sin datos de usuarios (dueño, 2026-10-28): fácil de cambiar.
    assert PRICE == 3000


async def test_el_acceso_dice_el_precio_en_creditos_y_el_saldo(client, db_session, cert_seed, paywall) -> None:
    u = await _with_credits(db_session, 1200)
    access = (await client.get(f"{BASE}/certification/{cert_seed['track_id']}/access", headers=_h(u))).json()
    assert (access["price_credits"], access["credits_balance"], access["can_start"]) == (PRICE, 1200, False)


async def test_con_creditos_suficientes_se_desbloquea_y_se_presenta(client, db_session, cert_seed, paywall) -> None:
    u = await _with_credits(db_session, PRICE + 50)
    res = await _unlock(client, u, cert_seed["track_id"])
    assert res.status_code == 200, res.text
    body = res.json()
    assert (body["purchased"], body["can_start"], body["credits_balance"]) == (True, True, 50)
    assert await CreditsService.get_balance(db_session, u.id) == 50
    [purchase] = await _purchases(db_session, u.id)
    assert purchase.source == "credits" and purchase.price_usd == 0
    assert purchase.external_ref and purchase.external_ref.startswith("credits:")
    assert (await _start(client, _h(u), cert_seed["track_id"])).status_code == 201


async def test_sin_creditos_suficientes_409_y_no_cobra(client, db_session, cert_seed, paywall) -> None:
    u = await _with_credits(db_session, PRICE - 1)
    # El 409 hace rollback y caduca `u` en la sesión compartida: id y cabeceras, antes.
    uid, headers = u.id, _h(u)
    res = await _unlock(client, u, cert_seed["track_id"])
    assert (res.status_code, res.json()["detail"]) == (409, "insufficient_credits")
    assert await CreditsService.get_balance(db_session, uid) == PRICE - 1
    assert await _purchases(db_session, uid) == []
    assert (await _start(client, headers, cert_seed["track_id"])).status_code == 402


async def test_la_misma_peticion_dos_veces_cobra_una(client, db_session, cert_seed, paywall) -> None:
    u = await _with_credits(db_session, 2 * PRICE)
    rid = uuid.uuid4()
    assert (await _unlock(client, u, cert_seed["track_id"], rid)).status_code == 200
    assert (await _unlock(client, u, cert_seed["track_id"], rid)).status_code == 200
    assert await CreditsService.get_balance(db_session, u.id) == PRICE
    assert await _spends(db_session, u.id) == 1
    assert len(await _purchases(db_session, u.id)) == 1


async def test_ya_comprado_no_vuelve_a_cobrar(client, db_session, cert_seed, paywall) -> None:
    """Pagado con Paddle (u otra petición distinta): desbloquear no cobra créditos."""
    u = await _with_credits(db_session, PRICE)
    await certification.grant(db_session, u.id, cert_seed["track_id"], source="paddle", external_ref="txn_1")
    await db_session.commit()
    res = await _unlock(client, u, cert_seed["track_id"])
    assert res.status_code == 200 and res.json()["purchased"] is True
    assert await CreditsService.get_balance(db_session, u.id) == PRICE
    assert await _spends(db_session, u.id) == 0


async def test_una_compra_de_paddle_en_medio_no_cobra_creditos(
    client, db_session, cert_seed, paywall, monkeypatch
) -> None:
    """§7 de 50.7 (REFUTADA, 2026-10-28): el webhook de Paddle no toma el
    bloqueo del usuario, así que su compra puede confirmarse entre el chequeo y
    `grant()`. Entonces `grant()` devuelve la de Paddle y los 3.000 créditos ya
    gastados se perdían. Aquí la compra de Paddle ya está confirmada (en otra
    transacción) y el primer chequeo no la ve, que es lo que deja la carrera."""
    u = await _with_credits(db_session, PRICE)
    uid, track_id = u.id, cert_seed["track_id"]
    await certification.grant(db_session, uid, track_id, source="paddle", external_ref="txn_en_medio")
    await db_session.commit()
    real = certification.purchase_for
    llamadas = {"n": 0}

    async def chequeo_que_llega_tarde(db, user_id, tid):
        llamadas["n"] += 1
        return None if llamadas["n"] == 1 else await real(db, user_id, tid)

    monkeypatch.setattr(certification, "purchase_for", chequeo_que_llega_tarde)
    res = await _unlock(client, u, track_id)
    assert res.status_code == 200, res.text
    assert res.json()["purchased"] is True
    assert await CreditsService.get_balance(db_session, uid) == PRICE
    assert await _spends(db_session, uid) == 0
    assert [p.source for p in await _purchases(db_session, uid)] == ["paddle"]


async def test_con_el_cobro_apagado_no_hay_nada_que_desbloquear(client, db_session, cert_seed) -> None:
    """Con `CERTIFICATION_PAYWALL=false` el examen ya es gratis: cobrar créditos
    sería cobrar por nada."""
    u = await _with_credits(db_session, PRICE)
    res = await _unlock(client, u, cert_seed["track_id"])
    assert (res.status_code, res.json()["detail"]) == (409, certification.UNLOCK_NOT_REQUIRED)
    assert await CreditsService.get_balance(db_session, u.id) == PRICE


async def test_sin_banco_reservado_no_se_cobra(client, db_session, cert_seed, paywall, monkeypatch) -> None:
    monkeypatch.setattr(certification, "_certification_available", lambda: False)
    u = await _with_credits(db_session, PRICE)
    res = await _unlock(client, u, cert_seed["track_id"])
    assert (res.status_code, res.json()["detail"]) == (409, certification.NOT_AVAILABLE)
    assert await CreditsService.get_balance(db_session, u.id) == PRICE


async def test_un_reembolso_de_paddle_no_toca_lo_pagado_con_creditos(client, db_session, cert_seed, paywall) -> None:
    u = await _with_credits(db_session, PRICE)
    assert (await _unlock(client, u, cert_seed["track_id"])).status_code == 200
    assert await certification.revoke_purchase_by_external_ref(db_session, "txn_cualquiera") is False
    assert len(await _purchases(db_session, u.id)) == 1


async def test_un_track_que_no_es_de_certificacion_404(client, db_session, paywall) -> None:
    u = await _with_credits(db_session, PRICE)
    res = await _unlock(client, u, "track_que_no_existe")
    assert res.status_code == 404
    assert await CreditsService.get_balance(db_session, u.id) == PRICE


async def test_requiere_sesion(client, cert_seed) -> None:
    res = await client.post(
        f"{BASE}/certification/{cert_seed['track_id']}/unlock-with-credits",
        json={"request_id": str(uuid.uuid4())},
    )
    assert res.status_code == 401
