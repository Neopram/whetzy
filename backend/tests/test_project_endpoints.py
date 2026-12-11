"""Smoke tests for project endpoints (18.8 / 19.6)."""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token
from app.models.project import Project, ProjectStep, ProjectSubmission
from app.models.user import User


@pytest.mark.asyncio
async def test_list_projects_empty(client: AsyncClient) -> None:
    r = await client.get("/api/v1/projects")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


@pytest.mark.asyncio
async def test_get_project_not_found(client: AsyncClient) -> None:
    r = await client.get("/api/v1/projects/nonexistent")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_project_crud(client: AsyncClient, db_session: AsyncSession, auth_headers: dict[str, str]) -> None:
    project = Project(
        id=uuid.uuid4(),
        slug="test-hello-world",
        track_id="track01",
        runtime="python",
        name_es="Hola Mundo",
        name_en="Hello World",
        description_es="Primer proyecto",
        description_en="First project",
        difficulty=1,
        order=1,
    )
    db_session.add(project)

    step1 = ProjectStep(
        id=uuid.uuid4(),
        project_id=project.id,
        step_number=1,
        title_es="Paso 1",
        title_en="Step 1",
        instructions_es="Escribe print('hola')",
        instructions_en="Write print('hello')",
        starter_code="# your code here",
        test_code="assert True",
    )
    db_session.add(step1)
    await db_session.commit()

    r = await client.get("/api/v1/projects")
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 1
    assert any(p["slug"] == "test-hello-world" for p in data)

    r = await client.get("/api/v1/projects/test-hello-world")
    assert r.status_code == 200
    detail = r.json()
    assert detail["slug"] == "test-hello-world"
    assert len(detail["steps"]) == 1
    assert detail["steps"][0]["step_number"] == 1

    r = await client.post("/api/v1/projects/test-hello-world/start", headers=auth_headers)
    assert r.status_code == 201
    sub = r.json()
    assert sub["current_step"] == 1
    assert sub["completed"] is False

    r = await client.post("/api/v1/projects/test-hello-world/start", headers=auth_headers)
    assert r.status_code == 409

    r = await client.get("/api/v1/projects/test-hello-world/progress", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["current_step"] == 1

    r = await client.post(
        "/api/v1/projects/test-hello-world/submit-step",
        headers=auth_headers,
        # El resultado del navegador no es evidencia: el código se guarda,
        # pero el servidor no avanza pasos Python sin verificación confiable.
        json={"step_number": 1, "code": "print('hola')", "passed": True},
    )
    assert r.status_code == 200
    result = r.json()
    assert result["step_passed"] is False
    assert result["error"] == "server_verification_unavailable"
    assert result["completed"] is False
    assert result["current_step"] == 1
    assert result["step_code"] == {"1": "print('hola')"}
    assert result["verified"] is False

    r = await client.get("/api/v1/projects?track_id=track01")
    assert r.status_code == 200
    assert any(p["slug"] == "test-hello-world" for p in r.json())

    r = await client.get("/api/v1/projects?runtime=python")
    assert r.status_code == 200
    assert any(p["slug"] == "test-hello-world" for p in r.json())


@pytest.mark.asyncio
async def test_una_entrega_por_alumno_y_proyecto(db_session: AsyncSession, user: User) -> None:
    """Dos `start` a la vez pasaban los dos el «¿ya existe?» y dejaban dos filas;
    `submit-step` daba 500 desde ahí (e2e intermitente, 2026-10-27). Lo para el índice."""
    project = Project(
        id=uuid.uuid4(), slug="test-una-entrega", track_id="track01", runtime="sql",
        name_es="Una", name_en="One", difficulty=1, order=1,
    )
    db_session.add(project)
    db_session.add(ProjectSubmission(id=uuid.uuid4(), project_id=project.id, user_id=user.id))
    await db_session.commit()

    db_session.add(ProjectSubmission(id=uuid.uuid4(), project_id=project.id, user_id=user.id))
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()



@pytest.mark.asyncio
async def test_project_submission_is_scoped_to_the_authenticated_user(
    client: AsyncClient,
    db_session: AsyncSession,
    user: User,
    auth_headers: dict[str, str],
) -> None:
    """A second valid account cannot read or mutate another learner's submission."""
    project = Project(
        id=uuid.uuid4(),
        slug="test-submission-owner-scope",
        track_id="track01",
        runtime="python",
        name_es="Privado",
        name_en="Private",
        difficulty=1,
        order=1,
    )
    outsider = User(
        id=uuid.uuid4(),
        email=f"outsider-{uuid.uuid4().hex[:8]}@example.com",
        username=f"outsider{uuid.uuid4().hex[:8]}",
        hashed_password="not-a-real-password-hash",
        display_name="Other Learner",
        language="en",
    )
    db_session.add_all([project, outsider])
    await db_session.flush()

    submission = ProjectSubmission(
        id=uuid.uuid4(),
        project_id=project.id,
        user_id=user.id,
    )
    db_session.add(submission)
    await db_session.commit()

    outsider_headers = {
        "Authorization": f"Bearer {create_access_token(outsider.id)}"
    }

    progress = await client.get(
        f"/api/v1/projects/{project.slug}/progress",
        headers=outsider_headers,
    )
    assert progress.status_code == 404

    forged_step = await client.post(
        f"/api/v1/projects/{project.slug}/submit-step",
        headers=outsider_headers,
        json={"step_number": 1, "code": "SELECT 1;", "passed": True},
    )
    assert forged_step.status_code == 404

    owner_progress = await client.get(
        f"/api/v1/projects/{project.slug}/progress",
        headers=auth_headers,
    )
    assert owner_progress.status_code == 200
    assert owner_progress.json()["current_step"] == 1
    assert owner_progress.json()["step_code"] == {}

    persisted = await db_session.scalar(
        select(ProjectSubmission).where(ProjectSubmission.id == submission.id)
    )
    assert persisted is not None
    assert persisted.user_id == user.id
    assert persisted.current_step == 1
    assert persisted.step_code == {}
    assert persisted.completed is False
