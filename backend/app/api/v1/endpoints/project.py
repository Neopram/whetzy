"""Project endpoints: multi-step guided projects (18.8 / 19.6).

Progress is server-authoritative: SQL steps are tested by sql_sandbox. Python/JS
may run locally for exploration, but their client-reported result is never
accepted as completion or evidence until a trusted verifier exists. Submitted
code is still persisted so the learner can resume.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.db import get_db
from app.core.security import get_current_user
from app.models.project import Project, ProjectSubmission
from app.models.user import User
from app.schemas.project import (
    ProjectDetail,
    ProjectRead,
    StepSubmitRequest,
    StepSubmitResult,
    SubmissionRead,
)
from app.services.sql_sandbox import check_sql_async

router = APIRouter()


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    track_id: str | None = None,
    runtime: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[Project]:
    stmt = select(Project).order_by(Project.order)
    if track_id:
        stmt = stmt.where(Project.track_id == track_id)
    if runtime:
        stmt = stmt.where(Project.runtime == runtime)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/{slug}", response_model=ProjectDetail)
async def get_project(slug: str, db: AsyncSession = Depends(get_db)) -> Project:
    result = await db.execute(
        select(Project)
        .where(Project.slug == slug)
        .options(selectinload(Project.steps))
    )
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "project not found")
    return project


@router.post("/{slug}/start", response_model=SubmissionRead, status_code=201)
async def start_project(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectSubmission:
    result = await db.execute(select(Project).where(Project.slug == slug))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "project not found")

    # Sin SELECT previo: «mirar y luego insertar» dejaba pasar a las dos
    # peticiones que llegan a la vez (el efecto de ProjectRunner corre dos veces
    # en StrictMode; dos pestañas). Las dos daban 201, quedaban dos filas y
    # `submit-step` reventaba con 500 en `scalar_one_or_none` (e2e intermitente
    # de aprender.spec.ts, 2026-10-27). Decide el índice único.
    submission = ProjectSubmission(
        id=uuid.uuid4(),
        project_id=project.id,
        user_id=current_user.id,
    )
    db.add(submission)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "already started") from None
    await db.commit()
    await db.refresh(submission)
    return submission


@router.get("/{slug}/progress", response_model=SubmissionRead)
async def get_project_progress(
    slug: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectSubmission:
    result = await db.execute(select(Project).where(Project.slug == slug))
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "project not found")

    sub = await db.execute(
        select(ProjectSubmission).where(
            ProjectSubmission.project_id == project.id,
            ProjectSubmission.user_id == current_user.id,
        )
    )
    submission = sub.scalar_one_or_none()
    if submission is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not started")
    return submission


@router.post("/{slug}/submit-step", response_model=StepSubmitResult)
async def submit_step(
    slug: str,
    body: StepSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StepSubmitResult:
    result = await db.execute(
        select(Project)
        .where(Project.slug == slug)
        .options(selectinload(Project.steps))
    )
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "project not found")

    sub = await db.execute(
        select(ProjectSubmission)
        .where(
            ProjectSubmission.project_id == project.id,
            ProjectSubmission.user_id == current_user.id,
        )
        .with_for_update()
    )
    submission = sub.scalar_one_or_none()
    if submission is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "not started")
    if submission.completed:
        raise HTTPException(status.HTTP_409_CONFLICT, "already completed")
    if body.step_number != submission.current_step:
        raise HTTPException(status.HTTP_409_CONFLICT, "not the current step")
    step = next((s for s in project.steps if s.step_number == body.step_number), None)
    if step is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "step not found")

    # Se guarda también lo que no pasa: salir y volver no pierde el trabajo.
    submission.step_code = {**(submission.step_code or {}), str(step.step_number): body.code}

    error: str | None = None
    timed_out = False
    if project.runtime == "sql":
        check = await check_sql_async(body.code, step.test_code)
        passed, error, timed_out = check.passed, check.error, check.timed_out
    else:
        # Python/JS run only in the learner's browser. The client can forge
        # `passed`, so local execution is exploratory and cannot advance
        # server-authoritative progress or produce completion evidence.
        passed = False
        error = "server_verification_unavailable"

    if passed:
        last = max(s.step_number for s in project.steps)
        if step.step_number >= last:
            submission.completed = True
            submission.completed_at = datetime.now(UTC)
            submission.verified = project.runtime == "sql"
        else:
            submission.current_step = step.step_number + 1

    await db.commit()
    await db.refresh(submission)
    return StepSubmitResult(
        **SubmissionRead.model_validate(submission).model_dump(),
        step_passed=passed,
        error=error,
        timed_out=timed_out,
    )
