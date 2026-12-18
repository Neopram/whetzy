"""Bandeja de reportes del dueño (App Store 1.2: «timely responses to concerns»).

Un alumno reporta a otro (`POST /moderation/report`, 19.11); el dueño recibe un
correo y ve el reporte en `GET /admin/moderation/reports`. Resolverlo exige un
motivo y deja fila en `admin_action_log`, como las demás acciones del
back-office. Solo el dueño y solo con la verificación en dos pasos (B7).
"""

from __future__ import annotations

import itertools
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models.admin import AdminActionLog
from app.models.auth import User2FA, UserSession
from app.models.moderation import UserReport
from app.models.user import User

REPORTS = "/api/v1/admin/moderation/reports"
REPORT = "/api/v1/moderation/report"
_ip = itertools.count(10)


def _h(u: User) -> dict[str, str]:
    token = getattr(u, "token", None) or create_access_token(u.id)
    return {"Authorization": f"Bearer {token}", "X-Forwarded-For": f"198.51.100.{next(_ip) % 250 + 1}"}


async def _with_2fa(db_session, u: User) -> User:
    db_session.add(User2FA(user_id=u.id, secret_key="JBSWY3DPEHPK3PXP", backup_codes=[], enabled=True))
    session = UserSession(
        user_id=u.id,
        fingerprint="b" * 64,
        ip="127.0.0.1",
        user_agent="qa23-moderation-owner-session",
        device_name="QA moderation session",
    )
    db_session.add(session)
    await db_session.commit()
    await db_session.refresh(session)
    u.token = create_access_token(u.id, jwt_version=u.jwt_version, sid=session.id)
    return u


async def _alumno(db_session, username: str) -> User:
    u = User(
        id=uuid.uuid4(), email=f"{username}@example.com", username=username,
        hashed_password=get_password_hash("Passw0rd!"), display_name=username.capitalize(), language="es",
    )
    db_session.add(u)
    await db_session.commit()
    return u


async def _reporta(client, quien: User, a: User, reason: str = "harassment", context: str = "league") -> str:
    r = await client.post(REPORT, json={"reported_user_id": str(a.id), "reason": reason, "context": context}, headers=_h(quien))
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ── Quién entra ────────────────────────────────────────────────────────────────


async def test_un_alumno_no_ve_la_bandeja(client, user):
    assert (await client.get(REPORTS, headers=_h(user))).status_code == 403


async def test_el_dueno_sin_2fa_no_entra(client, owner):
    r = await client.get(REPORTS, headers=_h(owner))
    assert r.status_code == 403
    assert r.json()["detail"] == "2fa_required"


# ── La bandeja ─────────────────────────────────────────────────────────────────


async def test_lista_los_abiertos_del_mas_nuevo_al_mas_viejo_con_nombres(client, db_session, owner):
    await _with_2fa(db_session, owner)
    ana, beto, caro = [await _alumno(db_session, n) for n in ("ana_mod", "beto_mod", "caro_mod")]
    primero = await _reporta(client, ana, beto, "inappropriate_name", "duel")
    segundo = await _reporta(client, caro, beto, "harassment", "league")
    # En SQLite `now()` va por segundos: los dos caerían en el mismo y el orden
    # lo decidiría el UUID, al azar. Fechas explícitas, un minuto de distancia.
    await db_session.execute(
        update(UserReport).where(UserReport.id == uuid.UUID(primero))
        .values(created_at=datetime.now(UTC) - timedelta(minutes=1))
    )
    await db_session.commit()

    r = await client.get(REPORTS, headers=_h(owner))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["open_count"] == 2 and body["total"] == 2
    assert [i["id"] for i in body["items"]] == [segundo, primero]
    item = body["items"][0]
    assert item["reason"] == "harassment" and item["context"] == "league"
    assert item["reporter"] == {"id": str(caro.id), "username": "caro_mod"}
    assert item["reported"]["id"] == str(beto.id)
    assert item["reported"]["username"] == "beto_mod"
    assert item["reported"]["display_name"] == "Beto_mod"
    assert item["reported"]["status"] == "active"
    # Cuántos reportes abiertos tiene el reportado: dos personas distintas.
    assert item["reported"]["open_reports"] == 2
    assert item["resolved_at"] is None


async def test_resolver_exige_motivo_y_queda_en_el_registro(client, db_session, owner):
    await _with_2fa(db_session, owner)
    ana, beto = await _alumno(db_session, "ana_res"), await _alumno(db_session, "beto_res")
    rid = await _reporta(client, ana, beto)

    await _with_2fa(db_session, owner)
    sin_motivo = await client.post(
        f"{REPORTS}/{rid}/resolve",
        json={"reason": "  "},
        headers={**_h(owner), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert sin_motivo.status_code == 422

    key = str(uuid.uuid4())
    headers = {**_h(owner), "Idempotency-Key": key}
    r = await client.post(
        f"{REPORTS}/{rid}/resolve",
        json={"reason": "Nombre cambiado tras aviso"},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["resolved_at"] is not None

    # Same key and fingerprint recovers the first result and does not add a row.
    replay = await client.post(
        f"{REPORTS}/{rid}/resolve",
        json={"reason": "Nombre cambiado tras aviso"},
        headers=headers,
    )
    assert replay.status_code == 200
    assert replay.json() == r.json()

    report = await db_session.get(UserReport, uuid.UUID(rid))
    await db_session.refresh(report)
    assert report.resolved_by_id == owner.id

    log = (await db_session.execute(
        select(AdminActionLog).where(
            AdminActionLog.action == "resolve_report",
            AdminActionLog.result == "success",
        )
    )).scalars().all()
    assert len(log) == 1
    assert log[0].actor_id == owner.id
    assert log[0].target_user_id == beto.id
    assert log[0].reason == "Nombre cambiado tras aviso"
    assert log[0].data == r.json()

    # A different key after the terminal transition is a one-way conflict.
    otra_vez = await client.post(
        f"{REPORTS}/{rid}/resolve",
        json={"reason": "otra"},
        headers={**_h(owner), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert otra_vez.status_code == 409
    resueltos = (await client.get(REPORTS, params={"state": "resolved"}, headers=_h(owner))).json()
    assert [i["id"] for i in resueltos["items"]] == [rid]
    assert resueltos["total"] == 1 and resueltos["open_count"] == 0


async def test_resolver_un_reporte_que_no_existe_es_404(client, db_session, owner):
    await _with_2fa(db_session, owner)
    r = await client.post(
        f"{REPORTS}/{uuid.uuid4()}/resolve",
        json={"reason": "x"},
        headers={**_h(owner), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 404


async def test_un_alumno_no_resuelve(client, db_session, user):
    ana, beto = await _alumno(db_session, "ana_nores"), await _alumno(db_session, "beto_nores")
    rid = await _reporta(client, ana, beto)
    r = await client.post(
        f"{REPORTS}/{rid}/resolve",
        json={"reason": "x"},
        headers={**_h(user), "Idempotency-Key": str(uuid.uuid4())},
    )
    assert r.status_code == 403


# ── Correo al dueño ────────────────────────────────────────────────────────────


async def test_cada_reporte_avisa_al_dueno_por_correo(client, db_session, monkeypatch):
    enviados: list[dict] = []
    monkeypatch.setattr(settings, "OWNER_EMAIL", "dueno@whetzy.test")
    monkeypatch.setattr("app.services.email.send_report_alert", lambda to, **kw: enviados.append({"to": to, **kw}))
    ana, beto = await _alumno(db_session, "ana_mail"), await _alumno(db_session, "beto_mail")

    await _reporta(client, ana, beto, "spam", "duel")

    assert len(enviados) == 1
    assert enviados[0]["to"] == "dueno@whetzy.test"
    assert enviados[0]["reporter"] == "ana_mail"
    assert enviados[0]["reported"] == "beto_mail"
    assert enviados[0]["reason"] == "spam"
    assert enviados[0]["context"] == "duel"


async def test_sin_owner_email_no_se_envia_nada_y_el_reporte_se_guarda(client, db_session, monkeypatch):
    enviados: list[str] = []
    monkeypatch.setattr(settings, "OWNER_EMAIL", "")
    monkeypatch.setattr("app.services.email.send_report_alert", lambda to, **kw: enviados.append(to))
    ana, beto = await _alumno(db_session, "ana_nomail"), await _alumno(db_session, "beto_nomail")

    rid = await _reporta(client, ana, beto)

    assert enviados == []
    assert await db_session.get(UserReport, uuid.UUID(rid)) is not None


def test_la_plantilla_del_aviso_escapa_los_nombres():
    from app.services.email import _render

    subject, html = _render(
        "user_report_alert", "es", reporter="<b>ana</b>", reported="beto", reason="spam", context="duel",
        reports_url="https://whetzy.com/admin",
    )
    assert "beto" in subject
    assert "<b>ana</b>" not in html and "&lt;b&gt;ana&lt;/b&gt;" in html
