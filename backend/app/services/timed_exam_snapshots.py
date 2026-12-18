"""Immutable delivery snapshot for every timed exam backed by MockExamAttempt.

The snapshot is created before the attempt is flushed. It contains the public
payload and the private grading/evidence contract that was true at delivery.
Legacy attempts intentionally keep NULL and are never backfilled at submit time.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Domain, Module, Question, Skill, Track
from app.schemas.content import QuestionPublic

SNAPSHOT_VERSION = 1


async def build_attempt_snapshot(
    db: AsyncSession, track_id: str, question_ids: list[str]
) -> dict[str, Any]:
    questions = (
        await db.scalars(select(Question).where(Question.id.in_(question_ids)))
    ).all()
    by_id = {q.id: q for q in questions}
    missing = [qid for qid in question_ids if qid not in by_id]
    if missing:
        raise ValueError(f"cannot snapshot missing exam questions: {missing[:5]}")

    skill_ids = sorted({by_id[qid].skill_id for qid in question_ids})
    skills = (
        await db.scalars(select(Skill).where(Skill.id.in_(skill_ids)))
    ).all()
    skill_by_id = {s.id: s for s in skills}
    module_ids = sorted({s.module_id for s in skills})
    modules = (
        await db.scalars(select(Module).where(Module.id.in_(module_ids)))
    ).all() if module_ids else []
    module_by_id = {m.id: m for m in modules}
    # Freeze every domain in the track, including domains that received
    # zero questions in this particular draw; the report must preserve the
    # published blueprint's full denominator/coverage view.
    domains = (
        await db.scalars(
            select(Domain).where(Domain.track_id == track_id).order_by(Domain.order)
        )
    ).all()
    domain_by_id = {d.id: d for d in domains}
    track = await db.get(Track, track_id)

    frozen_questions: list[dict[str, Any]] = []
    for qid in question_ids:
        q = by_id[qid]
        skill = skill_by_id.get(q.skill_id)
        domain = domain_by_id.get(skill.domain_id) if skill and skill.domain_id else None
        frozen_questions.append({
            "snapshot_version": SNAPSHOT_VERSION,
            "id": q.id,
            "public": QuestionPublic.model_validate(q).model_dump(mode="json"),
            "grader": {
                "correct_index": q.correct_index,
                "correct_answer_es": q.correct_answer_es,
                "correct_answer_en": q.correct_answer_en,
                "interactive": q.interactive,
                "explanation_es": q.explanation_es,
                "explanation_en": q.explanation_en,
            },
            "evidence": {
                "skill_id": q.skill_id,
                "module_id": skill.module_id if skill else None,
                "module_order": module_by_id[skill.module_id].order if skill and skill.module_id in module_by_id else None,
                "module_name_es": module_by_id[skill.module_id].name_es if skill and skill.module_id in module_by_id else None,
                "module_name_en": module_by_id[skill.module_id].name_en if skill and skill.module_id in module_by_id else None,
                "track_id": track_id,
                "domain_id": skill.domain_id if skill else None,
                "expected_time_ms": q.expected_time_ms,
                "elo_rating": q.elo_rating,
                "elo_updates": q.elo_updates,
                "discrimination": q.discrimination,
                "guessing": q.guessing,
                "difficulty_tier": q.difficulty_tier,
                "content_version": q.content_version,
                "source": q.source,
            },
            "skill": {
                "id": skill.id,
                "name_es": skill.name_es,
                "name_en": skill.name_en,
            } if skill else None,
            "domain": {
                "id": domain.id,
                "name_es": domain.name_es,
                "name_en": domain.name_en,
                "weight_pct": domain.weight_pct,
            } if domain else None,
        })

    frozen_domains = []
    for domain in sorted(domains, key=lambda d: (d.order, d.id)):
        frozen_domains.append({
            "id": domain.id,
            "name_es": domain.name_es,
            "name_en": domain.name_en,
            "weight_pct": domain.weight_pct,
            "order": domain.order,
        })
    return {
        "version": SNAPSHOT_VERSION,
        "track": {
            "id": track.id,
            "cert_provider": track.cert_provider,
            "blueprint_version": track.blueprint_version,
        } if track else {"id": track_id},
        "domains": frozen_domains,
        "questions": frozen_questions,
    }



async def build_question_snapshot(db: AsyncSession, question_id: str) -> dict[str, Any]:
    """Build the same immutable item contract for a single quiz/CAT delivery."""
    question = await db.get(Question, question_id)
    if question is None:
        raise ValueError(f"cannot snapshot missing delivered question: {question_id}")
    skill = await db.get(Skill, question.skill_id)
    if skill is None:
        raise ValueError(f"cannot snapshot question with missing skill: {question_id}")
    module = await db.get(Module, skill.module_id)
    if module is None:
        raise ValueError(f"cannot snapshot question with missing module: {question_id}")
    attempt = await build_attempt_snapshot(db, module.track_id, [question_id])
    questions_snapshot = attempt.get("questions")
    if not isinstance(questions_snapshot, list) or not questions_snapshot or not isinstance(questions_snapshot[0], dict):
        raise ValueError(f"attempt snapshot has no question payload: {question_id}")
    return {str(key): value for key, value in questions_snapshot[0].items()}


def snapshot_questions(snapshot: dict[str, Any] | None) -> list[dict[str, Any]] | None:
    if not snapshot or snapshot.get("version") != SNAPSHOT_VERSION:
        return None
    questions = snapshot.get("questions")
    return questions if isinstance(questions, list) else None


def snapshot_by_id(
    snapshot: dict[str, Any] | None,
    expected_question_ids: list[str] | None = None,
) -> dict[str, dict[str, Any]] | None:
    questions = snapshot_questions(snapshot)
    if questions is None:
        return None
    try:
        by_id = {str(item["id"]): item for item in questions}
    except (KeyError, TypeError):
        return None
    # A partial/corrupt snapshot is not a valid historical contract. Fail
    # closed rather than silently treating missing items as wrong or eligible.
    if len(by_id) != len(questions):
        return None
    if expected_question_ids is not None and set(by_id) != set(expected_question_ids):
        return None
    return by_id
