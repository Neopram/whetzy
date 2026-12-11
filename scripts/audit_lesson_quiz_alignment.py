#!/usr/bin/env python3
"""Flags lessons whose own quiz tests a named service their body never covers.

Found by hand in track08 (37.1, 2026-09-28): l080102 taught "five pillars" of
the Well-Architected Framework while its own skill's questions (q080102001,
q080102002) already tested six, including Sustainability. Same pattern in
l080307 (Bedrock tested, never mentioned) and l080203 (IAM Identity Center and
Organizations SCPs tested, never mentioned) - a student reads one thing and
the quiz for that exact skill asks about another. That is a content bug, not
a style nit: lesson and question bank must teach the same material.

Heuristic: for every question whose own question_es/question_en text asks
"qué es/son X" or "what is/are X" about a named AWS/Amazon/Azure/GCP service,
check whether that service's name appears anywhere in the body_es/body_en of
the lesson sharing that question's skill_id. Findings are editorial prompts,
not automatic failures or evidence of pedagogical quality.

This is a heuristic, not a guard: it has false positives (a service named only
in a wrong-answer option, or covered under a different name/abbreviation the
regex doesn't catch) and it only catches direct "what is X" questions, not
every kind of gap. Read each flagged pair before deciding it's a real defect.

Usage:
    python scripts/audit_lesson_quiz_alignment.py             # every track
    python scripts/audit_lesson_quiz_alignment.py track08     # one exact track
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
LESSONS = ROOT / "content" / "lessons"
QUESTIONS = ROOT / "content" / "questions"

SERVICE_PATTERN = re.compile(
    r"\b(?:AWS|Amazon|Azure|Google Cloud|GCP) [A-Z][a-zA-Z0-9]+(?: [A-Z][a-zA-Z0-9]+){0,3}"
)
ASK_PATTERN = re.compile(r"(qué es|qué son|what is|what are)", re.IGNORECASE)
TRACK_COMPONENT_PATTERN = re.compile(r"^(track\d+)(?:[_-].*)?$", re.IGNORECASE)
IGNORE_TERMS = {"cloud practitioner", "certified"}


def load_json(path: Path) -> object:
    """Load a content file or raise a path-qualified error.

    Silent parse failures made the previous audit report a clean zero even when
    a lesson or question file could not be inspected.
    """
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path}: could not read valid UTF-8 JSON: {exc}") from exc


def iter_questions(data: object):
    """Yield only question objects from either supported bank shape."""
    if isinstance(data, list):
        yield from (item for item in data if isinstance(item, dict))
    elif isinstance(data, dict):
        questions = data.get("questions", [])
        if isinstance(questions, list):
            yield from (item for item in questions if isinstance(item, dict))


def lesson_rows(data: object):
    """Support a single lesson object, a list, or a {lessons: [...]} wrapper."""
    if isinstance(data, list):
        yield from (item for item in data if isinstance(item, dict))
    elif isinstance(data, dict):
        rows = data.get("lessons")
        if isinstance(rows, list):
            yield from (item for item in rows if isinstance(item, dict))
        else:
            yield data


def matches_track_filter(path: Path, track_filter: str | None) -> bool:
    """Match a track folder exactly; track03 must not include track30."""
    if not track_filter:
        return True
    requested = track_filter.lower()
    for part in path.parts:
        match = TRACK_COMPONENT_PATTERN.match(part)
        if match and match.group(1).lower() == requested:
            return True
    return False


def safe_text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def service_is_covered(service: str, lesson_text: str) -> bool:
    """Allow common trailing 'Service/Servicio' variants without hiding core gaps."""
    normalized = lesson_text.casefold()
    target = service.casefold()
    if target in normalized:
        return True
    core = re.sub(r"\s+(Service|Servicio)$", "", service, flags=re.IGNORECASE)
    return bool(core) and core.casefold() in normalized


def find_service_gaps(
    lessons_by_skill: dict[str, dict[str, Any]],
    questions_by_skill: dict[str, list[dict[str, Any]]],
) -> list[tuple[str, str, str, str]]:
    """Return heuristic lesson/quiz gaps; findings require human review."""
    findings: list[tuple[str, str, str, str]] = []
    for skill_id, questions in questions_by_skill.items():
        lesson = lessons_by_skill.get(skill_id)
        if lesson is None:
            continue
        lesson_text = (
            safe_text(lesson.get("body_es"))
            + " "
            + safe_text(lesson.get("body_en"))
        ).casefold()
        for question in questions:
            qtext = safe_text(question.get("question_es")) + " " + safe_text(question.get("question_en"))
            if not ASK_PATTERN.search(qtext):
                continue
            for service in set(SERVICE_PATTERN.findall(qtext)):
                if service.casefold() in IGNORE_TERMS:
                    continue
                if not service_is_covered(service, lesson_text):
                    lesson_id = safe_text(lesson.get("id")) or "<lesson-without-id>"
                    question_id = safe_text(question.get("id")) or "<question-without-id>"
                    findings.append((lesson_id, skill_id, question_id, service))
    return sorted(set(findings))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "track",
        nargs="?",
        help="optional exact track id, for example track08 (not a substring filter)",
    )
    args = parser.parse_args(argv)
    track_filter = args.track.lower() if args.track else None
    if track_filter and not re.fullmatch(r"track\d{2}", track_filter):
        parser.error("track must be an exact id such as track08")

    errors: list[str] = []
    lesson_files = sorted(LESSONS.glob("*/*.json"))
    question_files = sorted(QUESTIONS.glob("*/*.json"))
    if not lesson_files:
        errors.append(f"No lesson JSON files found under {LESSONS}")
    if not question_files:
        errors.append(f"No question JSON files found under {QUESTIONS}")

    lessons_by_skill: dict[str, dict[str, Any]] = {}
    for path in lesson_files:
        if not matches_track_filter(path, track_filter):
            continue
        try:
            payload = load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        for lesson in lesson_rows(payload):
            skill_id = lesson.get("skill_id")
            if not isinstance(skill_id, str) or not skill_id:
                errors.append(f"{path}: lesson is missing a non-empty skill_id")
                continue
            if skill_id in lessons_by_skill:
                errors.append(
                    f"{path}: duplicate lesson mapping for {skill_id}; "
                    "the audit cannot choose one lesson silently"
                )
                continue
            lessons_by_skill[skill_id] = lesson

    questions_by_skill: dict[str, list[dict[str, Any]]] = {}
    for path in question_files:
        if not matches_track_filter(path, track_filter):
            continue
        try:
            payload = load_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if isinstance(payload, dict) and not isinstance(payload.get("questions"), list):
            errors.append(f"{path}: question bank must contain a 'questions' list")
            continue
        if not isinstance(payload, (dict, list)):
            errors.append(f"{path}: question bank must be an object or list")
            continue
        for question in iter_questions(payload):
            skill_id = question.get("skill_id")
            if not isinstance(skill_id, str) or not skill_id:
                errors.append(f"{path}: question is missing a non-empty skill_id")
                continue
            questions_by_skill.setdefault(skill_id, []).append(question)

    findings = find_service_gaps(lessons_by_skill, questions_by_skill)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    for lesson_id, skill_id, question_id, service in findings:
        print(f"{lesson_id} ({skill_id}) {question_id}: possibly missing '{service}'")
    print(
        f"\n{len(findings)} flagged instance(s) across "
        f"{len(lessons_by_skill)} lesson(s) checked."
    )
    if errors:
        print(f"{len(errors)} structural/read errors; audit is incomplete.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
