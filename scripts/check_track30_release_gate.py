#!/usr/bin/env python3
"""Offline structural/citation regression gate for Whetzy Track30.

This is not a plagiarism, factual-accuracy, pedagogical, legal or independent
content review. It checks inventory, bilingual structure and citation hygiene.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
LESSONS = ROOT / "content" / "lessons" / "track30"
QUESTIONS = ROOT / "content" / "questions" / "track30_agile"
MODULE_COUNTS = {
    "mod3001.json": 60, "mod3002.json": 60, "mod3003.json": 60,
    "mod3004.json": 60, "mod3005.json": 60, "mod3006.json": 40,
    "mod3007.json": 40, "mod3008.json": 40,
}
FIELDS = ("id", "skill_id", "question_es", "question_en", "options_es",
          "options_en", "correct_index", "explanation_es", "explanation_en", "source")
URL = re.compile(r"""https?://[^\s<>"']+""", re.IGNORECASE)


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"{path.relative_to(ROOT)}: invalid JSON: {exc}") from exc


def norm(text: str) -> str:
    return re.sub(
        r"[^\w]+", " ",
        unicodedata.normalize("NFKC", text).casefold(),
        flags=re.UNICODE,
    ).strip()


def citations(source: str, where: str) -> list[str]:
    problems = []
    matches = URL.findall(source)
    if not matches:
        return [f"{where}: no citation URL"]
    for raw in matches:
        candidate = raw.rstrip(".,;:)")
        parsed = urlsplit(candidate)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            problems.append(f"{where}: invalid/non-HTTPS citation {candidate!r}")
            continue
        host = parsed.hostname.lower().removeprefix("www.")
        if host == "scrumguides.org" and parsed.path in ("", "/"):
            problems.append(f"{where}: generic Scrum Guides root URL; cite a specific page")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    errors: list[str] = []
    modules = {p.name for p in QUESTIONS.glob("mod300*.json")}
    if modules != set(MODULE_COUNTS):
        errors.append(f"module inventory mismatch: expected {sorted(MODULE_COUNTS)}, found {sorted(modules)}")

    ids: Counter[str] = Counter()
    skills: Counter[str] = Counter()
    stems = {"es": defaultdict(list), "en": defaultdict(list)}
    positions: Counter[int] = Counter()
    counts = {}
    total = 0

    for name, expected in MODULE_COUNTS.items():
        path = QUESTIONS / name
        if not path.is_file():
            errors.append(f"missing module {name}")
            continue
        payload = load(path)
        rows = payload.get("questions") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            errors.append(f"{name}: expected questions array")
            continue
        counts[name] = len(rows)
        if len(rows) != expected:
            errors.append(f"{name}: expected {expected} questions, found {len(rows)}")
        for i, row in enumerate(rows):
            where = f"{name}[{i}]"
            if not isinstance(row, dict):
                errors.append(f"{where}: question must be an object")
                continue
            missing = [k for k in FIELDS if k not in row or row[k] is None or row[k] == ""]
            if missing:
                errors.append(f"{where}: missing fields {', '.join(missing)}")
                continue
            qid, skill = row["id"], row["skill_id"]
            if not isinstance(qid, str) or not qid.strip():
                errors.append(f"{where}: invalid id")
                continue
            if not isinstance(skill, str) or not skill.strip():
                errors.append(f"{where}: invalid skill_id")
                continue
            ids[qid] += 1
            skills[skill] += 1
            total += 1
            for lang in ("es", "en"):
                stem, choices, explanation = row[f"question_{lang}"], row[f"options_{lang}"], row[f"explanation_{lang}"]
                if not isinstance(stem, str) or not stem.strip():
                    errors.append(f"{where}: question_{lang} is empty")
                    continue
                if not isinstance(explanation, str) or not explanation.strip():
                    errors.append(f"{where}: explanation_{lang} is empty")
                if not isinstance(choices, list) or len(choices) != 4:
                    errors.append(f"{where}: options_{lang} must contain four choices")
                elif any(not isinstance(x, str) or not x.strip() for x in choices):
                    errors.append(f"{where}: options_{lang} contains an empty/non-text choice")
                stems[lang][norm(stem)].append(qid)
            correct = row["correct_index"]
            if isinstance(correct, bool) or not isinstance(correct, int) or correct not in range(4):
                errors.append(f"{where}: correct_index must be integer 0..3")
            else:
                positions[correct] += 1
            if norm(str(row["question_es"])) == norm(str(row["question_en"])):
                errors.append(f"{where}: Spanish and English stems are identical")
            source = row["source"]
            if not isinstance(source, str) or not source.strip():
                errors.append(f"{where}: source must be text")
            else:
                errors.extend(citations(source, where))

    for qid, n in ids.items():
        if n > 1:
            errors.append(f"duplicate question id {qid}: {n}")
    for lang, values in stems.items():
        for stem, qids in values.items():
            if stem and len(qids) > 1:
                errors.append(f"duplicate {lang.upper()} stem {qids}: {stem[:100]}")

    lesson_files = sorted(LESSONS.glob("*.json"))
    if len(lesson_files) != 32:
        errors.append(f"expected 32 Track30 lessons, found {len(lesson_files)}")
    lesson_ids: Counter[str] = Counter()
    lesson_skills: Counter[str] = Counter()
    for path in lesson_files:
        where = str(path.relative_to(ROOT))
        item = load(path)
        if not isinstance(item, dict):
            errors.append(f"{where}: lesson must be an object")
            continue
        for key in ("id", "skill_id", "title_es", "title_en", "body_es", "body_en", "source"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"{where}: {key} must be non-empty text")
        lid, skill = item.get("id"), item.get("skill_id")
        if isinstance(lid, str) and lid:
            lesson_ids[lid] += 1
        if isinstance(skill, str) and skill:
            lesson_skills[skill] += 1
            if skill not in skills:
                errors.append(f"{where}: skill {skill} has no questions")
        if isinstance(item.get("source"), str) and item["source"].strip():
            errors.extend(citations(item["source"], where))

    for lid, n in lesson_ids.items():
        if n > 1:
            errors.append(f"duplicate lesson id {lid}: {n}")
    if set(skills) != set(lesson_skills):
        errors.append(f"lesson/question skill mismatch: questions-only={sorted(set(skills)-set(lesson_skills))}; lessons-only={sorted(set(lesson_skills)-set(skills))}")
    for skill in set(skills):
        if lesson_skills[skill] != 1:
            errors.append(f"skill {skill}: expected one lesson, found {lesson_skills[skill]}")
    if total != 420:
        errors.append(f"expected 420 Track30 questions, found {total}")
    if len(skills) != 32:
        errors.append(f"expected 32 Track30 skills, found {len(skills)}")

    result = {
        "ok": not errors, "track": "30", "lessons": len(lesson_files),
        "questions": total, "skills": len(skills), "modules": counts,
        "answer_positions": dict(sorted(positions.items())), "errors": errors,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif errors:
        print(f"FAIL — {len(errors)} Track30 issue(s)")
        for error in errors:
            print(f"  - {error}")
    else:
        print(f"OK — Track30: {result['lessons']} lessons, {total} questions, {len(skills)} skills")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
