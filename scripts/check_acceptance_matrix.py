#!/usr/bin/env python3
"""Validate the Whetzy final-only acceptance matrix without executing tests."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MATRIX = ROOT / "docs" / "testing" / "acceptance-matrix.v1.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class MatrixValidationError(ValueError):
    """The matrix cannot safely govern final validation."""


def validate_payload(payload: Any) -> dict[str, int | str]:
    if not isinstance(payload, dict):
        raise MatrixValidationError("matrix root must be an object")
    if payload.get("schema_version") != 1 or payload.get("repository") != "Neopram/whetzy":
        raise MatrixValidationError("invalid schema_version or repository")
    if not isinstance(payload.get("baseline_sha"), str) or not SHA_RE.fullmatch(payload["baseline_sha"]):
        raise MatrixValidationError("baseline_sha must be a full lowercase Git SHA")
    if payload.get("execution_policy") != "DEFERRED_UNTIL_FINAL_ACCEPTANCE":
        raise MatrixValidationError("execution_policy must defer all suites until final acceptance")
    if payload.get("case_catalog") != "docs/testing/test-cases.v1.json":
        raise MatrixValidationError("case_catalog must reference the case-level test registry")
    if payload.get("fixture_catalog") != "docs/testing/fixture-catalog.v1.json":
        raise MatrixValidationError("fixture_catalog must reference the synthetic fixture registry")
    if payload.get("test_evidence_schema") != "docs/testing/test-evidence.schema.json":
        raise MatrixValidationError("test_evidence_schema must reference the exact-SHA evidence schema")
    if payload.get("final_evidence_bundle_schema") != "docs/testing/final-evidence-bundle.schema.json":
        raise MatrixValidationError("final_evidence_bundle_schema must reference the frozen final dossier schema")
    gate = payload.get("final_gate")
    if not isinstance(gate, dict):
        raise MatrixValidationError("final_gate must be an object")
    for key in ("required", "run_all_suites_on_exact_final_sha", "independent_review_required", "owner_approval_required", "skipped_checks_are_never_pass"):
        if gate.get(key) is not True:
            raise MatrixValidationError(f"final_gate.{key} must be true")
    if gate.get("merge_or_deploy_before_pass") is not False:
        raise MatrixValidationError("merge_or_deploy_before_pass must be false")
    deferred = payload.get("deferred_mode_contract")
    if not isinstance(deferred, dict):
        raise MatrixValidationError("deferred_mode_contract must be an object")
    if deferred.get("checkpoint_field") != "validation_mode" or deferred.get("checkpoint_value") != "deferred":
        raise MatrixValidationError("checkpoint must explicitly record deferred validation mode")
    if deferred.get("preflight_state") != "VALIDATION_DEFERRED" or deferred.get("construction_commit_suffix") != "[skip ci]":
        raise MatrixValidationError("deferred preflight state or construction suffix invalid")
    forbidden = set(deferred.get("forbidden", []))
    if not {"execute_tests", "trigger_ci", "merge", "deploy", "production_migrations"}.issubset(forbidden):
        raise MatrixValidationError("deferred mode is missing mandatory forbidden operations")
    families = payload.get("families")
    if not isinstance(families, list) or len(families) < 20:
        raise MatrixValidationError("at least 20 test families must be declared")
    seen: set[str] = set()
    for i, family in enumerate(families):
        if not isinstance(family, dict):
            raise MatrixValidationError(f"families[{i}] must be an object")
        for key in ("id", "name", "wave", "risk", "state", "final_execution_gate"):
            value = family.get(key)
            if not isinstance(value, str) or not value.strip():
                raise MatrixValidationError(f"families[{i}].{key} must be non-empty")
        if family["id"] in seen:
            raise MatrixValidationError(f"duplicate family id: {family['id']}")
        seen.add(family["id"])
        for key in ("existing_paths", "planned_cases"):
            values = family.get(key)
            if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
                raise MatrixValidationError(f"families[{i}].{key} must be a non-empty string list")
    return {"families": len(families), "unique_ids": len(seen), "policy": payload["execution_policy"]}


def load_matrix(path: Path = DEFAULT_MATRIX) -> dict[str, int | str]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise MatrixValidationError(f"cannot read {path}: {exc}") from exc
    return validate_payload(payload)


def main() -> int:
    try:
        summary = load_matrix()
    except MatrixValidationError as exc:
        print(f"ACCEPTANCE_MATRIX_INVALID: {exc}", file=sys.stderr)
        return 1
    print(f"ACCEPTANCE_MATRIX_VALID families={summary['families']} unique_ids={summary['unique_ids']} policy={summary['policy']}")
    print("NO_TESTS_EXECUTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
