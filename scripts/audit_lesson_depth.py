#!/usr/bin/env python3
"""Read-only structural audit of bilingual lesson depth and assessment density.

This tool inventories evidence that can be measured from lesson JSON:
word counts, paragraph/sentence shape, language parity, examples, outputs,
sources, declared duration and question density per skill. It deliberately
does NOT grade factual accuracy, originality, pedagogical quality or licensing.

Usage:
    python scripts/audit_lesson_depth.py
    python scripts/audit_lesson_depth.py --json
    python scripts/audit_lesson_depth.py --markdown
    python scripts/audit_lesson_depth.py --markdown /tmp/whetzy-lesson-audit.md
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
LESSONS = CONTENT / "lessons"
QUESTIONS = CONTENT / "questions"
TRACK_RE = re.compile(r"(track\d+)", re.I)
WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+(?:['’_-][A-Za-zÀ-ÖØ-öø-ÿ0-9]+)*")
SENTENCE_RE = re.compile(r"[.!?]+(?=\s|$)")
CARD_TARGET_CHARS = 420

LESSON_BODY_ALIASES = {
    "es": ("body_es", "content_es", "lesson_es", "text_es"),
    "en": ("body_en", "content_en", "lesson_en", "text_en"),
}


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: invalid JSON: {exc}") from exc


def first_text(row: dict[str, Any], names: tuple[str, ...]) -> str:
    for name in names:
        value = row.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def as_sources(row: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for key in ("source", "sources", "resources", "references"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            result.append(value.strip())
        elif isinstance(value, list):
            result.extend(str(item).strip() for item in value if str(item).strip())
    return list(dict.fromkeys(result))


def lesson_rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        for key in ("lessons", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        return [payload]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def count_words(value: str) -> int:
    return len(WORD_RE.findall(value))


def text_metrics(value: str) -> dict[str, int]:
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n|\r\n?", value) if part.strip()]
    return {
        "characters": len(value),
        "words": count_words(value),
        "paragraphs": len(paragraphs),
        "sentences": len(SENTENCE_RE.findall(value)),
        # This is only an approximation of the frontend's 420-character cards.
        "estimated_text_cards": max(1, math.ceil(len(value) / CARD_TARGET_CHARS)) if value else 0,
    }


def curriculum_index() -> tuple[dict[str, str], list[str]]:
    path = CONTENT / "curriculum" / "tracks.json"
    if not path.exists():
        return {}, [f"Missing curriculum file: {path.relative_to(ROOT)}"]
    payload = read_json(path)
    tracks = payload.get("tracks", []) if isinstance(payload, dict) else payload
    owner: dict[str, str] = {}
    errors: list[str] = []
    for track in tracks:
        track_id = track.get("id", track.get("track_id")) if isinstance(track, dict) else None
        if not isinstance(track_id, str) or not track_id:
            errors.append("Curriculum contains a track without an id")
            continue
        for module in track.get("modules", []):
            for skill in module.get("skills", []):
                skill_id = skill.get("id") if isinstance(skill, dict) else skill
                if not isinstance(skill_id, str) or not skill_id:
                    errors.append(f"{track_id}: invalid skill entry")
                    continue
                if skill_id in owner and owner[skill_id] != track_id:
                    errors.append(f"Skill {skill_id} appears in multiple tracks")
                owner[skill_id] = track_id
    return owner, errors


def question_counts() -> tuple[Counter[str], Counter[str], list[str]]:
    totals: Counter[str] = Counter()
    types: Counter[str] = Counter()
    errors: list[str] = []
    if not QUESTIONS.exists():
        return totals, types, [f"Missing question directory: {QUESTIONS.relative_to(ROOT)}"]
    for path in sorted(QUESTIONS.rglob("*.json")):
        try:
            payload = read_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        items = payload.get("questions", []) if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            skill_id = item.get("skill_id")
            if isinstance(skill_id, str) and skill_id:
                totals[skill_id] += 1
                question_type = item.get("type")
                if isinstance(question_type, str):
                    types[f"{skill_id}:{question_type}"] += 1
    return totals, types, errors


def audit() -> dict[str, Any]:
    skill_owner, errors = curriculum_index()
    questions_per_skill, question_types, question_errors = question_counts()
    errors.extend(question_errors)

    records: list[dict[str, Any]] = []
    lessons_per_skill: Counter[str] = Counter()
    lessons_per_track: Counter[str] = Counter()
    seen_ids: set[str] = set()
    duplicate_ids: list[str] = []
    lesson_files = sorted(LESSONS.rglob("*.json")) if LESSONS.exists() else []

    for path in lesson_files:
        try:
            payload = read_json(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        path_track_match = TRACK_RE.search(path.as_posix())
        path_track = path_track_match.group(1).lower() if path_track_match else None

        for row in lesson_rows(payload):
            lesson_id = row.get("id") or path.stem
            if isinstance(lesson_id, str):
                if lesson_id in seen_ids:
                    duplicate_ids.append(lesson_id)
                seen_ids.add(lesson_id)

            skill_id = row.get("skill_id")
            track_id = skill_owner.get(skill_id) if isinstance(skill_id, str) else path_track
            body_es = first_text(row, LESSON_BODY_ALIASES["es"])
            body_en = first_text(row, LESSON_BODY_ALIASES["en"])
            title_es = first_text(row, ("title_es", "name_es"))
            title_en = first_text(row, ("title_en", "name_en"))
            es = text_metrics(body_es)
            en = text_metrics(body_en)
            sources = as_sources(row)
            example_code = first_text(row, ("example_code", "code", "example"))
            example_output = first_text(row, ("example_output", "expected_output", "output"))
            duration = row.get("duration_minutes")
            duration = duration if isinstance(duration, (int, float)) and duration > 0 else None
            language = row.get("language") if isinstance(row.get("language"), str) else None

            parity_ratio = None
            if es["words"] and en["words"]:
                parity_ratio = round(min(es["words"], en["words"]) / max(es["words"], en["words"]), 3)

            flags: list[str] = []
            if not title_es or not title_en:
                flags.append("missing_bilingual_title")
            if not body_es:
                flags.append("missing_es_body")
            if not body_en:
                flags.append("missing_en_body")
            if es["words"] < 100:
                flags.append("short_es_body_review")
            if en["words"] < 100:
                flags.append("short_en_body_review")
            if parity_ratio is not None and parity_ratio < 0.55:
                flags.append("bilingual_depth_gap_review")
            if not sources:
                flags.append("source_metadata_missing")
            if not example_code:
                flags.append("no_separate_example_field_review")
            if duration and max(es["words"], en["words"]) > duration * 260:
                flags.append("high_reading_density_review")

            if isinstance(skill_id, str) and skill_id:
                lessons_per_skill[skill_id] += 1
            if track_id:
                lessons_per_track[track_id] += 1

            records.append({
                "id": lesson_id,
                "path": path.relative_to(ROOT).as_posix(),
                "track_id": track_id,
                "skill_id": skill_id,
                "title_es": title_es,
                "title_en": title_en,
                "language_field": language,
                "duration_minutes_declared": duration,
                "es": es,
                "en": en,
                "bilingual_word_parity_ratio": parity_ratio,
                "source_count": len(sources),
                "sources": sources,
                "has_separate_example": bool(example_code),
                "has_example_output": bool(example_output),
                "example_code_characters": len(example_code),
                "flags_for_human_review": flags,
            })

    skills: list[dict[str, Any]] = []
    for skill_id, track_id in sorted(skill_owner.items()):
        skills.append({
            "skill_id": skill_id,
            "track_id": track_id,
            "lesson_count": lessons_per_skill[skill_id],
            "question_count": questions_per_skill[skill_id],
            "question_types": {
                key.split(":", 1)[1]: count
                for key, count in sorted(question_types.items())
                if key.startswith(f"{skill_id}:")
            },
            "status": (
                "missing_lesson"
                if lessons_per_skill[skill_id] == 0
                else "has_lesson_needs_quality_review"
            ),
        })

    flags_total = Counter(
        flag for record in records for flag in record["flags_for_human_review"]
    )
    return {
        "snapshot_date": date.today().isoformat(),
        "scope": "structural_inventory_only_not_pedagogical_or_legal_approval",
        "lesson_files_seen": len(lesson_files),
        "lesson_records_parsed": len(records),
        "declared_skills": len(skill_owner),
        "skills_with_at_least_one_lesson": sum(1 for count in lessons_per_skill.values() if count),
        "skills_missing_lessons": sum(1 for skill_id in skill_owner if lessons_per_skill[skill_id] == 0),
        "lessons_by_track": dict(sorted(lessons_per_track.items())),
        "human_review_flags": dict(sorted(flags_total.items())),
        "duplicate_lesson_ids": sorted(set(duplicate_ids)),
        "structural_errors": errors,
        "skills": skills,
        "lessons": records,
        "interpretation": [
            "Word count, paragraph shape and card estimate describe structure only.",
            "A separate example field is not proof that the example is correct or pedagogically effective.",
            "A source field is not proof of factual accuracy, originality, adaptation rights or license compatibility.",
            "A structurally complete lesson still requires independent editorial, technical, pedagogical and bilingual review.",
            "Short lessons may be appropriate for simple skills; flags are review prompts, not automatic rejection.",
        ],
    }


def markdown_report(data: dict[str, Any]) -> str:
    lines = [
        "# Whetzy — auditoría estructural de profundidad de lecciones",
        "",
        f"- Snapshot: {data['snapshot_date']}",
        "- Alcance: inventario estructural; no equivale a aprobación pedagógica, factual, técnica ni legal.",
        "",
        "## Resumen",
        "",
        f"- Archivos inspeccionados: {data['lesson_files_seen']}",
        f"- Lecciones parseadas: {data['lesson_records_parsed']}",
        f"- Skills declaradas: {data['declared_skills']}",
        f"- Skills con lección: {data['skills_with_at_least_one_lesson']}",
        f"- Skills sin lección: {data['skills_missing_lessons']}",
        "",
        "## Señales que requieren revisión humana",
        "",
        "| Señal | Casos |",
        "|---|---:|",
    ]
    lines.extend(f"| {key} | {value} |" for key, value in data["human_review_flags"].items())
    lines.extend([
        "",
        "## Cobertura por track",
        "",
        "| Track | Lecciones |",
        "|---|---:|",
    ])
    lines.extend(f"| {track} | {count} |" for track, count in data["lessons_by_track"].items())
    lines.extend([
        "",
        "## Errores estructurales",
        "",
    ])
    lines.extend(f"- {item}" for item in data["structural_errors"])
    lines.extend(f"- IDs de lección duplicados: {', '.join(data['duplicate_lesson_ids']) or 'ninguno'}")
    lines.extend([
        "",
        "## Límite de interpretación",
        "",
        "Las señales de longitud, estructura, ejemplos y fuentes son indicadores para priorizar revisiones; no prueban calidad. "
        "Cada unidad necesita revisión factual, pedagógica, lingüística, técnica y de derechos antes de aprobarse.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit full JSON")
    parser.add_argument(
        "--markdown",
        nargs="?",
        const="-",
        help="emit summary Markdown to stdout or to the supplied path",
    )
    args = parser.parse_args()
    data = audit()

    if args.markdown is not None:
        report = markdown_report(data)
        if args.markdown == "-":
            print(report)
        else:
            destination = Path(args.markdown)
            if not destination.is_absolute():
                destination = ROOT / destination
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(report, encoding="utf-8")
            print(f"Wrote {destination.relative_to(ROOT) if destination.is_relative_to(ROOT) else destination}")
    elif args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(markdown_report(data))
        print(f"Structural errors: {len(data['structural_errors'])}")
    return 1 if data["structural_errors"] or data["duplicate_lesson_ids"] else 0


if __name__ == "__main__":
    sys.exit(main())
