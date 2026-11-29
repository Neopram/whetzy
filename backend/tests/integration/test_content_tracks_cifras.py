"""H7 / ADR-98: /content/tracks does not expose bank size to Free.

The certification blueprint/format remains in the DTO for the mock-exam flow.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.content_loader import load_content

BASE = "/api/v1/content/tracks"


async def _tracks(client: AsyncClient, headers: dict[str, str]) -> list[dict]:
    response = await client.get(BASE, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_free_no_recibe_el_tamano_del_banco(
    client: AsyncClient,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CONTENT_DIR", raising=False)
    await load_content(db_session)

    tracks = await _tracks(client, auth_headers)

    assert tracks
    assert all(track["total_questions"] is None for track in tracks)
    certification = next(track for track in tracks if track["id"] == "track08")
    assert certification["exam_question_count"] == 65
    assert certification["exam_duration_minutes"] == 90


@pytest.mark.asyncio
async def test_paid_plan_receives_catalog_bank_size(
    client: AsyncClient,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
    user: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CONTENT_DIR", raising=False)
    await load_content(db_session)
    user.is_premium = True
    user.subscription_tier = "plus"
    await db_session.commit()

    tracks = await _tracks(client, auth_headers)

    assert tracks
    assert all(isinstance(track["total_questions"], int) for track in tracks)


@pytest.mark.asyncio
async def test_anonymous_cannot_read_the_catalog(client: AsyncClient) -> None:
    response = await client.get(BASE)
    assert response.status_code == 401
