"""Regression tests for the lesson/question alignment heuristic.

This checker only identifies candidates for editorial review. A clean result is
not proof of pedagogical quality, factual accuracy or bilingual equivalence.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = ROOT / "scripts" / "audit_lesson_quiz_alignment.py"
_SPEC = importlib.util.spec_from_file_location("audit_lesson_quiz_alignment", _SCRIPT)
assert _SPEC and _SPEC.loader
audit_tool = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit_tool)


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_track_filter_matches_exact_track_folder_not_prefix() -> None:
    assert audit_tool.matches_track_filter(
        Path("content/lessons/track03_aws/lesson.json"), "track03"
    )
    assert not audit_tool.matches_track_filter(
        Path("content/lessons/track30_agile/lesson.json"), "track03"
    )


def test_trailing_service_suffix_can_be_covered_by_the_core_name() -> None:
    assert audit_tool.service_is_covered(
        "Azure OpenAI Service", "La lección explica Azure OpenAI y sus límites."
    )
    assert audit_tool.service_is_covered(
        "Azure AI Language Service", "The lesson covers Azure AI Language in detail."
    )


def test_missing_named_service_is_reported_as_human_review_candidate() -> None:
    lessons = {
        "sk01": {
            "id": "l01",
            "body_es": "La lección cubre AWS Lambda y sus eventos.",
            "body_en": "The lesson covers AWS Lambda and its events.",
        }
    }
    questions = {
        "sk01": [
            {
                "id": "q01",
                "question_es": "¿Qué es Amazon Bedrock?",
                "question_en": "What is Amazon Bedrock?",
            },
            {
                "id": "q02",
                "question_es": "¿Qué es AWS Lambda?",
                "question_en": "What is AWS Lambda?",
            },
        ]
    }
    findings = audit_tool.find_service_gaps(lessons, questions)
    assert findings == [("l01", "sk01", "q01", "Amazon Bedrock")]


def test_question_iterator_ignores_non_object_rows_without_crashing() -> None:
    assert list(audit_tool.iter_questions([None, "bad", {"id": "q1"}])) == [{"id": "q1"}]
    assert list(audit_tool.iter_questions({"questions": [None, {"id": "q2"}]})) == [{"id": "q2"}]


def test_malformed_json_raises_a_path_qualified_error(tmp_path: Path) -> None:
    path = tmp_path / "content" / "lessons" / "track03_aws" / "broken.json"
    path.parent.mkdir(parents=True)
    path.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="broken.json"):
        audit_tool.load_json(path)


def test_cli_fails_closed_when_a_content_file_cannot_be_parsed(tmp_path: Path, monkeypatch, capsys) -> None:
    content = tmp_path / "content"
    _write(
        content / "lessons" / "track03_aws" / "lesson.json",
        {"id": "l01", "skill_id": "sk01", "body_es": "AWS Lambda", "body_en": "AWS Lambda"},
    )
    _write(
        content / "questions" / "track03_aws" / "bank.json",
        {"questions": [{"id": "q01", "skill_id": "sk01", "question_es": "¿Qué es AWS Lambda?"}]},
    )
    (content / "questions" / "track03_aws" / "broken.json").write_text("{", encoding="utf-8")
    monkeypatch.setattr(audit_tool, "ROOT", tmp_path)
    monkeypatch.setattr(audit_tool, "LESSONS", content / "lessons")
    monkeypatch.setattr(audit_tool, "QUESTIONS", content / "questions")

    assert audit_tool.main(["track03"]) == 1
    captured = capsys.readouterr()
    assert "ERROR:" in captured.err
    assert "audit is incomplete" in captured.err


def test_cli_rejects_malformed_track_filter() -> None:
    with pytest.raises(SystemExit) as exc:
        audit_tool.main(["track3"])
    assert exc.value.code == 2
