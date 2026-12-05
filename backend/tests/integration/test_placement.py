"""Integration tests for /api/v1/placement endpoints.

C2: completing a placement upserts UserSkillState rows (p_known seeded, capped < 0.95).

Endpoints under test:
  POST /api/v1/placement/start            — PlacementStartResponse
  POST /api/v1/placement/answer           — PlacementAnswerResponse
  GET  /api/v1/placement/result           — PlacementResultResponse  (query: session_id)

The placement engine requires at least one question in the track's item pool.
`content_seed` provides exactly one question (q010101001 in track01), so:
  - /start succeeds and returns the single question
  - /answer marks the pool exhausted → finished=True
  - /result is only valid once at least one answer is recorded
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import func, select

from app.models.content import Question, Skill
from app.models.session import Response, StudySession
from app.models.user import UserSkillState
from app.services.placement import SEED_PRIOR
from app.services.engine.placement_replay import replay_placement_sequence, replay_placement_sitting, verify_cat_selection
from app.services.placement_audit import replay_placement_session

BASE = "/api/v1/placement"


# ── /start ─────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_start_ok(client, user, auth_headers, content_seed, db_session):
    resp = await client.post(
        f"{BASE}/start",
        json={"track_id": content_seed["track_id"]},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "session_id" in data
    assert data["track_id"] == content_seed["track_id"]
    assert data["questions_answered"] == 0
    # One question in pool → first question should be provided
    assert data["question"] is not None
    q = data["question"]
    assert q["id"] == content_seed["question_id"]
    assert "type" in q
    assert "difficulty_tier" in q
    # correct_index must NOT be present in QuestionPublic (client-facing payload)
    assert "correct_index" not in q
    pending_audit = await replay_placement_session(
        db_session, uuid.UUID(data["session_id"])
    )
    assert pending_audit["replay_status"] == "partial_verified"
    assert pending_audit["pending_selection"]["replay_status"] == "verified"


@pytest.mark.asyncio
async def test_start_401(client, content_seed):
    resp = await client.post(
        f"{BASE}/start",
        json={"track_id": content_seed["track_id"]},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_start_unknown_track_404(client, user, auth_headers):
    resp = await client.post(
        f"{BASE}/start",
        json={"track_id": "no-such-track"},
        headers=auth_headers,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_start_missing_track_id_422(client, user, auth_headers):
    """track_id is required — sending an empty body yields 422."""
    resp = await client.post(f"{BASE}/start", json={}, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_start_no_items_in_track(client, user, auth_headers, db_session):
    """A track with no questions raises 422 (no placement items configured)."""
    from app.models.content import Track

    empty_track = Track(
        id="track_empty",
        name_es="Vacío",
        name_en="Empty",
        order=99,
        icon="📭",
        color="#AAAAAA",
        total_questions=0,
    )
    db_session.add(empty_track)
    await db_session.commit()

    resp = await client.post(
        f"{BASE}/start",
        json={"track_id": "track_empty"},
        headers=auth_headers,
    )
    assert resp.status_code == 422


# ── /answer ────────────────────────────────────────────────────────────────────


async def _start_session(client, auth_headers, track_id: str) -> dict:
    """Helper: start placement and return the response dict."""
    resp = await client.post(
        f"{BASE}/start",
        json={"track_id": track_id},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    return resp.json()


@pytest.mark.asyncio
async def test_answer_ok(client, user, auth_headers, content_seed):
    """Answering the only question in the pool: engine exhausts items → finished=True."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    session_id = start["session_id"]
    question_id = start["question"]["id"]

    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": session_id,
            "question_id": question_id,
            "selected_index": 0,
            "response_time_ms": 1500,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["correct"], bool)
    assert "ability_estimate" in data
    assert "ability_se" in data
    assert data["questions_answered"] == 1
    # Pool exhausted after first answer → finished
    assert data["finished"] is True
    assert data["next_question"] is None


@pytest.mark.asyncio
async def test_answer_rejects_existing_question_outside_requested_track(
    client, user, auth_headers, db_session, content_seed
):
    from app.models.content import Module, Skill, Track

    start = await _start_session(client, auth_headers, content_seed["track_id"])
    other_track = Track(
        id="track_outside_placement",
        name_es="Otro",
        name_en="Other",
        order=98,
        icon="x",
        color="#000",
        total_questions=1,
    )
    other_module = Module(
        id="module_outside_placement",
        track_id=other_track.id,
        name_es="M",
        name_en="M",
        order=1,
        description_es="",
        description_en="",
    )
    other_skill = Skill(
        id="skill_outside_placement",
        module_id=other_module.id,
        name_es="S",
        name_en="S",
        order=1,
    )
    other_question = Question(
        id="question_outside_placement",
        skill_id=other_skill.id,
        type="mcq",
        question_es="¿Otra?",
        question_en="Another?",
        options_es=["A", "B"],
        options_en=["A", "B"],
        correct_index=0,
        explanation_es="",
        explanation_en="",
    )
    db_session.add_all([other_track, other_module, other_skill, other_question])
    await db_session.commit()

    response = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": other_question.id,
            "selected_index": 0,
            "response_time_ms": 1000,
        },
        headers=auth_headers,
    )
    assert response.status_code == 409
    assert await db_session.scalar(
        select(Response).where(Response.session_id == uuid.UUID(start["session_id"]))
    ) is None


@pytest.mark.asyncio
async def test_answer_cannot_be_replayed_after_consumption(client, user, auth_headers, db_session, content_seed):
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    payload = {
        "session_id": start["session_id"],
        "question_id": start["question"]["id"],
        "selected_index": 0,
        "response_time_ms": 1000,
    }
    first = await client.post(f"{BASE}/answer", json=payload, headers=auth_headers)
    assert first.status_code == 200
    second = await client.post(f"{BASE}/answer", json=payload, headers=auth_headers)
    assert second.status_code == 409
    count = await db_session.scalar(
        select(func.count()).select_from(Response).where(
            Response.session_id == uuid.UUID(start["session_id"])
        )
    )
    assert count == 1


@pytest.mark.asyncio
async def test_answer_correct_flag(client, user, auth_headers, content_seed):
    """correct_index=0 in conftest seed; selecting index 0 should mark correct=True."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 0,   # correct_index is 0
            "response_time_ms": 2000,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["correct"] is True


@pytest.mark.asyncio
async def test_answer_wrong_selection(client, user, auth_headers, content_seed):
    """Wrong index → correct=False."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 2,   # incorrect
            "response_time_ms": 3000,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["correct"] is False


@pytest.mark.asyncio
async def test_answer_401(client, content_seed):
    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": str(uuid.uuid4()),
            "question_id": content_seed["question_id"],
            "selected_index": 0,
            "response_time_ms": 1000,
        },
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_answer_invalid_session_404(client, user, auth_headers, content_seed):
    """Non-existent session_id → 404."""
    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": str(uuid.uuid4()),
            "question_id": content_seed["question_id"],
            "selected_index": 0,
            "response_time_ms": 1000,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_answer_missing_fields_422(client, user, auth_headers):
    """Empty body → 422 (session_id, question_id, response_time_ms all required)."""
    resp = await client.post(f"{BASE}/answer", json={}, headers=auth_headers)
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_answer_negative_time_422(client, user, auth_headers, content_seed):
    """response_time_ms has ge=0 constraint — negative value → 422."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    resp = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 0,
            "response_time_ms": -1,
        },
        headers=auth_headers,
    )
    assert resp.status_code == 422


# ── /result ────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_result_no_answers_400(client, user, auth_headers, content_seed):
    """Session started but no answer recorded → 400 (no track derivable)."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    session_id = start["session_id"]

    resp = await client.get(
        f"{BASE}/result",
        params={"session_id": session_id},
        headers=auth_headers,
    )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_result_ok_after_answer(client, user, auth_headers, content_seed):
    """After answering, /result returns a full PlacementResultResponse."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    session_id = start["session_id"]
    question_id = start["question"]["id"]

    await client.post(
        f"{BASE}/answer",
        json={
            "session_id": session_id,
            "question_id": question_id,
            "selected_index": 0,
            "response_time_ms": 1000,
        },
        headers=auth_headers,
    )

    resp = await client.get(
        f"{BASE}/result",
        params={"session_id": session_id},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["session_id"] == session_id
    assert data["track_id"] == content_seed["track_id"]
    assert "ability_estimate" in data
    assert "ability_se" in data
    assert data["total_questions"] == 1
    assert data["correct"] in (0, 1)
    assert "accuracy" in data
    assert "reliability" in data
    assert isinstance(data["skill_mastery"], dict)
    assert isinstance(data["module_recommendations"], list)


@pytest.mark.asyncio
async def test_result_401(client, content_seed):
    resp = await client.get(
        f"{BASE}/result",
        params={"session_id": str(uuid.uuid4())},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_result_invalid_session_404(client, user, auth_headers):
    """Non-existent session_id → 404."""
    resp = await client.get(
        f"{BASE}/result",
        params={"session_id": str(uuid.uuid4())},
        headers=auth_headers,
    )
    assert resp.status_code == 404


# ── C2: placement seeds UserSkillState ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_placement_seeds_user_skill_state_on_finish(
    client, user, auth_headers, db_session, content_seed
):
    """C2: finishing a placement upserts UserSkillState for the tested skill.

    The seed has one question for skill sk010101.  Answering correctly (index=0)
    gives accuracy=1.0; p_known must be capped at < 0.95.
    """
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    question = await db_session.get(Question, start["question"]["id"])
    assert question is not None
    # The delivery snapshot freezes version 1; an edit after delivery must not
    # rewrite the historical version used by this placement response.
    question.content_version = 7
    await db_session.flush()

    await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 0,  # correct
            "response_time_ms": 1000,
        },
        headers=auth_headers,
    )

    recorded = await db_session.scalar(
        select(Response).where(Response.session_id == uuid.UUID(start["session_id"]))
    )
    assert recorded is not None
    assert recorded.question_version == 1

    state = await db_session.scalar(
        select(UserSkillState).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id == content_seed["skill_id"],
        )
    )
    assert state is not None, "UserSkillState row must exist after placement completes"
    assert 0.0 < state.p_known < 0.95, f"p_known={state.p_known} must be in (0, 0.95)"
    assert state.attempts == 1
    assert state.correct_count == 1


@pytest.mark.asyncio
async def test_placement_p_known_capped_on_perfect_score(
    client, user, auth_headers, db_session, content_seed
):
    """C2 invariant: even 100 % accuracy → p_known < 0.95 (skill stays in practice)."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 0,
            "response_time_ms": 500,
        },
        headers=auth_headers,
    )

    state = await db_session.scalar(
        select(UserSkillState).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id == content_seed["skill_id"],
        )
    )
    assert state is not None
    assert state.p_known < 0.95, "p_known must be capped below 0.95 (C2 invariant)"


@pytest.mark.asyncio
async def test_placement_wrong_answer_seeds_low_p_known(
    client, user, auth_headers, db_session, content_seed
):
    """C2 + 43.3 (D4): a wrong answer seeds p_known below the prior, shrunk
    toward it — 0/1 is not proof of zero (before: p_known = 0.0)."""
    start = await _start_session(client, auth_headers, content_seed["track_id"])
    await client.post(
        f"{BASE}/answer",
        json={
            "session_id": start["session_id"],
            "question_id": start["question"]["id"],
            "selected_index": 2,  # wrong (correct_index=0)
            "response_time_ms": 800,
        },
        headers=auth_headers,
    )

    state = await db_session.scalar(
        select(UserSkillState).where(
            UserSkillState.user_id == user.id,
            UserSkillState.skill_id == content_seed["skill_id"],
        )
    )
    assert state is not None
    assert 0.0 < state.p_known < SEED_PRIOR
    assert state.attempts == 1
    assert state.correct_count == 0


@pytest.mark.asyncio
async def test_placement_grades_and_replays_from_delivered_snapshot_after_content_edit(
    client, user, auth_headers, content_seed, db_session,
):
    db_session.add(Skill(
        id="sk010102", module_id=content_seed["module_id"],
        name_es="Otra skill", name_en="Other skill", order=2,
    ))
    await db_session.commit()
    started = await client.post(
        f"{BASE}/start",
        json={"track_id": content_seed["track_id"]},
        headers=auth_headers,
    )
    assert started.status_code == 200, started.text
    session_id = started.json()["session_id"]
    question_id = started.json()["question"]["id"]
    session = await db_session.get(StudySession, uuid.UUID(session_id))
    question = await db_session.get(Question, question_id)
    assert session is not None and session.current_question_snapshot is not None
    assert question is not None
    snapshot = session.current_question_snapshot
    original_skill = snapshot["evidence"]["skill_id"]
    original_key = snapshot["grader"]["correct_index"]

    question.correct_index = (original_key + 1) % len(snapshot["public"]["options_es"])
    question.skill_id = "sk010102"
    question.question_en = "Edited after placement delivery"
    await db_session.flush()

    answered = await client.post(
        f"{BASE}/answer",
        json={
            "session_id": session_id,
            "question_id": question_id,
            "selected_index": original_key,
            "response_time_ms": 1500,
        },
        headers=auth_headers,
    )
    assert answered.status_code == 200, answered.text
    assert answered.json()["correct"] is True
    assert answered.json()["finished"] is True

    [event] = (await db_session.execute(
        select(Response).where(Response.session_id == uuid.UUID(session_id))
    )).scalars().all()
    assert event.question_snapshot["evidence"]["skill_id"] == original_skill
    assert event.question_snapshot["grader"]["correct_index"] == original_key
    placement_event = event.result_snapshot["placement_replay"]
    selection_replay = verify_cat_selection(event.question_snapshot["placement"]["selection"])
    assert selection_replay["replay_status"] == "verified"
    sitting_replay = replay_placement_sitting([{
        "selection": event.question_snapshot["placement"]["selection"],
        "posterior": placement_event,
    }])
    assert sitting_replay["replay_status"] == "verified"
    persisted_replay = await replay_placement_session(db_session, uuid.UUID(session_id))
    assert persisted_replay["replay_status"] == "verified"

    result = await client.get(f"{BASE}/result?session_id={session_id}", headers=auth_headers)
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["snapshot_status"] == "frozen_v1"
    assert body["evidence_eligible"] is True
    assert original_skill in body["skill_mastery"]

    events = (await db_session.scalars(
        select(Response).where(Response.session_id == uuid.UUID(session_id))
        .order_by(Response.selection_policy, Response.created_at, Response.id)
    )).all()
    assert len(events) == 1
    assert events[0].selection_policy == "placement:v1:step:001"
    assert events[0].result_snapshot is not None
    replay = replay_placement_sequence([placement_event])
    assert replay["replay_status"] == "verified"
    assert replay["passed_checks"] == replay["total_checks"]
