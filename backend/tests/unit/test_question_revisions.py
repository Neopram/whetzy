from __future__ import annotations

from app.services.question_revisions import compare_revisions, revision_fingerprints


BASE = {
    "id": "q1",
    "type": "mcq",
    "skill_id": "skill-a",
    "difficulty_tier": "medium",
    "question_es": "Pregunta",
    "question_en": "Question",
    "options_es": ["A", "B"],
    "options_en": ["A", "B"],
    "correct_index": 0,
    "explanation_es": "Explicación",
    "explanation_en": "Explanation",
    "expected_time_ms": 15000,
    "discrimination": 1.0,
    "guessing": 0.5,
    "pool": "practica",
    "is_active": True,
    "source": "docs",
    "elo_rating": 1420.0,
    "elo_updates": 12,
}


def test_revision_hashes_are_stable_across_mapping_order():
    reversed_mapping = dict(reversed(list(BASE.items())))
    assert revision_fingerprints(BASE) == revision_fingerprints(reversed_mapping)


def test_presentation_only_change_does_not_change_other_dimensions():
    changed = {**BASE, "explanation_es": "Nueva explicación"}
    impact = compare_revisions(BASE, changed)
    assert impact["presentation"]["changed"] is True
    assert impact["grader"]["changed"] is False
    assert impact["model"]["changed"] is False
    assert impact["delivery"]["changed"] is False
    assert impact["provenance"]["changed"] is False


def test_answer_key_change_is_a_grader_revision_only():
    changed = {**BASE, "correct_index": 1}
    impact = compare_revisions(BASE, changed)
    assert impact["grader"]["changed"] is True
    assert impact["presentation"]["changed"] is False
    assert impact["model"]["changed"] is False
    assert impact["delivery"]["changed"] is False


def test_option_change_is_both_presentation_and_grader_input():
    changed = {**BASE, "options_es": ["B", "A"]}
    impact = compare_revisions(BASE, changed)
    assert impact["presentation"]["changed"] is True
    assert impact["grader"]["changed"] is True
    assert impact["model"]["changed"] is False
    assert impact["delivery"]["changed"] is False


def test_is_active_is_not_assumed_when_source_does_not_declare_it():
    sparse = {"id": "q1", "skill_id": "skill-a", "question_es": "Q"}
    explicitly_active = {**sparse, "is_active": True}
    impact = compare_revisions(sparse, explicitly_active)
    assert impact["delivery"]["changed"] is True


def test_model_input_changes_are_not_confused_with_learned_elo_state():
    changed = {
        **BASE,
        "skill_id": "skill-b",
        "expected_time_ms": 22000,
        "discrimination": 1.4,
        "guessing": 0.25,
        "elo_rating": 1700.0,
        "elo_updates": 13,
    }
    impact = compare_revisions(BASE, changed)
    assert impact["model"]["changed"] is True
    assert impact["presentation"]["changed"] is False
    assert impact["grader"]["changed"] is False
    assert impact["delivery"]["changed"] is False


def test_pool_and_active_are_delivery_changes_not_model_changes():
    changed = {**BASE, "pool": "simulacro", "is_active": False}
    impact = compare_revisions(BASE, changed)
    assert impact["delivery"]["changed"] is True
    assert impact["model"]["changed"] is False
    assert impact["grader"]["changed"] is False


def test_source_is_tracked_as_provenance_not_as_grader_or_model():
    changed = {**BASE, "source": "new canonical reference"}
    impact = compare_revisions(BASE, changed)
    assert impact["provenance"]["changed"] is True
    assert impact["grader"]["changed"] is False
    assert impact["model"]["changed"] is False


def test_missing_optional_defaults_match_explicit_loader_defaults():
    sparse = {"id": "q1", "skill_id": "skill-a", "question_es": "Q"}
    explicit = {
        **sparse,
        "type": "mcq",
        "difficulty_tier": "medium",
        "expected_time_ms": 15000,
        "discrimination": 1.0,
        "guessing": 0.2,
        "explanation_es": "",
        "explanation_en": "",
        "pool": "practica",
    }
    assert revision_fingerprints(sparse) == revision_fingerprints(explicit)
