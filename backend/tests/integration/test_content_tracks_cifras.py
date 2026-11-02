"""H7 (auditoría 2026-11, ADR-98): `/content/tracks` no publica el tamaño del banco a usuarios Free.

La cifra (`total_questions`) es una cifra del catálogo. Free recibe `null`; un plan de pago la recibe. El tamaño del
examen de certificación se queda para todos: el alumno lo necesita para decidir si hace el simulacro.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.content_loader import load_content

BASE = "/api/v1/content/tracks"


async def _tracks(client: AsyncClient, headers: dict[str, str]) -> list[dict]:
    res = await client.get(BASE, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


@pytest.mark.asyncio
async def test_free_no_recibe_el_tamano_del_banco(
    client: AsyncClient, auth_headers: dict[str, str], db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("CONTENT_DIR", raising=False)
    await load_content(db_session)

    tracks = await _tracks(client, auth_headers)

    assert tracks
    assert [t["id"] for t in tracks if t["total_questions"] is not None] == []
    # lo que el alumno necesita para el simulacro no se oculta
    aws = {t["id"]: t for t in tracks}["track08"]
    assert aws["exam_question_count"] == 65 and aws["exam_duration_minutes"] == 90


@pytest.mark.asyncio
async def test_un_plan_de_pago_si_recibe_el_tamano_del_banco(
    client: AsyncClient, auth_headers: dict[str, str], db_session: AsyncSession, user: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CONTENT_DIR", raising=False)
    await load_content(db_session)
    user.is_premium = True
    user.subscription_tier = "plus"
    await db_session.commit()

    tracks = await _tracks(client, auth_headers)

    assert tracks
    assert all(isinstance(t["total_questions"], int) for t in tracks)


@pytest.mark.asyncio
async def test_sin_sesion_no_hay_catalogo(client: AsyncClient) -> None:
    assert (await client.get(BASE)).status_code == 401
