"""Database-backed properties for quiz ownership, replay and transaction rollback."""
from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.db import get_db
from app.main import app
from app.models.content import Question
from app.models.lesson_completion import LessonCompletion
from app.models.session import Response, StudySession
from app.models.user import User, UserSkillState
from app.services import quiz as quiz_service


QUIZ = "/api/v1/quiz"


def _headers(auth_headers: dict[str, str]) -> dict[str, str]:
    return {
        **auth_headers,
        "X-Forwarded-For": f"198.51.100.{(uuid.uuid4().int % 240) + 10}",
    }


async def _mark_lesson_seen(db_session, user: User, skill_id: str) -> None:
    existing = await db_session.scalar(
        select(LessonCompletion).where(
            LessonCompletion.user_id == user.id,
            LessonCompletion.skill_id == skill_id,
        )
    )
    if existing is None:
        db_session.add(LessonCompletion(user_id=user.id, skill_id=skill_id))
        await db_session.commit()


@pytest.mark.parametrize(
    ("selected_index", "declared_unknown", "response_time_ms", "expected_correct"),
    [
        (0, False, 120, True),
        (1, False, 1800, False),
        (None, True, 600, False),
    ],
)
@pytest.mark.asyncio
async def test_generated_same_event_replay_applies_each_domain_effect_once(
    client,
    db_session,
    user,
    auth_headers,
    content_seed,
    selected_index,
    declared_unknown,
    response_time_ms,
    expected_correct,
):
    await _mark_lesson_seen(db_session, user, content_seed["skill_id"])
    headers = _headers(auth_headers)
    started = await client.post(
        f"{QUIZ}/start",
        json={"skill_id": content_seed["skill_id"], "mode": "study"},
        headers=headers,
    )
    assert started.status_code == 200, started.text
    session_id = uuid.UUID(started.json()["session_id"])
    question_id = started.json()["question"]["id"]
    event_id = str(uuid.uuid4())
    payload = {
        "session_id": str(session_id),
        "question_id": question_id,
        "selected_index": selected_index,
        "declared_unknown": declared_unknown,
        "response_time_ms": response_time_ms,
        "event_id": event_id,
    }

    first = await client.post(f"{QUIZ}/answer", json=payload, headers=headers)
    assert first.status_code == 200, first.text
    first_payload = first.json()

    response_count_after_first = await db_session.scalar(
        select(func.count(Response.id)).where(Response.session_id == session_id)
    )
    persisted = await db_session.scalar(
        select(Response).where(Response.event_id == event_id)
    )
    session_after_first = await db_session.get(StudySession, session_id)
    state_after_first = await db_session.scalar(
        select(UserSkillState).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id == content_seed["skill_id"],
        )
    )
    refreshed_user = await db_session.get(User, user.id)
    assert persisted is not None
    assert session_after_first is not None
    assert state_after_first is not None
    assert refreshed_user is not None
    await db_session.refresh(refreshed_user)
    xp_after_first = refreshed_user.total_xp
    attempts_after_first = state_after_first.attempts

    replay = await client.post(f"{QUIZ}/answer", json=payload, headers=headers)
    assert replay.status_code == 200, replay.text
    replay_payload = replay.json()
    expected_replay_payload = {**first_payload, "events": []}
    assert replay_payload == expected_replay_payload

    await db_session.refresh(session_after_first)
    await db_session.refresh(state_after_first)
    await db_session.refresh(refreshed_user)
    response_count_after_replay = await db_session.scalar(
        select(func.count(Response.id)).where(Response.session_id == session_id)
    )

    assert response_count_after_first == 1
    assert response_count_after_replay == 1
    assert persisted.result_snapshot == first_payload
    assert session_after_first.questions_answered == 1
    assert session_after_first.correct_count == int(expected_correct)
    assert state_after_first.attempts == attempts_after_first == 1
    assert state_after_first.unknown_count == int(declared_unknown)
    assert refreshed_user.total_xp == xp_after_first
    assert first_payload["correct"] is expected_correct


@pytest.mark.asyncio
async def test_cross_user_event_replay_is_rejected_without_leaking_or_mutating(
    client,
    db_session,
    user,
    plus_user,
    auth_headers,
    plus_auth_headers,
    content_seed,
):
    await _mark_lesson_seen(db_session, user, content_seed["skill_id"])
    await _mark_lesson_seen(db_session, plus_user, content_seed["skill_id"])
    owner_headers = _headers(auth_headers)
    other_headers = _headers(plus_auth_headers)

    owner_start = await client.post(
        f"{QUIZ}/start",
        json={"skill_id": content_seed["skill_id"], "mode": "study"},
        headers=owner_headers,
    )
    assert owner_start.status_code == 200, owner_start.text
    event_id = str(uuid.uuid4())
    owner_payload = {
        "session_id": owner_start.json()["session_id"],
        "question_id": owner_start.json()["question"]["id"],
        "selected_index": 0,
        "response_time_ms": 500,
        "event_id": event_id,
    }
    accepted = await client.post(f"{QUIZ}/answer", json=owner_payload, headers=owner_headers)
    assert accepted.status_code == 200, accepted.text

    other_start = await client.post(
        f"{QUIZ}/start",
        json={"skill_id": content_seed["skill_id"], "mode": "study"},
        headers=other_headers,
    )
    assert other_start.status_code == 200, other_start.text
    other_payload = {
        "session_id": other_start.json()["session_id"],
        "question_id": other_start.json()["question"]["id"],
        "selected_index": 0,
        "response_time_ms": 500,
        "event_id": event_id,
    }
    before_xp = plus_user.total_xp

    rejected = await client.post(f"{QUIZ}/answer", json=other_payload, headers=other_headers)
    assert rejected.status_code == 409
    assert "correct_index" not in rejected.text
    assert "explanation" not in rejected.text

    other_session_id = uuid.UUID(other_payload["session_id"])
    other_session = await db_session.get(StudySession, other_session_id)
    other_response_count = await db_session.scalar(
        select(func.count(Response.id)).where(Response.session_id == other_session_id)
    )
    await db_session.refresh(plus_user)
    assert other_session is not None
    assert other_session.questions_answered == 0
    assert other_response_count == 0
    assert plus_user.total_xp == before_xp


@pytest.mark.asyncio
async def test_failure_after_answer_mutation_rolls_back_the_domain_transaction(
    db_session,
    user,
    auth_headers,
    content_seed,
    monkeypatch: pytest.MonkeyPatch,
):
    from app.models.session import Response, StudySession
    from app.models.user import UserSkillState

    await _mark_lesson_seen(db_session, user, content_seed["skill_id"])
    factory = async_sessionmaker(
        bind=db_session.bind,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    async def request_db():
        async with factory() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = request_db
    headers = _headers(auth_headers)
    try:
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        async with AsyncClient(transport=transport, base_url="http://test") as isolated_client:
            started = await isolated_client.post(
                f"{QUIZ}/start",
                json={"skill_id": content_seed["skill_id"], "mode": "study"},
                headers=headers,
            )
            assert started.status_code == 200, started.text
            session_id = uuid.UUID(started.json()["session_id"])
            question_id = started.json()["question"]["id"]
            event_id = str(uuid.uuid4())

            async with factory() as verify:
                session_before = await verify.get(StudySession, session_id)
                user_before = await verify.get(User, user.id)
                question_before = await verify.get(Question, question_id)
                state_before = await verify.scalar(
                    select(UserSkillState).where(
                        UserSkillState.user_id == user.id,
                        UserSkillState.skill_id == content_seed["skill_id"],
                    )
                )
                assert session_before is not None
                assert user_before is not None
                assert question_before is not None
                before_session = {
                    "questions_answered": session_before.questions_answered,
                    "correct_count": session_before.correct_count,
                    "xp_earned": session_before.xp_earned,
                    "current_question_id": session_before.current_question_id,
                    "current_question_snapshot": session_before.current_question_snapshot,
                }
                before_user = {
                    "total_xp": user_before.total_xp,
                    "level": user_before.level,
                    "current_streak": user_before.current_streak,
                    "max_streak": user_before.max_streak,
                    "streak_freeze_available": user_before.streak_freeze_available,
                    "last_active": user_before.last_active,
                }
                before_question = {
                    "elo_rating": question_before.elo_rating,
                    "elo_updates": question_before.elo_updates,
                }
                before_state = None if state_before is None else {
                    "attempts": state_before.attempts,
                    "correct_count": state_before.correct_count,
                    "unknown_count": state_before.unknown_count,
                    "practice_attempts": state_before.practice_attempts,
                    "p_known": state_before.p_known,
                    "elo_rating": state_before.elo_rating,
                    "fsrs_stability": state_before.fsrs_stability,
                    "fsrs_difficulty": state_before.fsrs_difficulty,
                    "fsrs_due": state_before.fsrs_due,
                }

            async def fail_after_mutation(*args, **kwargs):
                raise RuntimeError("synthetic post-mutation failure")

            monkeypatch.setattr(quiz_service, "apply_quiz_event", fail_after_mutation)
            failed = await isolated_client.post(
                f"{QUIZ}/answer",
                json={
                    "session_id": str(session_id),
                    "question_id": question_id,
                    "selected_index": 0,
                    "response_time_ms": 900,
                    "event_id": event_id,
                },
                headers=headers,
            )
            assert failed.status_code == 500

            async with factory() as verify:
                session_after = await verify.get(StudySession, session_id)
                user_after = await verify.get(User, user.id)
                question_after = await verify.get(Question, question_id)
                state_after = await verify.scalar(
                    select(UserSkillState).where(
                        UserSkillState.user_id == user.id,
                        UserSkillState.skill_id == content_seed["skill_id"],
                    )
                )
                response_count = await verify.scalar(
                    select(func.count(Response.id)).where(Response.session_id == session_id)
                )
                assert session_after is not None
                assert user_after is not None
                assert question_after is not None
                assert {
                    "questions_answered": session_after.questions_answered,
                    "correct_count": session_after.correct_count,
                    "xp_earned": session_after.xp_earned,
                    "current_question_id": session_after.current_question_id,
                    "current_question_snapshot": session_after.current_question_snapshot,
                } == before_session
                assert {
                    "total_xp": user_after.total_xp,
                    "level": user_after.level,
                    "current_streak": user_after.current_streak,
                    "max_streak": user_after.max_streak,
                    "streak_freeze_available": user_after.streak_freeze_available,
                    "last_active": user_after.last_active,
                } == before_user
                assert {
                    "elo_rating": question_after.elo_rating,
                    "elo_updates": question_after.elo_updates,
                } == before_question
                after_state = None if state_after is None else {
                    "attempts": state_after.attempts,
                    "correct_count": state_after.correct_count,
                    "unknown_count": state_after.unknown_count,
                    "practice_attempts": state_after.practice_attempts,
                    "p_known": state_after.p_known,
                    "elo_rating": state_after.elo_rating,
                    "fsrs_stability": state_after.fsrs_stability,
                    "fsrs_difficulty": state_after.fsrs_difficulty,
                    "fsrs_due": state_after.fsrs_due,
                }
                assert after_state == before_state
                assert response_count == 0
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override
