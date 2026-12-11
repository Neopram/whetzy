"""Curated Spanish/English pedagogical-equivalence contracts.

These are editorially curated pair references, not machine-translation scores.
They check that both locales map to the same curriculum skill, keep the same
effective difficulty, preserve key meaning/negation, align option/distractor
positions and carry equivalent accepted answers or code/output payloads.
A clean sample is not a substitute for independent human editorial review.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import re
import unicodedata
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
FIXTURE_PATH = Path(__file__).parent / "fixtures" / "bilingual_equivalence_reference.sample.json"
CURRICULUM_PATH = ROOT / "content" / "curriculum" / "tracks.json"
BANK_ROOT = ROOT / "content" / "questions"
CODE_BLOCK = re.compile(r"```[A-Za-z0-9_+-]*\s*\n(.*?)```", re.DOTALL)

with FIXTURE_PATH.open(encoding="utf-8") as handle:
    REFERENCE: dict[str, Any] = json.load(handle)


def _normalise(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip().casefold()


def _load_question(case: dict[str, Any]) -> dict[str, Any]:
    relative = Path(case["bank_path"])
    path = (ROOT / relative).resolve()
    try:
        path.relative_to(BANK_ROOT.resolve())
    except ValueError as exc:
        raise AssertionError(f"question path escapes content/questions: {relative}") from exc

    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    rows = payload if isinstance(payload, list) else payload.get("questions")
    assert isinstance(rows, list), f"{relative} must contain a question list"
    matches = [
        row for row in rows
        if isinstance(row, dict) and row.get("id") == case["question_id"]
    ]
    assert len(matches) == 1, (
        f"{case['question_id']} must resolve exactly once in {relative}; got {len(matches)}"
    )
    return matches[0]


def _curriculum_skill_map() -> dict[str, dict[str, Any]]:
    with CURRICULUM_PATH.open(encoding="utf-8") as handle:
        curriculum = json.load(handle)
    skills: dict[str, dict[str, Any]] = {}
    for track in curriculum["tracks"]:
        for module in track.get("modules", []):
            for skill in module.get("skills", []):
                skill_id = skill.get("id")
                if isinstance(skill_id, str):
                    assert skill_id not in skills, f"duplicate curriculum skill id: {skill_id}"
                    skills[skill_id] = skill
    return skills


def _code_blocks(stem: str) -> list[str]:
    return [match.strip("\n") for match in CODE_BLOCK.findall(stem)]


def _assert_pair_matches_reference(
    case: dict[str, Any],
    question: dict[str, Any],
    skills: dict[str, dict[str, Any]],
) -> None:
    assert question.get("type") == case["expected_type"]
    assert question.get("skill_id") == case["skill_id"]

    skill = skills.get(case["skill_id"])
    assert skill is not None, f"{case['question_id']} skill is absent from curriculum"
    assert skill.get("name_es") == case["curriculum_skill_es"]
    assert skill.get("name_en") == case["curriculum_skill_en"]
    assert case["objective_es"].strip() and case["objective_en"].strip()

    # content_loader persists an explicit tier or defaults it to "medium".
    # Keep this contract here rather than importing the production loader.
    effective_difficulty = question.get("difficulty_tier") or "medium"
    assert effective_difficulty == case["expected_effective_difficulty"], (
        f"{case['question_id']} effective difficulty changed"
    )

    for locale in ("es", "en"):
        stem = question.get(f"question_{locale}")
        explanation = question.get(f"explanation_{locale}")
        assert isinstance(stem, str) and stem.strip()
        assert isinstance(explanation, str) and explanation.strip()
        normalised_stem = _normalise(stem)
        normalised_explanation = _normalise(explanation)
        for token in case[f"stem_contains_{locale}"]:
            assert _normalise(token) in normalised_stem, (
                f"{case['question_id']} {locale} stem no longer contains "
                f"the required semantic anchor {token!r}"
            )
        for token in case[f"explanation_contains_{locale}"]:
            assert _normalise(token) in normalised_explanation, (
                f"{case['question_id']} {locale} explanation no longer supports "
                f"the paired learning objective: {token!r}"
            )

    mode = case["answer_mode"]
    if mode in {"option", "true_false"}:
        assert mode == ("true_false" if case["expected_type"] == "true_false" else "option")
        pairs = case["option_pairs"]
        options_es = question.get("options_es")
        options_en = question.get("options_en")
        expected_es = [pair["es"] for pair in pairs]
        expected_en = [pair["en"] for pair in pairs]
        assert options_es == expected_es, (
            f"{case['question_id']} Spanish options/distractors drifted from the pair reference"
        )
        assert options_en == expected_en, (
            f"{case['question_id']} English options/distractors drifted from the pair reference"
        )
        assert len(options_es) == len(options_en)
        assert question.get("correct_index") == case["expected_correct_index"]
        assert 0 <= case["expected_correct_index"] < len(pairs)
        # The same position in both lists must express the same reviewed option pair.
        aligned = pairs[case["expected_correct_index"]]
        assert options_es[case["expected_correct_index"]] == aligned["es"]
        assert options_en[case["expected_correct_index"]] == aligned["en"]

    elif mode == "free_text":
        assert case["expected_type"] == "fill_blank"
        assert question.get("options_es") is None
        assert question.get("options_en") is None
        assert question.get("correct_index") is None
        assert _normalise(question.get("correct_answer_es", "")) == _normalise(
            case["expected_answer_es"]
        )
        assert _normalise(question.get("correct_answer_en", "")) == _normalise(
            case["expected_answer_en"]
        )

    elif mode == "expected_output":
        assert case["expected_type"] in {"fill_blank_exec", "fix_bug"}
        assert question.get("options_es") is None
        assert question.get("options_en") is None
        assert question.get("correct_index") is None
        assert question.get("correct_answer_es") == case["expected_answer_es"]
        assert question.get("correct_answer_en") == case["expected_answer_en"]
        if case.get("expected_code_blocks_equal"):
            assert _code_blocks(question["question_es"]) == _code_blocks(
                question["question_en"]
            )
            assert _code_blocks(question["question_es"]), (
                f"{case['question_id']} has no paired executable example"
            )

    else:
        raise AssertionError(f"unsupported bilingual answer mode: {mode!r}")


def test_bilingual_reference_fixture_covers_unique_pairs_and_all_answer_modes() -> None:
    cases = REFERENCE["cases"]
    question_ids = [case["question_id"] for case in cases]
    assert REFERENCE["fixture_id"] == "FX-CONTENT"
    assert len(cases) == 8
    assert len(question_ids) == len(set(question_ids))
    assert {case["answer_mode"] for case in cases} == {
        "option", "true_false", "free_text", "expected_output"
    }
    assert len({case["skill_id"] for case in cases}) == 7


@pytest.mark.parametrize(
    "case",
    REFERENCE["cases"],
    ids=[case["question_id"] for case in REFERENCE["cases"]],
)
def test_es_en_pair_preserves_objective_difficulty_and_answer_semantics(
    case: dict[str, Any],
) -> None:
    _assert_pair_matches_reference(case, _load_question(case), _curriculum_skill_map())


def test_dropped_negation_in_english_stem_is_rejected() -> None:
    case = next(
        item for item in REFERENCE["cases"]
        if item["question_id"] == "q300101_004"
    )
    question = copy.deepcopy(_load_question(case))
    question["question_en"] = question["question_en"].replace("NOT one of", "one of")
    with pytest.raises(AssertionError, match="semantic anchor"):
        _assert_pair_matches_reference(case, question, _curriculum_skill_map())


def test_misaligned_english_distractor_is_rejected() -> None:
    case = next(
        item for item in REFERENCE["cases"]
        if item["question_id"] == "q300201_005"
    )
    question = copy.deepcopy(_load_question(case))
    question["options_en"][1], question["options_en"][2] = (
        question["options_en"][2],
        question["options_en"][1],
    )
    with pytest.raises(AssertionError, match="English options/distractors drifted"):
        _assert_pair_matches_reference(case, question, _curriculum_skill_map())


def test_difficulty_drift_is_rejected() -> None:
    case = next(
        item for item in REFERENCE["cases"]
        if item["question_id"] == "q040502006"
    )
    question = copy.deepcopy(_load_question(case))
    question["difficulty_tier"] = "easy"
    with pytest.raises(AssertionError, match="effective difficulty changed"):
        _assert_pair_matches_reference(case, question, _curriculum_skill_map())


def test_free_text_meaning_drift_between_locales_is_rejected() -> None:
    case = next(
        item for item in REFERENCE["cases"]
        if item["question_id"] == "q040503006"
    )
    question = copy.deepcopy(_load_question(case))
    question["correct_answer_en"] = "OAuth"
    with pytest.raises(AssertionError):
        _assert_pair_matches_reference(case, question, _curriculum_skill_map())
