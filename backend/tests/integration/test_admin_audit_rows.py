"""Las rutas de administración que no tenían rastro ahora dejan su fila (54.2).

`PATCH content/questions` (cambia lo que ve el alumno), `POST content/generate` (inserta preguntas) y
`push/streak-reminder` (envía notificaciones) van con `X-Admin-Key`, no con un usuario: `actor_id` es
nulo. Se guardan los campos tocados y los recuentos, no los valores.
"""

from __future__ import annotations

import itertools
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

from app.models.admin import AdminActionLog
from tests.admin_signer import AdminSigner

ADMIN_KEY = "test-admin-key-54-2"
_ip = itertools.count(30)


def _h(extra: dict | None = None) -> dict:
    h = {"X-Forwarded-For": f"203.0.116.{next(_ip) % 250 + 1}"}
    if extra:
        h.update(extra)
    return h


async def _rows(db, action: str) -> list[AdminActionLog]:
    return list((await db.scalars(select(AdminActionLog).where(AdminActionLog.action == action))).all())


async def test_patch_de_pregunta_deja_fila_sin_guardar_los_valores(client, db_session, content_seed, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    r = await client.patch(
        f"/api/v1/content/questions/{content_seed['question_id']}",
        json={"question_es": "Texto nuevo de la pregunta?"},
        headers=_h(), auth=AdminSigner(ADMIN_KEY),
    )
    assert r.status_code == 200, r.text
    (row,) = await _rows(db_session, "content_patch")
    assert row.actor_id is None and row.ip
    assert row.data == {"question_id": content_seed["question_id"], "fields": ["question_es"], "content_version": 2}


async def test_un_patch_sin_cambios_o_a_una_pregunta_inexistente_no_deja_fila(client, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    r = await client.patch(
        "/api/v1/content/questions/no-existe", json={"question_es": "x" * 12}, headers=_h(), auth=AdminSigner(ADMIN_KEY)
    )
    assert r.status_code == 404
    assert await _rows(db_session, "content_patch") == []


async def test_generate_deja_fila_porque_el_servicio_si_persiste(client, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    q = SimpleNamespace(
        id="q-fake", question_es="¿P?", question_en="Q?", options_es=["a", "b"], options_en=["a", "b"],
        correct_index=0, explanation_es="e", explanation_en="e", difficulty_tier="easy", source="fuente",
    )
    with patch("app.api.v1.endpoints.content.content_agent.generate_questions", AsyncMock(return_value=[q])):
        r = await client.post(
            "/api/v1/content/generate",
            json={"skill_id": "sk_x", "source_text": "x" * 60, "source_citation": "una cita", "n": 3},
            headers=_h(), auth=AdminSigner(ADMIN_KEY),
        )
    assert r.status_code == 201, r.text
    (row,) = await _rows(db_session, "content_generate")
    assert row.actor_id is None and row.data == {"skill_id": "sk_x", "requested": 3, "inserted": 1}


async def test_streak_reminder_se_registra_aunque_no_avise_a_nadie(client, db_session, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.CONTENT_ADMIN_KEY", ADMIN_KEY)
    with patch("app.services.push_service.send_to_user", AsyncMock(return_value=0)):
        r = await client.post("/api/v1/push/streak-reminder", headers=_h(), auth=AdminSigner(ADMIN_KEY))
    assert r.status_code == 200, r.text
    (row,) = await _rows(db_session, "push_streak")
    assert row.data == {"notified_users": 0, "notifications_sent": 0}
