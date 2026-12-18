"""Authenticated timed-exam resume and progress persistence contracts (QA-16-005).

All fixtures are synthetic. These tests are authored for the final acceptance
run and are deliberately NOT executed during deferred construction.
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Domain, Module, Question, Skill, Track
from app.models.user import User

BASE = "/api/v1/exams"


@pytest_asyncio.fixture
async def resumable_exam_tracks(db_session: AsyncSession) -> dict[str, str]:
    cert = Track(
        id="resume_cert",
        name_es="Certificación de recuperación",
        name_en="Resume certification",
        order=901,
        is_certification=True,
        cert_provider="Synthetic",
        exam_question_count=20,
        exam_duration_minutes=30,
    )
    db_session.add(cert)
    for index, weight in enumerate((24.0, 30.0, 34.0, 12.0), start=1):
        domain = Domain(
            id=f"resume_domain_{index}",
            track_id=cert.id,
            name_es=f"Dominio {index}",
            name_en=f"Domain {index}",
            weight_pct=weight,
            order=index,
        )
        module = Module(
            id=f"resume_cert_module_{index}",
            track_id=cert.id,
            name_es=f"Módulo {index}",
            name_en=f"Module {index}",
            order=index,
        )
        skill = Skill(
            id=f"resume_cert_skill_{index}",
            module_id=module.id,
            domain_id=domain.id,
            name_es=f"Skill {index}",
            name_en=f"Skill {index}",
            order=1,
        )
        db_session.add_all([domain, module, skill])
        for n in range(12):
            db_session.add(
                Question(
                    id=f"resume_cert_q_{index}_{n}",
                    skill_id=skill.id,
                    type="mcq",
                    difficulty_tier="medium",
                    question_es=f"Pregunta {index}-{n}",
                    question_en=f"Question {index}-{n}",
                    options_es=["a", "b", "c", "d"],
                    options_en=["a", "b", "c", "d"],
                    correct_index=n % 4,
                    explanation_es="explicación sintética",
                    explanation_en="synthetic explanation",
                    expected_time_ms=20000,
                    source="synthetic QA-16-005 fixture",
                )
            )

    track = Track(
        id="resume_track",
        name_es="Ruta de recuperación",
        name_en="Resume track",
        order=902,
        is_certification=False,
    )
    db_session.add(track)
    skill_counter = 0
    for module_index, skill_count in enumerate((4, 3, 3), start=1):
        module = Module(
            id=f"resume_track_module_{module_index}",
            track_id=track.id,
            name_es=f"Módulo de ruta {module_index}",
            name_en=f"Track module {module_index}",
            order=module_index,
            min_mastery_to_unlock=0.7,
        )
        db_session.add(module)
        for skill_index in range(skill_count):
            skill_counter += 1
            skill = Skill(
                id=f"resume_track_skill_{skill_counter}",
                module_id=module.id,
                name_es=f"Skill ruta {skill_counter}",
                name_en=f"Track skill {skill_counter}",
                order=skill_index + 1,
            )
            db_session.add(skill)
            for n in range(15):
                db_session.add(
                    Question(
                        id=f"resume_track_q_{skill_counter}_{n}",
                        skill_id=skill.id,
                        type="mcq",
                        difficulty_tier="medium",
                        question_es=f"Pregunta ruta {skill_counter}-{n}",
                        question_en=f"Track question {skill_counter}-{n}",
                        options_es=["a", "b", "c", "d"],
                        options_en=["a", "b", "c", "d"],
                        correct_index=n % 4,
                        explanation_es="explicación sintética",
                        explanation_en="synthetic explanation",
                        expected_time_ms=20000,
                        source="synthetic QA-16-005 fixture",
                    )
                )
    await db_session.flush()
    return {"cert_track_id": cert.id, "track_id": track.id}


@pytest.mark.asyncio
async def test_mock_attempt_resumes_same_snapshot_deadline_answers_and_position(
    client: AsyncClient,
    auth_headers: dict[str, str],
    resumable_exam_tracks: dict[str, str],
) -> None:
    started = await client.post(
        f"{BASE}/mock/start",
        json={"track_id": resumable_exam_tracks["cert_track_id"]},
        headers=auth_headers,
    )
    assert started.status_code == 201, started.text
    original = started.json()
    question_ids = [question["id"] for question in original["questions"]]
    answers = {question_ids[0]: 2, question_ids[3]: 1}

    saved = await client.put(
        f"{BASE}/attempts/{original['attempt_id']}/progress",
        json={"answers": answers, "current_index": 3, "expected_version": 0},
        headers=auth_headers,
    )
    assert saved.status_code == 200, saved.text
    assert saved.json() == {
        "answers": answers,
        "current_index": 3,
        "progress_version": 1,
    }

    resumed = await client.get(
        f"{BASE}/mock/active?track_id={resumable_exam_tracks['cert_track_id']}&kind=certification",
        headers=auth_headers,
    )
    assert resumed.status_code == 200, resumed.text
    recovered = resumed.json()
    assert recovered["attempt_id"] == original["attempt_id"]
    assert recovered["started_at"] == original["started_at"]
    assert recovered["expires_at"] == original["expires_at"]
    assert [question["id"] for question in recovered["questions"]] == question_ids
    assert recovered["saved_answers"] == answers
    assert recovered["current_index"] == 3
    assert recovered["progress_version"] == 1


@pytest.mark.asyncio
async def test_track_final_attempt_resumes_with_persisted_progress(
    client: AsyncClient,
    auth_headers: dict[str, str],
    resumable_exam_tracks: dict[str, str],
) -> None:
    started = await client.post(
        f"{BASE}/track/{resumable_exam_tracks['track_id']}/start",
        headers=auth_headers,
    )
    assert started.status_code == 201, started.text
    original = started.json()
    question_ids = [question["id"] for question in original["questions"]]
    answers = {question_ids[1]: 3, question_ids[5]: 0}

    saved = await client.put(
        f"{BASE}/attempts/{original['attempt_id']}/progress",
        json={"answers": answers, "current_index": 5, "expected_version": 0},
        headers=auth_headers,
    )
    assert saved.status_code == 200, saved.text

    resumed = await client.get(
        f"{BASE}/track/active?track_id={resumable_exam_tracks['track_id']}&kind=track_final",
        headers=auth_headers,
    )
    assert resumed.status_code == 200, resumed.text
    recovered = resumed.json()
    assert recovered["attempt_id"] == original["attempt_id"]
    assert recovered["expires_at"] == original["expires_at"]
    assert [question["id"] for question in recovered["questions"]] == question_ids
    assert recovered["saved_answers"] == answers
    assert recovered["current_index"] == 5
    assert recovered["progress_version"] == 1


@pytest.mark.asyncio
async def test_module_test_out_resumes_by_module_without_client_supplied_track_id(
    client: AsyncClient,
    auth_headers: dict[str, str],
    resumable_exam_tracks: dict[str, str],
) -> None:
    module_id = "resume_track_module_1"
    started = await client.post(f"{BASE}/module/{module_id}/test-out/start", headers=auth_headers)
    assert started.status_code == 201, started.text
    original = started.json()
    question_id = original["questions"][0]["id"]

    saved = await client.put(
        f"{BASE}/attempts/{original['attempt_id']}/progress",
        json={"answers": {question_id: 2}, "current_index": 4, "expected_version": 0},
        headers=auth_headers,
    )
    assert saved.status_code == 200, saved.text

    resumed = await client.get(
        f"{BASE}/track/active?kind=test_out&module_id={module_id}",
        headers=auth_headers,
    )
    assert resumed.status_code == 200, resumed.text
    recovered = resumed.json()
    assert recovered["attempt_id"] == original["attempt_id"]
    assert recovered["track_id"] == resumable_exam_tracks["track_id"]
    assert recovered["module_id"] == module_id
    assert recovered["kind"] == "test_out"
    assert recovered["expires_at"] == original["expires_at"]
    assert recovered["saved_answers"] == {question_id: 2}
    assert recovered["current_index"] == 4


@pytest.mark.asyncio
async def test_progress_is_owner_scoped_and_rejects_stale_versions(
    client: AsyncClient,
    auth_headers: dict[str, str],
    db_session: AsyncSession,
    resumable_exam_tracks: dict[str, str],
) -> None:
    started = await client.post(
        f"{BASE}/mock/start",
        json={"track_id": resumable_exam_tracks["cert_track_id"]},
        headers=auth_headers,
    )
    attempt_id = started.json()["attempt_id"]
    question_id = started.json()["questions"][0]["id"]
    saved = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {question_id: 1}, "current_index": 0, "expected_version": 0},
        headers=auth_headers,
    )
    assert saved.status_code == 200

    stale = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {}, "current_index": 1, "expected_version": 0},
        headers=auth_headers,
    )
    assert stale.status_code == 409

    stranger = User(
        id=uuid.uuid4(),
        username="resume_stranger",
        email="resume-stranger@example.test",
        hashed_password="synthetic",
        display_name="Resume Stranger",
    )
    db_session.add(stranger)
    await db_session.flush()
    from app.core.security import create_access_token

    stranger_headers = {"Authorization": f"Bearer {create_access_token(stranger.id)}"}
    forbidden_read = await client.get(
        f"{BASE}/mock/active?track_id={resumable_exam_tracks['cert_track_id']}&kind=certification",
        headers=stranger_headers,
    )
    forbidden_write = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {}, "current_index": 0, "expected_version": 1},
        headers=stranger_headers,
    )
    assert forbidden_read.status_code == 404
    assert forbidden_write.status_code == 404

    owner_resume = await client.get(
        f"{BASE}/mock/active?track_id={resumable_exam_tracks['cert_track_id']}&kind=certification",
        headers=auth_headers,
    )
    assert owner_resume.json()["saved_answers"] == {question_id: 1}
    assert owner_resume.json()["progress_version"] == 1


@pytest.mark.asyncio
async def test_progress_rejects_unserved_question_and_out_of_range_position(
    client: AsyncClient,
    auth_headers: dict[str, str],
    resumable_exam_tracks: dict[str, str],
) -> None:
    started = await client.post(
        f"{BASE}/mock/start",
        json={"track_id": resumable_exam_tracks["cert_track_id"]},
        headers=auth_headers,
    )
    attempt_id = started.json()["attempt_id"]
    invalid_question = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {"not-delivered": 0}, "current_index": 0, "expected_version": 0},
        headers=auth_headers,
    )
    invalid_position = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {}, "current_index": 20, "expected_version": 0},
        headers=auth_headers,
    )
    invalid_negative_answer = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {started["questions"][0]["id"]: -1}, "current_index": 0, "expected_version": 0},
        headers=auth_headers,
    )
    invalid_boolean_answer = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {started["questions"][0]["id"]: True}, "current_index": 0, "expected_version": 0},
        headers=auth_headers,
    )
    assert invalid_question.status_code == 422
    assert invalid_position.status_code == 422
    assert invalid_negative_answer.status_code == 422
    assert invalid_boolean_answer.status_code == 422

    unchanged = await client.get(
        f"{BASE}/mock/active?track_id={resumable_exam_tracks['cert_track_id']}&kind=certification",
        headers=auth_headers,
    )
    assert unchanged.json()["saved_answers"] == {}
    assert unchanged.json()["progress_version"] == 0


@pytest.mark.asyncio
async def test_submitted_attempt_cannot_be_resumed_or_have_progress_rewritten(
    client: AsyncClient,
    auth_headers: dict[str, str],
    resumable_exam_tracks: dict[str, str],
) -> None:
    started = await client.post(
        f"{BASE}/mock/start",
        json={"track_id": resumable_exam_tracks["cert_track_id"]},
        headers=auth_headers,
    )
    attempt_id = started.json()["attempt_id"]
    submitted = await client.post(
        f"{BASE}/mock/{attempt_id}/submit",
        json={"answers": []},
        headers=auth_headers,
    )
    assert submitted.status_code == 200

    resume = await client.get(
        f"{BASE}/mock/active?track_id={resumable_exam_tracks['cert_track_id']}&kind=certification",
        headers=auth_headers,
    )
    rewrite = await client.put(
        f"{BASE}/attempts/{attempt_id}/progress",
        json={"answers": {}, "current_index": 0, "expected_version": 0},
        headers=auth_headers,
    )
    assert resume.status_code == 404
    assert rewrite.status_code == 409
