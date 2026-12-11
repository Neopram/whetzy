"""Independent, reference-backed answer-key regressions for a curated content sample.

The oracle lives in fixtures/answer_key_reference.sample.json and is deliberately
separate from the production quiz/exam graders. The suite reads bank records and
source-license metadata, but never imports a production grading function, fetches
a source over the network, or executes question-provided code.
"""
from __future__ import annotations

import json
from pathlib import Path
import unicodedata
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[3]
FIXTURE_PATH = Path(__file__).parent / "fixtures" / "answer_key_reference.sample.json"
SOURCE_INDEX_PATH = ROOT / "content" / "sources" / "index.json"
BANK_ROOT = ROOT / "content" / "questions"

with FIXTURE_PATH.open(encoding="utf-8") as handle:
    REFERENCE_FIXTURE: dict[str, Any] = json.load(handle)


def _normalise(value: str) -> str:
    """Normalise Unicode and case only; do not broaden accepted answer semantics."""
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


def _assert_explanations(case: dict[str, Any], question: dict[str, Any]) -> None:
    for locale in ("es", "en"):
        explanation = question.get(f"explanation_{locale}")
        assert isinstance(explanation, str) and explanation.strip(), (
            f"{case['question_id']} has no {locale} explanation"
        )
        normalised_explanation = _normalise(explanation)
        for token in case[f"explanation_contains_{locale}"]:
            assert _normalise(token) in normalised_explanation, (
                f"{case['question_id']} {locale} explanation omits independent "
                f"rationale token {token!r}"
            )


def _assert_case_matches_independent_reference(
    case: dict[str, Any], question: dict[str, Any]
) -> None:
    mode = case["answer_mode"]
    expected_es = case["expected_answer_es"]
    expected_en = case["expected_answer_en"]

    if mode in {"option", "true_false"}:
        if mode == "true_false":
            assert question.get("type") == "true_false"
        else:
            assert question.get("type") in {"mcq", "multiple_choice"}
        options_es = question.get("options_es")
        options_en = question.get("options_en")
        assert isinstance(options_es, list) and options_es
        assert isinstance(options_en, list) and options_en

        assert options_es.count(expected_es) == 1, (
            f"{case['question_id']} Spanish reference option must occur exactly once"
        )
        assert options_en.count(expected_en) == 1, (
            f"{case['question_id']} English reference option must occur exactly once"
        )
        recomputed_es = options_es.index(expected_es)
        recomputed_en = options_en.index(expected_en)
        stored_index = question.get("correct_index")
        assert type(stored_index) is int, (
            f"{case['question_id']} correct_index must be an integer, not bool/null"
        )
        assert recomputed_es == recomputed_en, (
            f"{case['question_id']} ES/EN reference answers point to different options"
        )
        assert stored_index == recomputed_es, (
            f"{case['question_id']} stored correct_index={stored_index} but independent "
            f"reference recomputes to {recomputed_es}"
        )

    elif mode == "free_text":
        assert question.get("type") == "fill_blank"
        assert question.get("correct_index") is None
        stored_es = question.get("correct_answer_es")
        stored_en = question.get("correct_answer_en")
        assert isinstance(stored_es, str) and isinstance(stored_en, str)
        assert _normalise(stored_es) == _normalise(expected_es), (
            f"{case['question_id']} stored Spanish accepted answer disagrees with reference"
        )
        assert _normalise(stored_en) == _normalise(expected_en), (
            f"{case['question_id']} stored English accepted answer disagrees with reference"
        )

    elif mode == "expected_output":
        assert question.get("type") in {"fill_blank_exec", "fix_bug"}
        assert question.get("correct_index") is None
        # Compare the documented expected stdout literally. This deliberately
        # does not execute the code or accept a runtime's self-reported verdict.
        assert question.get("correct_answer_es") == expected_es, (
            f"{case['question_id']} Spanish expected output disagrees with reference"
        )
        assert question.get("correct_answer_en") == expected_en, (
            f"{case['question_id']} English expected output disagrees with reference"
        )

    else:
        raise AssertionError(f"unsupported answer mode: {mode!r}")

    _assert_explanations(case, question)


def test_reference_manifest_is_independent_and_has_no_stored_key_fields() -> None:
    assert REFERENCE_FIXTURE["fixture_id"] == "FX-CONTENT"
    assert REFERENCE_FIXTURE["policy"] == (
        "NO_LIVE_FETCH_NO_CODE_EXECUTION_NO_STORED_KEY_AS_ORACLE"
    )
    cases = REFERENCE_FIXTURE["cases"]
    question_ids = [case["question_id"] for case in cases]
    assert len(cases) == 10
    assert len(question_ids) == len(set(question_ids))
    assert len({case["bank_path"] for case in cases}) >= 4
    assert {case["answer_mode"] for case in cases} == {
        "option", "true_false", "free_text", "expected_output"
    }
    assert len({case["source_id"] for case in cases}) == 5

    forbidden = {"correct_index", "correct_answer_es", "correct_answer_en", "stored_key"}
    for case in cases:
        assert not forbidden.intersection(case), (
            f"{case['question_id']} reference fixture must not copy the bank's key fields"
        )
        assert case.get("reference_rationale", "").strip()


def test_reference_sources_match_the_curated_license_registry() -> None:
    with SOURCE_INDEX_PATH.open(encoding="utf-8-sig") as handle:
        registry_rows = json.load(handle)
    registry = {
        row.get("name"): row
        for row in registry_rows
        if isinstance(row, dict) and isinstance(row.get("name"), str)
    }

    for expected in REFERENCE_FIXTURE["sources"]:
        source = registry.get(expected["source_id"])
        assert source is not None, f"source {expected['source_id']} is absent from the registry"
        assert source.get("license") == expected["expected_license"]
        assert source.get("spdx") == expected["expected_spdx"]
        assert source.get("mark") == expected["expected_mark"]
        assert source.get("mark") in {"cita", "reusar"}


@pytest.mark.parametrize(
    "case",
    REFERENCE_FIXTURE["cases"],
    ids=[case["question_id"] for case in REFERENCE_FIXTURE["cases"]],
)
def test_sampled_answer_key_matches_independent_reference(case: dict[str, Any]) -> None:
    question = _load_question(case)
    source_ids = {source["source_id"] for source in REFERENCE_FIXTURE["sources"]}
    assert case["source_id"] in source_ids
    source_reference = case["source_evidence"]
    question_source = question.get("source")
    assert isinstance(question_source, str) and source_reference in question_source, (
        f"{case['question_id']} citation no longer points to its declared source"
    )

    _assert_case_matches_independent_reference(case, question)


def test_a_valid_but_wrong_option_index_is_rejected_by_the_reference_oracle() -> None:
    case = next(
        item for item in REFERENCE_FIXTURE["cases"]
        if item["question_id"] == "q300101_001"
    )
    question = dict(_load_question(case))
    question["correct_index"] = 0  # valid range, wrong answer
    with pytest.raises(AssertionError, match="independent reference recomputes"):
        _assert_case_matches_independent_reference(case, question)


def test_modified_free_text_answer_is_rejected_by_the_reference_oracle() -> None:
    case = next(
        item for item in REFERENCE_FIXTURE["cases"]
        if item["question_id"] == "q040502006"
    )
    question = dict(_load_question(case))
    question["correct_answer_en"] = "issuer"
    with pytest.raises(AssertionError, match="English accepted answer disagrees"):
        _assert_case_matches_independent_reference(case, question)
