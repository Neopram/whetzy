#!/usr/bin/env python3
"""Validate the case-level QA catalogue and synthetic fixture contracts.

This command reads JSON metadata only. It never imports or invokes pytest,
Vitest, Playwright, build tools, browsers, scanners or external services.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs" / "testing" / "acceptance-matrix.v1.json"
CATALOG_PATH = ROOT / "docs" / "testing" / "test-cases.v1.json"
FIXTURE_PATH = ROOT / "docs" / "testing" / "fixture-catalog.v1.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
CASE_RE = re.compile(r"^QA-[0-9]{2}-[0-9]{3}$")
FIXTURE_RE = re.compile(r"^FX-[A-Z0-9-]+$")
ALLOWED_STATES = {
    "EXISTING_NOT_RUN",
    "TO_AUTHOR",
    "OWNER_DECISION_REQUIRED",
    "INDEPENDENT_REVIEW_REQUIRED",
}


class TestCaseCatalogError(ValueError):
    """Raised when a test case or fixture contract is incomplete or unsafe."""


def _safe_repo_path(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TestCaseCatalogError(f"{label} must be a non-empty repository-relative path")
    path = Path(value)
    if path.is_absolute() or "\\" in value or re.match(r"^[A-Za-z]:", value) or ".." in path.parts:
        raise TestCaseCatalogError(f"{label} must not escape the repository: {value!r}")
    return value


def validate_payloads(
    matrix: Any,
    catalog: Any,
    fixture_catalog: Any,
) -> dict[str, int | str]:
    if not isinstance(matrix, dict) or not isinstance(catalog, dict) or not isinstance(fixture_catalog, dict):
        raise TestCaseCatalogError("matrix, catalogue and fixture catalogue roots must be objects")
    if matrix.get("schema_version") != 1 or catalog.get("schema_version") != 1:
        raise TestCaseCatalogError("unsupported schema version")
    if matrix.get("repository") != "Neopram/whetzy" or catalog.get("repository") != "Neopram/whetzy":
        raise TestCaseCatalogError("repository identity mismatch")
    if matrix.get("execution_policy") != "DEFERRED_UNTIL_FINAL_ACCEPTANCE":
        raise TestCaseCatalogError("acceptance matrix must retain deferred execution policy")
    if catalog.get("execution_policy") != matrix.get("execution_policy"):
        raise TestCaseCatalogError("case catalogue and acceptance matrix policies differ")
    baseline = catalog.get("baseline_sha")
    if not isinstance(baseline, str) or not SHA_RE.fullmatch(baseline):
        raise TestCaseCatalogError("baseline_sha must be a full lowercase Git SHA")
    if baseline != matrix.get("baseline_sha"):
        raise TestCaseCatalogError("case catalogue baseline does not match the source matrix")
    _safe_repo_path(catalog.get("source_matrix"), "source_matrix")
    fixture_path = _safe_repo_path(catalog.get("fixture_catalog"), "fixture_catalog")
    if fixture_path != "docs/testing/fixture-catalog.v1.json":
        raise TestCaseCatalogError("fixture_catalog must point to the canonical fixture catalogue")

    families = matrix.get("families")
    if not isinstance(families, list) or not families:
        raise TestCaseCatalogError("acceptance matrix must declare families")
    family_ids = {
        item.get("id")
        for item in families
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    if len(family_ids) != len(families):
        raise TestCaseCatalogError("acceptance matrix family IDs must be unique and valid")

    fixture_items = fixture_catalog.get("fixtures")
    if fixture_catalog.get("schema_version") != 1 or fixture_catalog.get("repository") != "Neopram/whetzy":
        raise TestCaseCatalogError("invalid fixture catalogue schema or repository")
    if fixture_catalog.get("policy") != "SYNTHETIC_ONLY_NO_LIVE_SERVICES":
        raise TestCaseCatalogError("fixtures must use the synthetic-only/no-live-services policy")
    if not isinstance(fixture_items, list) or not fixture_items:
        raise TestCaseCatalogError("fixture catalogue must contain fixtures")
    fixtures: dict[str, dict[str, Any]] = {}
    for item in fixture_items:
        if not isinstance(item, dict):
            raise TestCaseCatalogError("fixture entries must be objects")
        fixture_id = item.get("fixture_id")
        if not isinstance(fixture_id, str) or not FIXTURE_RE.fullmatch(fixture_id):
            raise TestCaseCatalogError(f"invalid fixture identifier: {fixture_id!r}")
        if fixture_id in fixtures:
            raise TestCaseCatalogError(f"duplicate fixture identifier: {fixture_id}")
        if item.get("contains_real_pii") is not False:
            raise TestCaseCatalogError(f"fixture {fixture_id} must not contain real PII")
        if item.get("contains_live_secrets") is not False:
            raise TestCaseCatalogError(f"fixture {fixture_id} must not contain live secrets")
        if item.get("uses_live_provider") is not False:
            raise TestCaseCatalogError(f"fixture {fixture_id} must not call a live provider")
        applicable = item.get("applicable_families")
        if not isinstance(applicable, list) or not applicable or not set(applicable).issubset(family_ids):
            raise TestCaseCatalogError(f"fixture {fixture_id} has invalid family references")
        fixtures[fixture_id] = item

    cases = catalog.get("cases")
    if not isinstance(cases, list) or len(cases) < 80:
        raise TestCaseCatalogError("at least 80 concrete test cases must be declared")
    if catalog.get("total_cases") != len(cases):
        raise TestCaseCatalogError("total_cases does not equal the case catalogue length")
    if matrix.get("test_case_count") != len(cases):
        raise TestCaseCatalogError("acceptance matrix test_case_count does not match the case catalogue")
    if matrix.get("fixture_count") != len(fixture_items):
        raise TestCaseCatalogError("acceptance matrix fixture_count does not match the fixture catalogue")

    seen: set[str] = set()
    counts: Counter[str] = Counter()
    for index, case in enumerate(cases):
        label = f"cases[{index}]"
        if not isinstance(case, dict):
            raise TestCaseCatalogError(f"{label} must be an object")
        case_id = case.get("case_id")
        if not isinstance(case_id, str) or not CASE_RE.fullmatch(case_id):
            raise TestCaseCatalogError(f"{label}.case_id is invalid")
        if case_id in seen:
            raise TestCaseCatalogError(f"duplicate case_id: {case_id}")
        seen.add(case_id)

        family_id = case.get("family_id")
        if family_id not in family_ids:
            raise TestCaseCatalogError(f"{case_id} references unknown family {family_id!r}")
        counts[family_id] += 1
        for key in ("title", "kind", "priority", "acceptance", "final_execution_gate"):
            value = case.get(key)
            if not isinstance(value, str) or not value.strip():
                raise TestCaseCatalogError(f"{case_id}.{key} must be non-empty")

        state = case.get("state")
        if state not in ALLOWED_STATES:
            raise TestCaseCatalogError(f"{case_id} has invalid authoring state {state!r}")
        if case.get("execution_status") != "NOT_RUN":
            raise TestCaseCatalogError(f"{case_id} must remain NOT_RUN in deferred mode")
        if any(key in case for key in ("result", "workflow_run_id", "artifact_url", "executed_at")):
            raise TestCaseCatalogError(f"{case_id} must not contain fabricated execution evidence")

        target_path = _safe_repo_path(case.get("target_path"), f"{case_id}.target_path")
        fixture_id = case.get("fixture_id")
        if fixture_id not in fixtures:
            raise TestCaseCatalogError(f"{case_id} references unknown fixture {fixture_id!r}")
        if family_id not in fixtures[fixture_id]["applicable_families"]:
            raise TestCaseCatalogError(f"{case_id} uses fixture {fixture_id} outside its family scope")
        if state == "OWNER_DECISION_REQUIRED":
            decision = case.get("owner_decision_ref")
            if not isinstance(decision, str) or not decision.strip():
                raise TestCaseCatalogError(f"{case_id} requires an explicit Owner decision reference")
        if state != "OWNER_DECISION_REQUIRED" and case.get("owner_decision_ref") not in (None, ""):
            raise TestCaseCatalogError(f"{case_id} has an unexpected Owner decision reference")
        if target_path.startswith("docs/testing/") and state == "EXISTING_NOT_RUN":
            # Existing docs may be acceptance evidence, but must not be mistaken
            # for executable tests by consumers of the catalogue.
            pass

    missing = family_ids - set(counts)
    undercovered = sorted(family for family in family_ids if counts[family] < 3)
    if missing or undercovered:
        raise TestCaseCatalogError(f"family coverage incomplete: missing={sorted(missing)}, undercovered={undercovered}")

    return {
        "families": len(family_ids),
        "cases": len(cases),
        "fixtures": len(fixtures),
        "owner_blocked": sum(case["state"] == "OWNER_DECISION_REQUIRED" for case in cases),
        "independent_reviews": sum(case["state"] == "INDEPENDENT_REVIEW_REQUIRED" for case in cases),
        "execution_policy": catalog["execution_policy"],
    }


def load_and_validate(
    matrix_path: Path = MATRIX_PATH,
    catalog_path: Path = CATALOG_PATH,
    fixture_path: Path = FIXTURE_PATH,
) -> dict[str, int | str]:
    try:
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        fixtures = json.loads(fixture_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise TestCaseCatalogError(f"cannot read QA metadata: {exc}") from exc
    return validate_payloads(matrix, catalog, fixtures)


def main() -> int:
    try:
        result = load_and_validate()
    except TestCaseCatalogError as exc:
        print(f"TEST_CASE_CATALOG_INVALID: {exc}", file=sys.stderr)
        return 1
    print(
        "TEST_CASE_CATALOG_VALID "
        f"families={result['families']} cases={result['cases']} fixtures={result['fixtures']} "
        f"owner_blocked={result['owner_blocked']} independent_reviews={result['independent_reviews']}"
    )
    print("NO_TESTS_EXECUTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
