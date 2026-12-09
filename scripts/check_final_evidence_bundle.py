#!/usr/bin/env python3
"""Validate a frozen, exact-SHA Whetzy acceptance evidence bundle.

This validator is a final-phase gate. It does not execute tests, authenticate
GitHub metadata, approve deployment, merge a PR, or change a remote resource.
Remote workflow evidence must be collected from the trusted GitHub host.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs" / "testing" / "test-cases.v1.json"
BUNDLE_PATH = ROOT / "docs" / "testing" / "final-evidence-bundle.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
PASS_STATUSES = {"PASS"}
NON_PASS_STATUSES = {"NOT_RUN", "FAIL", "SKIP", "BLOCKED", "FLAKY", "NOT_APPLICABLE"}


class FinalEvidenceError(ValueError):
    """Raised when the final evidence bundle cannot support acceptance."""


def _required_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FinalEvidenceError(f"{label} must be a non-empty string")
    return value


def validate_bundle(catalog: Any, bundle: Any) -> dict[str, int | str]:
    if not isinstance(catalog, dict) or not isinstance(bundle, dict):
        raise FinalEvidenceError("catalogue and evidence bundle roots must be objects")
    if catalog.get("repository") != "Neopram/whetzy" or bundle.get("repository") != "Neopram/whetzy":
        raise FinalEvidenceError("repository identity mismatch")
    if bundle.get("schema_version") != 1:
        raise FinalEvidenceError("unsupported evidence bundle schema")
    if bundle.get("validation_mode") != "final" or bundle.get("frozen") is not True:
        raise FinalEvidenceError("bundle must be frozen in final validation mode")

    final_sha = bundle.get("final_sha")
    if not isinstance(final_sha, str) or not SHA_RE.fullmatch(final_sha):
        raise FinalEvidenceError("final_sha must be a full lowercase Git SHA")

    catalogue_cases = catalog.get("cases")
    if not isinstance(catalogue_cases, list) or not catalogue_cases:
        raise FinalEvidenceError("case catalogue is empty or malformed")
    expected: dict[str, dict[str, Any]] = {}
    for case in catalogue_cases:
        if not isinstance(case, dict) or not isinstance(case.get("case_id"), str):
            raise FinalEvidenceError("catalogue contains a malformed case")
        case_id = case["case_id"]
        if case_id in expected:
            raise FinalEvidenceError(f"duplicate catalogue case: {case_id}")
        expected[case_id] = case

    ci_runs = bundle.get("ci_runs")
    if not isinstance(ci_runs, list) or not ci_runs:
        raise FinalEvidenceError("ci_runs must contain at least one exact-SHA successful run")
    runs: dict[int, dict[str, Any]] = {}
    for run in ci_runs:
        if not isinstance(run, dict):
            raise FinalEvidenceError("CI run records must be objects")
        run_id = run.get("run_id")
        if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id < 1:
            raise FinalEvidenceError("workflow run_id must be a positive integer")
        if run_id in runs:
            raise FinalEvidenceError(f"duplicate workflow run_id: {run_id}")
        if run.get("commit_sha") != final_sha:
            raise FinalEvidenceError(f"workflow run {run_id} belongs to another SHA")
        if run.get("conclusion") != "success":
            raise FinalEvidenceError(f"workflow run {run_id} is not successful")
        workflow_name = _required_text(run.get("workflow"), f"workflow run {run_id}.workflow")
        if workflow_name != "CI":
            raise FinalEvidenceError(f"workflow run {run_id} is not the required CI workflow")
        runs[run_id] = run

    evidence = bundle.get("cases")
    if not isinstance(evidence, list):
        raise FinalEvidenceError("cases must be a list of evidence records")
    records: dict[str, dict[str, Any]] = {}
    for record in evidence:
        if not isinstance(record, dict):
            raise FinalEvidenceError("case evidence records must be objects")
        case_id = record.get("case_id")
        if not isinstance(case_id, str) or case_id not in expected:
            raise FinalEvidenceError(f"unknown case evidence reference: {case_id!r}")
        if case_id in records:
            raise FinalEvidenceError(f"duplicate case evidence record: {case_id}")
        records[case_id] = record

    missing = sorted(set(expected) - set(records))
    extra = sorted(set(records) - set(expected))
    if missing or extra:
        raise FinalEvidenceError(f"case evidence coverage mismatch: missing={missing}, extra={extra}")

    reviews = bundle.get("independent_reviews", [])
    if not isinstance(reviews, list):
        raise FinalEvidenceError("independent_reviews must be a list")
    review_by_id: dict[str, dict[str, Any]] = {}
    for review in reviews:
        if not isinstance(review, dict):
            raise FinalEvidenceError("independent review records must be objects")
        review_id = _required_text(review.get("review_id"), "review_id")
        if review_id in review_by_id:
            raise FinalEvidenceError(f"duplicate review_id: {review_id}")
        if review.get("commit_sha") != final_sha:
            raise FinalEvidenceError(f"independent review {review_id} belongs to another SHA")
        if review.get("independent") is not True or review.get("decision") != "APPROVED":
            raise FinalEvidenceError(f"independent review {review_id} is not independently approved")
        _required_text(review.get("reviewer_role"), f"review {review_id}.reviewer_role")
        _required_text(review.get("reference"), f"review {review_id}.reference")
        scope = review.get("case_ids")
        if not isinstance(scope, list) or not scope or not all(
            isinstance(item, str)
            and item in expected
            and expected[item].get("state") == "INDEPENDENT_REVIEW_REQUIRED"
            for item in scope
        ):
            raise FinalEvidenceError(f"review {review_id} must declare valid independent-review case_ids")
        review_by_id[review_id] = review

    decisions = bundle.get("owner_decisions", [])
    if not isinstance(decisions, list):
        raise FinalEvidenceError("owner_decisions must be a list")
    approved_case_decisions: set[str] = set()
    seen_decision_ids: set[str] = set()
    for decision in decisions:
        if not isinstance(decision, dict):
            raise FinalEvidenceError("owner decision records must be objects")
        if decision.get("commit_sha") != final_sha or decision.get("approved") is not True:
            raise FinalEvidenceError("Owner decisions must be approved and bound to the final SHA")
        decision_id = _required_text(decision.get("decision_id"), "decision_id")
        if decision_id in seen_decision_ids:
            raise FinalEvidenceError(f"duplicate Owner decision id: {decision_id}")
        seen_decision_ids.add(decision_id)
        _required_text(decision.get("reference"), "Owner decision reference")
        if decision.get("approver_role") != "Owner":
            raise FinalEvidenceError("reserved decisions require the Owner role")
        case_ids = decision.get("case_ids")
        if not isinstance(case_ids, list) or not case_ids or not all(
            isinstance(item, str)
            and item in expected
            and expected[item].get("state") == "OWNER_DECISION_REQUIRED"
            for item in case_ids
        ):
            raise FinalEvidenceError("Owner decision must name valid Owner-blocked catalogue case_ids")
        approved_case_decisions.update(case_ids)

    status_counts: Counter[str] = Counter()
    automated_count = 0
    reviewed_count = 0
    for case_id, record in records.items():
        case = expected[case_id]
        status = record.get("status")
        if not isinstance(status, str):
            raise FinalEvidenceError(f"{case_id} status must be a string")
        if status not in PASS_STATUSES:
            if status in NON_PASS_STATUSES:
                raise FinalEvidenceError(f"{case_id} has non-accepted status {status}")
            raise FinalEvidenceError(f"{case_id} has unknown status {status!r}")
        status_counts[status] += 1
        if record.get("commit_sha") != final_sha:
            raise FinalEvidenceError(f"{case_id} evidence belongs to another SHA")

        verification_type = record.get("verification_type")
        execution_status = record.get("execution_status")
        if verification_type == "automated":
            if execution_status != "EXECUTED":
                raise FinalEvidenceError(f"{case_id} automated evidence must be EXECUTED")
            _required_text(record.get("command"), f"{case_id}.command")
            run_id = record.get("workflow_run_id")
            if isinstance(run_id, bool) or not isinstance(run_id, int) or run_id not in runs:
                raise FinalEvidenceError(f"{case_id} must reference a successful exact-SHA CI run")
            automated_count += 1
        elif verification_type == "independent_review":
            if execution_status != "REVIEWED":
                raise FinalEvidenceError(f"{case_id} review evidence must be REVIEWED")
            review_id = _required_text(record.get("review_id"), f"{case_id}.review_id")
            review = review_by_id.get(review_id)
            if review is None or case_id not in review.get("case_ids", []):
                raise FinalEvidenceError(f"{case_id} lacks a scoped independent review")
            if case.get("state") != "INDEPENDENT_REVIEW_REQUIRED":
                raise FinalEvidenceError(f"{case_id} uses independent review without that gate")
            reviewed_count += 1
        elif verification_type == "operational":
            if execution_status != "EXECUTED":
                raise FinalEvidenceError(f"{case_id} operational evidence must be EXECUTED")
            _required_text(record.get("command"), f"{case_id}.command")
            artifacts = record.get("artifacts")
            if not isinstance(artifacts, list) or not artifacts:
                raise FinalEvidenceError(f"{case_id} operational evidence needs artifacts")
        else:
            raise FinalEvidenceError(f"{case_id} has invalid verification_type {verification_type!r}")

        if case.get("state") == "INDEPENDENT_REVIEW_REQUIRED":
            if verification_type != "independent_review":
                raise FinalEvidenceError(f"{case_id} requires independent review")
        if case.get("state") == "OWNER_DECISION_REQUIRED" and case_id not in approved_case_decisions:
            raise FinalEvidenceError(f"{case_id} lacks an exact-SHA Owner decision")

    if len(status_counts) != 1 or status_counts.get("PASS") != len(expected):
        raise FinalEvidenceError("all catalogue cases must have PASS on the same final SHA")

    blockers = bundle.get("open_blockers")
    if not isinstance(blockers, list) or blockers:
        raise FinalEvidenceError("open_blockers must be an empty list")

    owner_approval = bundle.get("owner_approval")
    if not isinstance(owner_approval, dict):
        raise FinalEvidenceError("owner_approval record is required")
    if owner_approval.get("commit_sha") != final_sha or owner_approval.get("approved") is not True:
        raise FinalEvidenceError("Owner approval must be explicit and bound to the final SHA")
    if owner_approval.get("approver_role") != "Owner":
        raise FinalEvidenceError("final approval must be made by the Owner")
    _required_text(owner_approval.get("reference"), "owner_approval.reference")

    # This report is evidence completeness only. It never authorizes or performs
    # merge, deployment, payment activation or production operations.
    return {
        "cases": len(expected),
        "automated": automated_count,
        "independent_reviews": reviewed_count,
        "successful_ci_runs": len(runs),
        "owner_decisions": len(approved_case_decisions),
        "verdict": "ACCEPTANCE_EVIDENCE_COMPLETE_NO_DEPLOY",
    }


def load_and_validate(
    catalog_path: Path = CATALOG_PATH,
    bundle_path: Path = BUNDLE_PATH,
) -> dict[str, int | str]:
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FinalEvidenceError(f"cannot read final evidence inputs: {exc}") from exc
    return validate_bundle(catalog, bundle)


def main() -> int:
    try:
        result = load_and_validate()
    except FinalEvidenceError as exc:
        print(f"FINAL_EVIDENCE_INVALID: {exc}", file=sys.stderr)
        return 1
    print(
        f"{result['verdict']} cases={result['cases']} automated={result['automated']} "
        f"reviews={result['independent_reviews']} ci_runs={result['successful_ci_runs']} "
        f"owner_decisions={result['owner_decisions']}"
    )
    print("NO_MERGE_OR_DEPLOY_PERFORMED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
