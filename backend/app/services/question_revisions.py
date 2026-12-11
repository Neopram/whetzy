"""Deterministic, side-effect-free classification of question revisions.

This is a shadow contract: it does not persist revisions or change the legacy
content_version counter. It gives the loader, Content Studio and later migration
a common definition of which question inputs belong to each revision dimension.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any

REVISION_FIELDS: dict[str, tuple[str, ...]] = {
    "presentation": (
        "type", "question_es", "question_en", "options_es", "options_en",
        "code_es", "code_en", "interactive", "explanation_es", "explanation_en",
    ),
    "grader": (
        "type", "question_es", "question_en", "options_es", "options_en",
        "code_es", "code_en", "correct_index", "correct_answer_es",
        "correct_answer_en", "interactive",
    ),
    "model": (
        "skill_id", "difficulty_tier", "difficulty", "discrimination",
        "guessing", "expected_time_ms",
    ),
    "delivery": ("is_active", "pool"),
    "provenance": ("source",),
}


def revision_views(question: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return canonical inputs for each dimension, applying loader defaults.

    Learned state (elo_rating/elo_updates, learner BKT and FSRS state) is
    deliberately excluded: it is not authored question content.
    """
    defaults: dict[str, Any] = {
        "type": "mcq",
        "difficulty_tier": "medium",
        "expected_time_ms": 15000,
        "discrimination": 1.0,
        "guessing": 0.2,
        "explanation_es": "",
        "explanation_en": "",
        "pool": "practica",
    }
    # is_active is intentionally not defaulted: content_loader currently does
    # not synchronize it from source JSON, so absence means "not represented"
    # rather than "active". A later DB-aware revision builder must supply it.
    normalized = {**defaults, **question}
    return {
        dimension: {field: normalized.get(field) for field in fields}
        for dimension, fields in REVISION_FIELDS.items()
    }


def _digest(value: dict[str, Any]) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def revision_fingerprints(question: dict[str, Any]) -> dict[str, str]:
    """Stable SHA-256 per dimension; independent of dict insertion order."""
    return {name: _digest(view) for name, view in revision_views(question).items()}


def compare_revisions(
    before: dict[str, Any], after: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """Describe dimension-level changes and their deterministic fingerprints."""
    old_views = revision_views(before)
    new_views = revision_views(after)
    old_hashes = {name: _digest(view) for name, view in old_views.items()}
    new_hashes = {name: _digest(view) for name, view in new_views.items()}
    return {
        name: {
            "changed": old_views[name] != new_views[name],
            "before": old_hashes[name],
            "after": new_hashes[name],
        }
        for name in REVISION_FIELDS
    }
