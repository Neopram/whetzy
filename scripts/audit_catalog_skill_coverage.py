#!/usr/bin/env python3
"""Read-only, per-skill catalog audit.

Separates curriculum declarations, question coverage, bilingual lessons and
track-level and skill-level glossary inventory. Legacy terms may omit skill_id;
strict mapping can be required once all tracks have been migrated.

Usage:
    python scripts/audit_catalog_skill_coverage.py
    python scripts/audit_catalog_skill_coverage.py --json
    python scripts/audit_catalog_skill_coverage.py --check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
TRACK_RE = re.compile(r"(track\d+)", re.I)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: invalid JSON: {exc}") from exc


def rows(payload: Any, key: str) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        value = payload.get(key, [])
        return value if isinstance(value, list) else []
    return []


def curriculum() -> tuple[dict[str, str], dict[str, dict[str, Any]], list[str]]:
    payload = read_json(CONTENT / "curriculum" / "tracks.json")
    tracks = payload.get("tracks", []) if isinstance(payload, dict) else payload
    owner: dict[str, str] = {}
    skill_meta: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    track_ids: set[str] = set()
    for track in tracks:
        tid = track.get("id", track.get("track_id"))
        if not tid:
            errors.append("Curriculum track without id")
            continue
        if tid in track_ids:
            errors.append(f"Duplicate track id: {tid}")
        track_ids.add(tid)
        for module in track.get("modules", []):
            for skill in module.get("skills", []):
                sid = skill.get("id") if isinstance(skill, dict) else skill
                if not isinstance(sid, str) or not sid:
                    errors.append(f"{tid}: invalid skill entry {sid!r}")
                    continue
                if sid in owner:
                    errors.append(f"Duplicate skill id: {sid} ({owner[sid]} and {tid})")
                owner[sid] = tid
                skill_meta[sid] = {"track_id": tid, "name": skill.get("name", "") if isinstance(skill, dict) else ""}
    return owner, skill_meta, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    parser.add_argument("--check", action="store_true", help="exit non-zero on structural errors")
    parser.add_argument(
        "--require-skill-glossary",
        action="store_true",
        help="treat unmapped glossary terms and skills without terms as errors",
    )
    args = parser.parse_args()

    owner, skill_meta, errors = curriculum()
    question_counts: Counter[str] = Counter()
    bilingual_question_counts: Counter[str] = Counter()
    question_ids: Counter[str] = Counter()
    question_files = sorted((CONTENT / "questions").rglob("*.json"))
    total_questions = 0

    for path in question_files:
        match = TRACK_RE.search(path.as_posix())
        try:
            payload = read_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        for question in rows(payload, "questions"):
            total_questions += 1
            qid = question.get("id")
            if isinstance(qid, str) and qid:
                question_ids[qid] += 1
            sid = question.get("skill_id")
            if not isinstance(sid, str) or not sid:
                errors.append(f"{path.relative_to(ROOT)}: question {qid or '<no id>'} without skill_id")
                continue
            if sid not in owner:
                errors.append(f"{path.relative_to(ROOT)}: question {qid or '<no id>'} references unknown skill {sid}")
                continue
            question_counts[sid] += 1
            bilingual = all(isinstance(question.get(k), str) and question[k].strip() for k in
                            ("question_es", "question_en", "explanation_es", "explanation_en"))
            if bilingual and isinstance(qid, str) and qid:
                bilingual_question_counts[sid] += 1
            else:
                errors.append(f"{path.relative_to(ROOT)}: question {qid or '<no id>'} lacks bilingual question/explanation")

    for qid, count in question_ids.items():
        if count > 1:
            errors.append(f"Duplicate question id: {qid} ({count} occurrences)")

    lesson_counts: Counter[str] = Counter()
    lesson_ids: Counter[str] = Counter()
    lesson_files = sorted((CONTENT / "lessons").rglob("*.json"))
    total_lessons = 0
    for path in lesson_files:
        try:
            lesson = read_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        total_lessons += 1
        lid, sid = lesson.get("id"), lesson.get("skill_id")
        if isinstance(lid, str) and lid:
            lesson_ids[lid] += 1
        if not isinstance(sid, str) or not sid:
            errors.append(f"{path.relative_to(ROOT)}: lesson without skill_id")
            continue
        if sid not in owner:
            errors.append(f"{path.relative_to(ROOT)}: lesson references unknown skill {sid}")
            continue
        lesson_counts[sid] += 1
        if not all(isinstance(lesson.get(k), str) and lesson[k].strip() for k in
                   ("title_es", "title_en", "body_es", "body_en")):
            errors.append(f"{path.relative_to(ROOT)}: lesson {lid or '<no id>'} lacks bilingual title/body")

    for lid, count in lesson_ids.items():
        if count > 1:
            errors.append(f"Duplicate lesson id: {lid} ({count} occurrences)")

    glossary_by_track: dict[str, int] = {}
    glossary_ids: Counter[str] = Counter()
    glossary_by_skill: Counter[str] = Counter()
    glossary_without_skill_id = 0
    glossary_total = 0
    for path in sorted((CONTENT / "glossary").rglob("*.json")):
        try:
            payload = read_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        terms = rows(payload, "terms") or rows(payload, "entries")
        match = TRACK_RE.search(path.stem)
        tid = match.group(1).lower() if match else payload.get("track_id") if isinstance(payload, dict) else None
        if tid:
            glossary_by_track[tid] = glossary_by_track.get(tid, 0) + len(terms)
        for term in terms:
            glossary_total += 1
            gid = term.get("id")
            if isinstance(gid, str) and gid:
                glossary_ids[gid] += 1
            sid = term.get("skill_id")
            if not isinstance(sid, str) or not sid:
                glossary_without_skill_id += 1
            elif sid not in owner:
                errors.append(f"{path.relative_to(ROOT)}: glossary term {gid or '<no id>'} references unknown skill {sid}")
            elif tid and owner[sid] != tid:
                errors.append(
                    f"{path.relative_to(ROOT)}: glossary term {gid or '<no id>'} "
                    f"belongs to {tid} but references skill {sid} in {owner[sid]}"
                )
            else:
                glossary_by_skill[sid] += 1
    for gid, count in glossary_ids.items():
        if count > 1:
            errors.append(f"Duplicate glossary id: {gid} ({count} occurrences)")

    skills_missing_glossary = sorted(sid for sid in owner if glossary_by_skill[sid] == 0)
    if args.require_skill_glossary:
        if glossary_without_skill_id:
            errors.append(f"{glossary_without_skill_id} glossary terms lack skill_id")
        if skills_missing_glossary:
            errors.append(f"{len(skills_missing_glossary)} skills lack a mapped glossary term")

    by_track: dict[str, dict[str, int]] = {}
    for tid in sorted(set(owner.values())):
        ids = [sid for sid, track_id in owner.items() if track_id == tid]
        by_track[tid] = {
            "declared_skills": len(ids),
            "skills_with_questions": sum(question_counts[sid] > 0 for sid in ids),
            "skills_with_10plus_bilingual_questions": sum(bilingual_question_counts[sid] >= 10 for sid in ids),
            "bilingual_questions": sum(bilingual_question_counts[sid] for sid in ids),
            "skills_with_bilingual_lessons": sum(lesson_counts[sid] > 0 for sid in ids),
            "skills_with_multiple_lessons": sum(lesson_counts[sid] > 1 for sid in ids),
            "skills_with_glossary_terms": sum(glossary_by_skill[sid] > 0 for sid in ids),
            "skills_with_questions_lessons_and_glossary": sum(
                bilingual_question_counts[sid] >= 10 and lesson_counts[sid] > 0 and glossary_by_skill[sid] > 0
                for sid in ids
            ),
            "glossary_terms_track_level": glossary_by_track.get(tid, 0),
        }

    declared = len(skill_meta)
    result = {
        "scope": "read-only; counts are derived from repository JSON",
        "tracks": len(by_track),
        "declared_skills": declared,
        "unique_declared_skill_ids": declared,
        "question_files": len(question_files),
        "questions_total": total_questions,
        "skills_with_questions": sum(v > 0 for v in question_counts.values()),
        "skills_with_10plus_bilingual_questions": sum(v >= 10 for v in bilingual_question_counts.values()),
        "bilingual_questions": sum(bilingual_question_counts.values()),
        "lesson_files": len(lesson_files),
        "lesson_records": total_lessons,
        "skills_with_bilingual_lessons": sum(v > 0 for v in lesson_counts.values()),
        "skills_with_multiple_lessons": sum(v > 1 for v in lesson_counts.values()),
        "glossary_terms": glossary_total,
        "glossary_terms_with_skill_id": sum(glossary_by_skill.values()),
        "glossary_terms_without_skill_id": glossary_without_skill_id,
        "skills_with_glossary_terms": sum(v > 0 for v in glossary_by_skill.values()),
        "skills_missing_glossary_terms": len(skills_missing_glossary),
        "glossary_skill_mapping_status": (
            "COMPLETE" if glossary_without_skill_id == 0 and not skills_missing_glossary
            else "PARTIAL" if glossary_by_skill else "UNVERIFIABLE"
        ),
        "skills_with_questions_lessons_and_glossary": sum(
            bilingual_question_counts[sid] >= 10 and lesson_counts[sid] > 0 and glossary_by_skill[sid] > 0
            for sid in owner
        ),
        "adr54_complete_skills": "NOT_CERTIFIED: this structural audit does not certify source provenance or editorial quality",
        "orphan_question_skills": sorted(set(question_counts) - set(owner)),
        "orphan_lesson_skills": sorted(set(lesson_counts) - set(owner)),
        "structural_errors": errors,
        "by_track": by_track,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("Whetzy catalog per-skill coverage (read-only)")
        print(f"Tracks: {result['tracks']} | declared skill IDs: {declared}")
        print(f"Questions: {total_questions} | skills with questions: {result['skills_with_questions']}")
        print(f"Skills with >=10 bilingual questions: {result['skills_with_10plus_bilingual_questions']}")
        print(f"Lesson records: {total_lessons} | skills with bilingual lessons: {result['skills_with_bilingual_lessons']}")
        print(
            f"Glossary terms: {glossary_total} | mapped: {result['glossary_terms_with_skill_id']} "
            f"| without skill_id: {glossary_without_skill_id}"
        )
        print(
            f"Skills with questions + lesson + glossary: "
            f"{result['skills_with_questions_lessons_and_glossary']} / {declared}"
        )
        print(f"Glossary mapping status: {result['glossary_skill_mapping_status']}")
        print("ADR-54 complete skills: NOT CERTIFIED (source and editorial gates are separate)")
        print(f"Structural errors: {len(errors)}")
        for tid, row in by_track.items():
            print(f"  {tid}: {row}")
        for error in errors:
            print(f"ERROR: {error}")
    return 1 if args.check and errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
