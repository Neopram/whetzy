"""Legacy refresh tokens without session IDs must fail closed."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.core.security import create_refresh_token
from app.models.user import User


@pytest.mark.asyncio
async def test_refresh_rejects_legacy_token_without_sid(
    client: AsyncClient, user: User
) -> None:
    token = create_refresh_token(user.id, jwt_version=user.jwt_version)

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": token},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid refresh token"}
    assert "set-cookie" not in response.headers
