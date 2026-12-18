"""Integration tests for POST /ml/rollback (S.2, 2026-10-04).

Admin-only: this endpoint swaps the DKT checkpoint that serves every live
user's skill-selection in one call — a plain learner must not be able to
roll back a production model. Does not exercise `_Registry` itself (that's
tests/unit/test_model_registry.py); only the HTTP-level auth boundary.
"""

from __future__ import annotations

import pytest

from app.core.security import create_access_token
from app.ml.registry import registry

ML = "/api/v1/ml"


def _h(user) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.mark.asyncio
async def test_rollback_requires_auth(client) -> None:
    resp = await client.post(f"{ML}/rollback", params={"version": 1})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_rollback_rejects_a_non_admin_user(client, auth_headers) -> None:
    resp = await client.post(f"{ML}/rollback", params={"version": 1}, headers=auth_headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_rollback_lets_an_admin_through_the_auth_gate(client, owner2fa) -> None:
    """An admin clears the 403 gate — what happens next (404 with no
    checkpoints in this test environment) is _Registry's own business,
    covered by test_model_registry.py."""
    resp = await client.post(f"{ML}/rollback", params={"version": 1}, headers=_h(owner2fa))
    assert resp.status_code != 403



@pytest.mark.asyncio
async def test_rollback_fails_closed_until_version_state_is_durable(
    client, owner2fa, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def forbidden_rollback(_version: int) -> None:
        raise AssertionError("process-local rollback must not execute")

    monkeypatch.setattr(registry, "rollback", forbidden_rollback)
    response = await client.post(
        f"{ML}/rollback",
        params={"version": 1},
        headers=_h(owner2fa),
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "durable_ml_rollback_unavailable"
