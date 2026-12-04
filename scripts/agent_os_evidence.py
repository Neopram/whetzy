#!/usr/bin/env python3
"""WAOS Generation 4: exact-SHA evidence bundle and release-readiness gate."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

SHA40 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def safe_path(value: Any) -> str:
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("evidence path must be a non-empty string")
    if "\\" in value or value.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", value):
        raise ValueError("evidence path must be relative POSIX")
    if any(part in {"", ".", ".."} for part in value.split("/")):
        raise ValueError("evidence path traversal or ambiguous component")
    return str(PurePosixPath(value))


def verify_bundle(bundle: dict[str, Any], *, root: Path | None = None) -> dict[str, Any]:
    """Evaluate an evidence bundle. Never executes, approves or publishes anything."""
    errors: list[str] = []
    required = {
        "schema_version", "bundle_id", "target_repo", "branch", "commit_sha",
        "ci_runs", "test_results", "evidence", "claims", "approvals", "open_findings",
    }
    if not isinstance(bundle, dict) or set(bundle) != required:
        return {"decision": "BLOCKED", "errors": ["invalid bundle keys"], "ready": False}
    if bundle["schema_version"] != "1.0.0":
        errors.append("unsupported evidence schema")
    if not isinstance(bundle["bundle_id"], str) or not SLUG.fullmatch(bundle["bundle_id"]):
        errors.append("invalid bundle_id")
    if bundle["target_repo"] != "Neopram/whetzy":
        errors.append("unsupported target repository")
    if not isinstance(bundle["branch"], str) or not bundle["branch"].strip():
        errors.append("branch is required")
    commit_sha = bundle["commit_sha"]
    if not isinstance(commit_sha, str) or not SHA40.fullmatch(commit_sha):
        errors.append("commit_sha must be an exact 40-character SHA")

    ci_runs = bundle["ci_runs"]
    if not isinstance(ci_runs, list) or not ci_runs:
        errors.append("at least one CI run is required")
        ci_runs = []
    ci_ids: set[str] = set()
    for run in ci_runs:
        if not isinstance(run, dict):
            errors.append("malformed CI run record")
            continue
        run_id = str(run.get("id", ""))
        if not run_id or run_id in ci_ids:
            errors.append("missing or duplicate CI run id")
        ci_ids.add(run_id)
        if run.get("head_sha") != commit_sha:
            errors.append(f"CI run {run_id} is not bound to the exact commit SHA")
        if run.get("status") != "completed" or run.get("conclusion") != "success":
            errors.append(f"CI run {run_id} is not successful and completed")

    tests = bundle["test_results"]
    if not isinstance(tests, list) or not tests:
        errors.append("at least one test result is required")
        tests = []
    test_ids: set[str] = set()
    for result in tests:
        if not isinstance(result, dict):
            errors.append("malformed test result")
            continue
        test_id = str(result.get("id", ""))
        if not test_id or test_id in test_ids:
            errors.append("missing or duplicate test result id")
        test_ids.add(test_id)
        if result.get("commit_sha") != commit_sha or result.get("result") != "passed":
            errors.append(f"test result {test_id} is not a pass on the exact commit SHA")

    evidence = bundle["evidence"]
    if not isinstance(evidence, list):
        errors.append("evidence must be a list")
        evidence = []
    evidence_ids: set[str] = set()
    for item in evidence:
        if not isinstance(item, dict):
            errors.append("malformed evidence record")
            continue
        evidence_id = item.get("id")
        if not isinstance(evidence_id, str) or not evidence_id or evidence_id in evidence_ids:
            errors.append("missing or duplicate evidence id")
            continue
        evidence_ids.add(evidence_id)
        if item.get("commit_sha") != commit_sha:
            errors.append(f"evidence {evidence_id} is not bound to the exact commit SHA")
        kind = item.get("kind")
        locator = item.get("locator")
        if kind == "ci_run":
            if str(locator) not in ci_ids:
                errors.append(f"evidence {evidence_id} references an unknown CI run")
        elif kind == "test_result":
            if str(locator) not in test_ids:
                errors.append(f"evidence {evidence_id} references an unknown test result")
        elif kind == "independent_review":
            approvals = bundle.get("approvals", {})
            if not isinstance(approvals, dict) or locator != approvals.get("review_id"):
                errors.append(f"evidence {evidence_id} references an unknown independent review")
        elif kind == "repo_file":
            try:
                relative = safe_path(locator)
                if not isinstance(item.get("sha256"), str) or not SHA256.fullmatch(item["sha256"]):
                    errors.append(f"evidence {evidence_id} has an invalid file digest")
                elif root is not None:
                    root_resolved = root.resolve()
                    file_path = (root_resolved / relative).resolve()
                    if root_resolved not in file_path.parents or not file_path.is_file():
                        errors.append(f"evidence {evidence_id} file is missing or outside verification root")
                    elif hashlib.sha256(file_path.read_bytes()).hexdigest() != item["sha256"]:
                        errors.append(f"evidence {evidence_id} file digest mismatch")
            except (ValueError, OSError) as exc:
                errors.append(f"evidence {evidence_id}: {exc}")
        else:
            errors.append(f"evidence {evidence_id} has an unsupported kind")

    claims = bundle["claims"]
    if not isinstance(claims, list) or not claims:
        errors.append("at least one evidence-backed claim is required")
        claims = []
    claim_ids: set[str] = set()
    for claim in claims:
        if not isinstance(claim, dict):
            errors.append("malformed claim")
            continue
        claim_id = claim.get("id")
        if not isinstance(claim_id, str) or not SLUG.fullmatch(claim_id) or claim_id in claim_ids:
            errors.append("missing or duplicate claim id")
        claim_ids.add(str(claim_id))
        if not isinstance(claim.get("statement"), str) or len(claim["statement"]) < 20:
            errors.append(f"claim {claim_id} has no substantive statement")
        if claim.get("classification") not in {"fact", "inference", "hypothesis", "unknown"}:
            errors.append(f"claim {claim_id} has an invalid classification")
        refs = claim.get("evidence_refs")
        if not isinstance(refs, list) or not refs:
            errors.append(f"claim {claim_id} has no supporting evidence")
        elif any(not isinstance(ref, str) or ref not in evidence_ids for ref in refs):
            errors.append(f"claim {claim_id} references missing evidence")

    approvals = bundle["approvals"]
    if not isinstance(approvals, dict):
        errors.append("approval contract is missing")
    else:
        if approvals.get("owner_approved") is not True:
            errors.append("owner approval is missing")
        if approvals.get("independent_reviewed") is not True:
            errors.append("independent review is missing")
        if approvals.get("reviewer_role") != "independent-reviewer":
            errors.append("review must be performed by the independent-reviewer role")
        if approvals.get("reviewed_sha") != commit_sha:
            errors.append("independent review is not bound to the exact commit SHA")
        if not isinstance(approvals.get("review_id"), str) or not approvals["review_id"]:
            errors.append("review_id is required")
    if not isinstance(bundle["open_findings"], int) or isinstance(bundle["open_findings"], bool) or bundle["open_findings"] != 0:
        errors.append("open findings must be zero")

    report = {
        "gate_version": "4.0.0",
        "bundle_id": bundle["bundle_id"],
        "target_repo": bundle["target_repo"],
        "commit_sha": commit_sha,
        "decision": "READY" if not errors else "BLOCKED",
        "ready": not errors,
        "execution_enabled": False,
        "claims_checked": len(claims),
        "evidence_checked": len(evidence),
        "ci_runs_checked": len(ci_runs),
        "test_results_checked": len(tests),
        "errors": errors,
    }
    report["report_hash"] = sha256_text(canonical_json(report))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True)
    parser.add_argument("--root")
    args = parser.parse_args()
    try:
        bundle = json.loads(Path(args.bundle).read_text(encoding="utf-8"))
        root = Path(args.root) if args.root else None
        report = verify_bundle(bundle, root=root)
        print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
        return 0 if report["ready"] else 2
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
