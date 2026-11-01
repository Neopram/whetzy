"""Las rutas de administración que no tenían rastro ahora dejan su fila (54.2).

`ml/rollback` (cambia el modelo que sirve a todos), `PATCH content/questions` (cambia lo que
ve el alumno) y `push/streak-reminder` (envía notificaciones). Cada fila lleva actor (o None si
la ruta va con `X-Admin-Key`), `result` y `request_id`.
"""

from __future__ import annotations

import itertools
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

from app.core.security import create_access_token
from app.models.admin import AdminActionLog

ADMIN_KEY = "test-admin-key-54-2"
_ip = itertools.count(30)


def _h(extra: dict | None = None) -> dict:
    h = {"X-Forwarded-For": f"203.0.116.{next(_ip) % 250 + 1}"}
    if extra:
        h.update(extra)
    return h


async def _rows(db, action: str) -> list[AdminActionLog]:
    return list((await db.scalars(select(AdminActionLog).where(AdminActionLog.action == action))).all())


async def test_rollback_deja_actor_resultado_y_request_id(client, db_session, owner):
    fake = AsyncMock()
    with (
        patch("app.api.v1.endpoints.ml.registry.list_versions", return_value=[3]),
        patch("app.api.v1.endpoints.ml.registry.rollback", fake),
        patch("app.api.v1.endpoints.ml.registry.current_info", return_value={"version": 3}),
    ):
        r = await client.post(
            "/api/v1/ml/rollback", params={"version": 3},
            headers=_h({"Authorization": f"Bearer {create_access_token(owner.id)}", "X-Request-ID": "req-abc-123"}),
        )
    assert r.status_code == 200, r.text
    (row,) = await _rows(db_session, "ml_rollback")
    assert row.actor_id == owner.id and row.result == "ok"
    assert row.request_id == "req-abc-123" and row.data == {"version": 3}


async def test_rollback_a_una_version_inexistente_no_deja_fila(client, db_session, owner):
    with patch("app.api.v1.endpoints.ml.registry.list_versions", return_value=[1]):
        r = await client.post(
            "/api/v1/ml/rollback", params={"version": 9},
            headers=_h({"Authorization": f"Bearer {create_access_token(owner.id)}"}),
        )
    assert r.status_code == 404
    assert await _rows(db_session, "ml_rollback") == []


async def test_patch_de_pregunta_deja_fila_sin_guardar_los_valores(client, db_session, content_seed, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    r = await client.patch(
        f"/api/v1/content/questions/{content_seed['question_id']}",
        json={"question_es": "Texto nuevo de la pregunta?"},
        headers=_h({"X-Admin-Key": ADMIN_KEY}),
    )
    assert r.status_code == 200, r.text
    (row,) = await _rows(db_session, "content_patch")
    assert row.actor_id is None and row.result == "ok"
    assert row.data == {"question_id": content_seed["question_id"], "fields": ["question_es"], "content_version": 2}
    assert len(row.request_id or "") == 32  # sin cabecera X-Request-ID se genera un uuid hex


async def test_streak_reminder_se_registra_aunque_no_avise_a_nadie(client, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    with patch("app.services.push_service.send_to_user", AsyncMock(return_value=0)):
        r = await client.post("/api/v1/push/streak-reminder", headers=_h({"X-Admin-Key": ADMIN_KEY}))
    assert r.status_code == 200, r.text
    (row,) = await _rows(db_session, "push_streak")
    assert row.data == {"notified_users": 0, "notifications_sent": 0}


async def test_generate_deja_fila_porque_el_servicio_si_persiste(client, db_session, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    q = SimpleNamespace(
        id="q-fake", question_es="¿P?", question_en="Q?", options_es=["a", "b"], options_en=["a", "b"],
        correct_index=0, explanation_es="e", explanation_en="e", difficulty_tier="easy", source="fuente",
    )
    with patch("app.api.v1.endpoints.content.content_agent.generate_questions", AsyncMock(return_value=[q])):
        r = await client.post(
            "/api/v1/content/generate",
            json={"skill_id": "sk_x", "source_text": "x" * 60, "source_citation": "una cita", "n": 3},
            headers=_h({"X-Admin-Key": ADMIN_KEY}),
        )
    assert r.status_code == 201, r.text
    (row,) = await _rows(db_session, "content_generate")
    assert row.actor_id is None and row.data == {"skill_id": "sk_x", "requested": 3, "inserted": 1}


async def test_email_test_que_falla_deja_una_fila_con_result_error(client, db_session, owner, monkeypatch):
    from app.core.config import settings
    from app.models.auth import User2FA
    from app.services import email as email_service

    db_session.add(User2FA(user_id=owner.id, secret_key="JBSWY3DPEHPK3PXP", backup_codes=[], enabled=True))
    await db_session.commit()
    monkeypatch.setattr(settings, "RESEND_API_KEY", "re_test_key")

    def explota(to: str, subject: str, html: str) -> None:
        raise RuntimeError("Resend 403")

    monkeypatch.setattr(email_service, "_send_resend", explota)
    r = await client.post(
        "/api/v1/admin/email/test",
        headers=_h({"Authorization": f"Bearer {create_access_token(owner.id)}"}),
    )
    assert r.status_code == 503
    rows = await _rows(db_session, "email_test")
    assert sorted(x.result for x in rows) == ["error", "ok"]
