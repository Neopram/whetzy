"""Timed certification mock exam endpoints (10.3)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import get_current_user
from app.models.content import Domain, Skill, Track
from app.models.exam import Certificate, MockExamAttempt
from app.models.user import User, UserSkillState
from app.schemas.content import QuestionPublic
from app.schemas.exam import (
    CertificatePublic,
    CertificationAccess,
    CertificationReadiness,
    CertificationUnlockRequest,
    DomainReadiness,
    ExamProgressResponse,
    ExamProgressUpdate,
    MockExamStartRequest,
    MockExamStartResponse,
    MockExamSubmitRequest,
    MockExamSubmitResponse,
    TestOutBlueprint,
    TrackExamBlueprint,
    TrackExamStartResponse,
    TrackExamSubmitResponse,
)
from app.services import certification as certification_service
from app.services import learning_rewards
from app.services import mock_exam as mock_exam_service
from app.services import quiz as quiz_service
from app.services import track_exam as track_exam_service
from app.services.domain_mastery import (
    compute_domain_mastery,
    compute_weighted_overall_mastery,
    is_domain_ready,
    is_ready_for_simulacro,
)
from app.services.timed_exam_snapshots import snapshot_by_id

router = APIRouter()


async def _load_own_attempt(
    db: AsyncSession, attempt_id: uuid.UUID, user: User
) -> MockExamAttempt:
    attempt = await db.get(MockExamAttempt, attempt_id)
    # Same 404 whether it does not exist or belongs to someone else: telling
    # the two apart would let anyone enumerate other people's attempts.
    if attempt is None or attempt.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "mock exam attempt not found")
    return attempt


@router.post("/mock/start", response_model=MockExamStartResponse, status_code=201)
async def start_mock_exam(
    payload: MockExamStartRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MockExamStartResponse:
    try:
        attempt = await mock_exam_service.start_attempt(db, current_user, payload.track_id)
    except mock_exam_service.MockExamError as err:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(err)) from err
    return await _serialise_mock_start(db, attempt)


async def _serialise_mock_start(db: AsyncSession, attempt: MockExamAttempt) -> MockExamStartResponse:
    # `get_db` yields a session and never commits, so every endpoint that writes
    # commits for itself - see auth.py, which does it at each write. A flush
    # alone is not enough: on Postgres the transaction is discarded when the
    # session closes and the attempt would not exist by the time the learner
    # answers. It survives on SQLite, which is what local tooling and the tests
    # use, so this is a difference that only shows up in production.
    await db.commit()

    frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
    if frozen is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "new timed exam attempt is missing its delivery snapshot",
        )

    return MockExamStartResponse(
        attempt_id=attempt.id,
        track_id=attempt.track_id,
        duration_minutes=attempt.duration_minutes,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        questions=[QuestionPublic.model_validate(frozen[qid]["public"]) for qid in attempt.question_ids],
        saved_answers=attempt.saved_answers or {},
        current_index=attempt.current_index or 0,
        progress_version=attempt.progress_version or 0,
    )


@router.get("/mock/active", response_model=MockExamStartResponse)
async def resume_active_mock_exam(
    track_id: str,
    kind: str = Query(default="certification"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MockExamStartResponse:
    """Resume the newest owned in-progress mock/certifying sitting for this track."""
    if kind not in {"certification", certification_service.KIND_CERTIFYING}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid mock exam kind")
    attempt = await db.scalar(
        select(MockExamAttempt)
        .where(
            MockExamAttempt.user_id == current_user.id,
            MockExamAttempt.track_id == track_id,
            MockExamAttempt.kind == kind,
            MockExamAttempt.status == "in_progress",
        )
        .order_by(MockExamAttempt.started_at.desc(), MockExamAttempt.id.desc())
        .limit(1)
    )
    if attempt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no active mock exam")
    frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
    if frozen is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "active exam snapshot is unavailable")
    return MockExamStartResponse(
        attempt_id=attempt.id,
        track_id=attempt.track_id,
        duration_minutes=attempt.duration_minutes,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        questions=[QuestionPublic.model_validate(frozen[qid]["public"]) for qid in attempt.question_ids],
        saved_answers=attempt.saved_answers or {},
        current_index=attempt.current_index or 0,
        progress_version=attempt.progress_version or 0,
    )


@router.put("/attempts/{attempt_id}/progress", response_model=ExamProgressResponse)
async def save_exam_progress(
    attempt_id: uuid.UUID,
    payload: ExamProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ExamProgressResponse:
    """Atomically persist answers and current position with optimistic concurrency."""
    attempt = await db.scalar(
        select(MockExamAttempt)
        .where(
            MockExamAttempt.id == attempt_id,
            MockExamAttempt.user_id == current_user.id,
        )
        .with_for_update()
    )
    if attempt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "mock exam attempt not found")
    if attempt.status != "in_progress" or mock_exam_service.is_expired(attempt):
        raise HTTPException(status.HTTP_409_CONFLICT, "exam attempt is no longer active")
    if payload.expected_version != (attempt.progress_version or 0):
        raise HTTPException(status.HTTP_409_CONFLICT, "exam progress version conflict")
    if payload.current_index >= len(attempt.question_ids):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "current question index is out of range")
    if not set(payload.answers).issubset(set(attempt.question_ids)):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "answer references a question outside this exam")
    frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
    if frozen is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "exam snapshot is unavailable")
    for question_id, selected_index in payload.answers.items():
        public = frozen[question_id]["public"]
        options = public.get("options_es") or public.get("options_en") or []
        if selected_index < 0 or selected_index > 9 or (options and selected_index >= len(options)):
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "selected option is out of range")

    attempt.saved_answers = dict(payload.answers)
    attempt.current_index = payload.current_index
    attempt.progress_version = (attempt.progress_version or 0) + 1
    await db.commit()
    return ExamProgressResponse(
        answers=attempt.saved_answers,
        current_index=attempt.current_index,
        progress_version=attempt.progress_version,
    )


@router.post("/mock/{attempt_id}/submit", response_model=MockExamSubmitResponse)
async def submit_mock_exam(
    attempt_id: uuid.UUID,
    payload: MockExamSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MockExamSubmitResponse:
    attempt = await _load_own_attempt(db, attempt_id, current_user)
    if attempt.status != "in_progress":
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"attempt already {attempt.status}"
        )

    # A late submission is still graded - refusing to score it would lose the
    # learner's work - but it is recorded as expired, so a score obtained past
    # the deadline can never be read as one obtained within it.
    expired = mock_exam_service.is_expired(attempt)
    answers = {a.question_id: a.selected_index for a in payload.answers}
    report = await mock_exam_service.score_attempt(db, attempt, answers)

    certificate_public = None
    if attempt.kind == certification_service.KIND_CERTIFYING:
        report = certification_service.add_verdict(report, attempt)
        if report.get("evidence_eligible", False):
            certificate = await track_exam_service.issue_certificate(db, attempt, report, expired=expired)
            certificate_public = await _certificate_public(db, certificate) if certificate else None

    attempt.report = report
    attempt.submitted_at = datetime.now(UTC)
    attempt.status = "expired" if expired else "submitted"
    await db.commit()

    return MockExamSubmitResponse(
        attempt_id=attempt.id,
        status=attempt.status,
        expired=expired,
        report=report,  # type: ignore[arg-type]
        certificate=certificate_public,
    )


@router.get("/mock/{attempt_id}", response_model=MockExamSubmitResponse)
async def get_mock_exam_result(
    attempt_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MockExamSubmitResponse:
    """Rereads a finished attempt, returning the report exactly as it was
    scored - the numbers a learner was shown must not change afterwards."""
    attempt = await _load_own_attempt(db, attempt_id, current_user)
    if attempt.report is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "attempt has not been submitted yet")
    return MockExamSubmitResponse(
        attempt_id=attempt.id,
        status=attempt.status,
        expired=attempt.status == "expired",
        report=attempt.report,  # type: ignore[arg-type]
    )


# ── Track final exam and module test-out (17.2) ─────────────────────────────


async def _start_and_serialise(
    db: AsyncSession, attempt: MockExamAttempt
) -> TrackExamStartResponse:
    # See the note in `start_mock_exam`: `get_db` never commits, and on Postgres
    # an uncommitted attempt is gone by the time the learner answers.
    await db.commit()

    frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
    if frozen is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "new timed exam attempt is missing its delivery snapshot",
        )

    return TrackExamStartResponse(
        attempt_id=attempt.id,
        track_id=attempt.track_id,
        module_id=attempt.module_id,
        kind=attempt.kind,
        duration_minutes=attempt.duration_minutes,
        pass_pct=attempt.pass_pct or track_exam_service.DEFAULT_PASS_PCT,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        questions=[QuestionPublic.model_validate(frozen[qid]["public"]) for qid in attempt.question_ids],
        saved_answers=attempt.saved_answers or {},
        current_index=attempt.current_index or 0,
        progress_version=attempt.progress_version or 0,
    )


@router.get("/track/{track_id}/blueprint", response_model=TrackExamBlueprint)
async def get_track_exam_blueprint(
    track_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrackExamBlueprint:
    """How many questions, how long, and what passing means - before committing.

    Starting an exam you cannot finish is a bad way to find out it is 50
    questions long, so the numbers are published first and come from the same
    function that draws the exam.
    """
    try:
        blueprint = await track_exam_service.track_exam_blueprint(db, track_id)
    except track_exam_service.TrackExamError as err:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(err)) from err
    return TrackExamBlueprint(**blueprint)


@router.get("/certification/{track_id}/readiness", response_model=CertificationReadiness)
async def get_certification_readiness(
    track_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CertificationReadiness:
    """BKT-based domain readiness for a certification track.

    For each exam domain returns the user's mean p_known (BKT posterior)
    over EVERY skill in that domain, an unattempted one counting 0 (42.6,
    see `compute_domain_mastery`), weighted by exam_weight_pct, via `app.services.domain_mastery` (C.2) -
    the single function also meant to back a domain-mastery breakdown on
    Hoy, Rutas and Estadísticas. A domain is marked 'ready' when
    p_known_mean >= DOMAIN_READY_THRESHOLD. A domain with zero attempted
    skills reports `p_known_mean=None` ("sin datos"), not a BKT-prior
    placeholder: "we have no evidence yet" and "we have evidence and it's
    bad" are different claims, and conflating them is exactly the kind of
    confident-looking-but-empty claim a readiness screen can't afford.

    `ready_for_simulacro` (B.11) is the single yes/no a "take the mock exam
    now?" screen needs: every domain ready, none still sin datos. One
    domain short of the bar holds back the whole track - the point is to
    say "not quite yet, here's what's missing" via the per-domain list
    above, not to let a strong domain average paper over a weak one.
    """
    track = await db.get(Track, track_id)
    if track is None or not track.is_certification:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "certification track not found")

    domains = (
        await db.scalars(
            select(Domain).where(Domain.track_id == track_id).order_by(Domain.order)
        )
    ).all()
    if not domains:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{track_id} has no exam domains")

    # Fetch all skills and the user's known states in one round-trip each.
    all_skills = (
        await db.scalars(
            select(Skill)
            .join(Domain, Skill.domain_id == Domain.id)
            .where(Domain.track_id == track_id)
        )
    ).all()
    skill_ids = [s.id for s in all_skills]

    known_states = (
        await db.scalars(
            select(UserSkillState).where(
                UserSkillState.user_id == current_user.id,
                UserSkillState.skill_id.in_(skill_ids),
            )
        )
    ).all()
    p_known_by_skill: dict[str, float] = {uss.skill_id: uss.p_known for uss in known_states}
    state_by_skill = {uss.skill_id: uss for uss in known_states}

    # Group skills by domain.
    skills_by_domain: dict[str, list[Skill]] = {d.id: [] for d in domains}
    for skill in all_skills:
        if skill.domain_id in skills_by_domain:
            skills_by_domain[skill.domain_id].append(skill)

    masteries = [
        compute_domain_mastery(
            domain.id, domain.weight_pct,
            [s.id for s in skills_by_domain[domain.id]], p_known_by_skill,
        )
        for domain in domains
    ]
    domain_results = [
        DomainReadiness(
            domain_id=mastery.domain_id,
            name_es=domain.name_es,
            name_en=domain.name_en,
            weight_pct=mastery.weight_pct,
            p_known_mean=mastery.p_known_mean,
            skills_assessed=mastery.skills_assessed,
            skills_total=mastery.skills_total,
            ready=is_domain_ready(mastery),
            answers=sum(
                state_by_skill[s.id].attempts
                for s in skills_by_domain[domain.id]
                if s.id in state_by_skill
            ),
            correct=sum(
                state_by_skill[s.id].correct_count
                for s in skills_by_domain[domain.id]
                if s.id in state_by_skill
            ),
        )
        for domain, mastery in zip(domains, masteries, strict=True)
    ]

    return CertificationReadiness(
        track_id=track_id,
        domains=domain_results,
        overall_p_known=compute_weighted_overall_mastery(masteries),
        ready_for_simulacro=is_ready_for_simulacro(masteries),
        cert_code=track.cert_code,
        exam_guide=track.exam_guide,
        exam_guide_url=track.exam_guide_url,
        blueprint_version=track.blueprint_version,
    )


@router.post("/track/{track_id}/start", response_model=TrackExamStartResponse, status_code=201)
async def start_track_exam(
    track_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrackExamStartResponse:
    try:
        attempt = await track_exam_service.start_track_final(db, current_user, track_id)
    except track_exam_service.TrackExamError as err:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(err)) from err
    return await _start_and_serialise(db, attempt)


@router.get("/track/active", response_model=TrackExamStartResponse)
async def resume_active_track_exam(
    track_id: str | None = Query(default=None),
    kind: str = Query(default=track_exam_service.KIND_TRACK_FINAL),
    module_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrackExamStartResponse:
    """Resume the newest owned in-progress track-final or test-out sitting."""
    if kind not in {track_exam_service.KIND_TRACK_FINAL, track_exam_service.KIND_TEST_OUT}:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "invalid track exam kind")
    if kind == track_exam_service.KIND_TEST_OUT and not module_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "module_id is required for test-out")
    if kind == track_exam_service.KIND_TRACK_FINAL and not track_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "track_id is required for track final")
    statement = select(MockExamAttempt).where(
        MockExamAttempt.user_id == current_user.id,
        MockExamAttempt.kind == kind,
        MockExamAttempt.status == "in_progress",
    )
    if track_id:
        statement = statement.where(MockExamAttempt.track_id == track_id)
    if kind == track_exam_service.KIND_TEST_OUT:
        statement = statement.where(MockExamAttempt.module_id == module_id)
    attempt = await db.scalar(
        statement.order_by(MockExamAttempt.started_at.desc(), MockExamAttempt.id.desc()).limit(1)
    )
    if attempt is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no active track exam")
    frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
    if frozen is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "active exam snapshot is unavailable")
    return TrackExamStartResponse(
        attempt_id=attempt.id,
        track_id=attempt.track_id,
        module_id=attempt.module_id,
        kind=attempt.kind,
        duration_minutes=attempt.duration_minutes,
        pass_pct=attempt.pass_pct or track_exam_service.DEFAULT_PASS_PCT,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        questions=[QuestionPublic.model_validate(frozen[qid]["public"]) for qid in attempt.question_ids],
        saved_answers=attempt.saved_answers or {},
        current_index=attempt.current_index or 0,
        progress_version=attempt.progress_version or 0,
    )


@router.get("/module/{module_id}/test-out/blueprint", response_model=TestOutBlueprint)
async def get_test_out_blueprint(
    module_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TestOutBlueprint:
    """Size of a module test-out and whether its questions are there to draw it."""
    try:
        blueprint = await track_exam_service.test_out_blueprint(db, module_id)
    except track_exam_service.TrackExamError as err:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(err)) from err
    return TestOutBlueprint(**blueprint)


@router.post(
    "/module/{module_id}/test-out/start",
    response_model=TrackExamStartResponse,
    status_code=201,
)
async def start_test_out(
    module_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrackExamStartResponse:
    try:
        attempt = await track_exam_service.start_test_out(db, current_user, module_id)
    except track_exam_service.TrackExamError as err:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(err)) from err
    return await _start_and_serialise(db, attempt)


@router.post("/track/{attempt_id}/submit", response_model=TrackExamSubmitResponse)
async def submit_track_exam(
    attempt_id: uuid.UUID,
    payload: MockExamSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrackExamSubmitResponse:
    """Grades a track final or a test-out.

    `{attempt_id}` rather than a track id: you submit a *sitting*, and a learner
    can have sat the same track more than once.
    """
    attempt = await _load_own_attempt(db, attempt_id, current_user)
    if attempt.kind in ("certification", certification_service.KIND_CERTIFYING):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "this is a certification mock or certifying exam - "
            "submit it to POST /exams/mock/{attempt_id}/submit",
        )
    if attempt.status != "in_progress":
        raise HTTPException(status.HTTP_409_CONFLICT, f"attempt already {attempt.status}")

    # Graded even when late - refusing would lose the learner's work - but
    # recorded as expired so a late score is never read as an on-time one.
    expired = track_exam_service.is_expired(attempt)
    answers = {a.question_id: a.selected_index for a in payload.answers}
    report = await track_exam_service.score_attempt(db, attempt, answers)

    mastery_updated: dict[str, float] = {}
    engine_transitions: list[dict[str, Any]] = []
    if attempt.kind == track_exam_service.KIND_TEST_OUT and report["passed"] and not expired:
        # Only a passed, on-time test-out moves mastery. A failed one is still a
        # sitting the learner did, but letting it push mastery *down* would
        # punish trying to skip ahead - and an expired one says nothing about
        # what they know, only about the clock.
        frozen = snapshot_by_id(attempt.question_snapshots, attempt.question_ids)
        if frozen is not None:
            for question_id in attempt.question_ids:
                item = frozen[question_id]
                # The snapshot is sufficient for the engine; do not require a
                # mutable Question row to survive for an already-started exam.
                question = SimpleNamespace(id=question_id)
                chosen = answers.get(question_id)
                evidence = item["evidence"]
                correct = chosen is not None and chosen == item["grader"]["correct_index"]
                transition: dict[str, Any] = {}
                mastery_updated[evidence["skill_id"]] = await quiz_service.apply_exam_evidence(
                    db,
                    current_user,
                    question,
                    correct,
                    response_time_ms=evidence["expected_time_ms"],
                    frozen=item,
                    transition_out=transition,
                )
                engine_transitions.append({
                    "question_id": question_id,
                    "skill_id": evidence["skill_id"],
                    "transition": transition,
                })

    certificate = (
        await track_exam_service.issue_certificate(db, attempt, report, expired=expired)
        if report.get("evidence_eligible", False) else None
    )
    certificate_public = await _certificate_public(db, certificate) if certificate else None

    # Test-out engine transitions are private audit evidence, separate from
    # the learner-facing report. Track finals do not mutate mastery here.
    if engine_transitions:
        attempt.engine_transition_ledger = engine_transitions

    attempt.report = report
    attempt.submitted_at = datetime.now(UTC)
    attempt.status = "expired" if expired else "submitted"
    await db.commit()
    # Un test-out aprobado sube dominio: puede cerrar el módulo y pagar las
    # skills saltadas (ECONOMIA §2.2).
    await learning_rewards.award_learning_credits(db, current_user)
    await db.commit()

    return TrackExamSubmitResponse(
        attempt_id=attempt.id,
        status=attempt.status,
        expired=expired,
        report=report,  # type: ignore[arg-type]
        certificate=certificate_public,
        mastery_updated=mastery_updated,
    )


async def _certificate_public(db: AsyncSession, certificate: Certificate) -> CertificatePublic:
    user = await db.get(User, certificate.user_id)
    track = await db.get(Track, certificate.track_id)
    return CertificatePublic(
        code=certificate.code,
        username=user.username if user else "",
        track_id=certificate.track_id,
        track_name_es=track.name_es if track else certificate.track_id,
        track_name_en=track.name_en if track else certificate.track_id,
        score_pct=certificate.score_pct,
        questions=certificate.questions,
        issued_at=certificate.issued_at,
        revoked=certificate.revoked,
        is_certification=bool(track and track.is_certification),
    )


@router.get("/certificates/{code}", response_model=CertificatePublic)
async def verify_certificate(
    code: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> CertificatePublic:
    """Public verification. **No authentication on purpose.**

    A certificate whose holder must be logged in to prove it is not verifiable
    by the person who needs to verify it - an employer, a reviewer - so this
    endpoint is open. What keeps it from becoming a directory of everyone who
    ever passed anything is that the only key is a 128-bit code: it is not
    enumerable, not derived from the user or the track, and only reaches someone
    because the holder chose to give it to them.

    It returns the holder's username, which is already the public identity used
    in leagues and duels, plus the score, the track and the date. No email, no
    id, nothing about any other sitting. A revoked certificate still resolves
    and says so - a 404 cannot be told apart from a code that never existed.
    """
    certificate = (await db.scalars(select(Certificate).where(Certificate.code == code))).first()
    if certificate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "certificate not found")
    response.headers["Cache-Control"] = "public, max-age=3600"
    return await _certificate_public(db, certificate)


@router.get("/certificates/{code}/badge")
async def certificate_badge(
    code: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Open Badges 3.0 JSON-LD assertion (29.10, ADR-37). Public, no auth."""
    from app.services.open_badges import build_credential, sign_credential

    certificate = (await db.scalars(select(Certificate).where(Certificate.code == code))).first()
    if certificate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "certificate not found")

    pub = await _certificate_public(db, certificate)
    credential = build_credential(
        code=pub.code,
        username=pub.username,
        track_id=pub.track_id,
        track_name_en=pub.track_name_en,
        track_name_es=pub.track_name_es,
        score_pct=pub.score_pct,
        questions=pub.questions,
        issued_at=pub.issued_at,
        revoked=pub.revoked,
        is_certification=pub.is_certification,
    )
    signed = sign_credential(credential)

    import json
    body = json.dumps(signed, ensure_ascii=False, indent=2)
    return Response(
        content=body,
        media_type="application/ld+json",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/certificates/{code}/qr")
async def certificate_qr(
    code: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """QR code PNG for the certificate verification URL (29.10). Public, no auth."""
    from app.services.open_badges import qr_png_bytes

    certificate = (await db.scalars(select(Certificate).where(Certificate.code == code))).first()
    if certificate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "certificate not found")

    png = qr_png_bytes(code)
    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )


# ── Paid certifying exam (38.7, ADR-49) ──────────────────────────────────────


@router.get("/certification/{track_id}/access", response_model=CertificationAccess)
async def get_certification_access(
    track_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CertificationAccess:
    try:
        data = await certification_service.access(db, current_user, track_id)
    except mock_exam_service.MockExamError as err:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(err)) from err
    return CertificationAccess(**data)


@router.post("/certification/{track_id}/unlock-with-credits", response_model=CertificationAccess)
async def unlock_certification_with_credits(
    track_id: str,
    body: CertificationUnlockRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CertificationAccess:
    """Desbloquea el examen certificador con créditos (ADR-83); 409 si no llegan."""
    try:
        data = await certification_service.unlock_with_credits(db, current_user, track_id, str(body.request_id))
    except mock_exam_service.MockExamError as err:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(err)) from err
    except certification_service.InsufficientCredits as err:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, certification_service.INSUFFICIENT_CREDITS) from err
    except certification_service.UnlockNotRequired as err:
        raise HTTPException(status.HTTP_409_CONFLICT, certification_service.UNLOCK_NOT_REQUIRED) from err
    except certification_service.NotAvailable as err:
        raise HTTPException(status.HTTP_409_CONFLICT, certification_service.NOT_AVAILABLE) from err
    await db.commit()
    return CertificationAccess(**data)


@router.post("/certification/{track_id}/start", response_model=MockExamStartResponse, status_code=201)
async def start_certifying_exam(
    track_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MockExamStartResponse:
    """Starts the certifying exam; submit it to `POST /exams/mock/{attempt_id}/submit`."""
    try:
        attempt = await certification_service.start(db, current_user, track_id)
    except certification_service.NotAvailable as err:
        raise HTTPException(status.HTTP_409_CONFLICT, certification_service.NOT_AVAILABLE) from err
    except certification_service.PaymentRequired as err:
        raise HTTPException(status.HTTP_402_PAYMENT_REQUIRED, certification_service.PURCHASE_REQUIRED) from err
    except mock_exam_service.MockExamError as err:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(err)) from err
    return await _serialise_mock_start(db, attempt)
