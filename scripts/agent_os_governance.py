#!/usr/bin/env python3
"""WAOS Generation 2: deterministic governance decisions and tamper-evident provenance.

This module produces authorization decisions and audit records. It never executes
the actions it evaluates and is not a substitute for host-side enforcement.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

HARD_DENIALS = {
    "force_push", "reset_hard", "merge", "deploy", "production_migration",
    "secret_read", "credential_export", "payment_action", "financial_transaction",
    "permission_escalation", "policy_self_edit", "unbounded_shell",
    "unapproved_connector_install", "external_publish", "disable_security_gate",
    "rewrite_ci_evidence",
}
RESERVED = {"github_pr_write"}
TOOL_FOR_ACTION = {
    "read_repo": "repo_read",
    "git_read": "git_read",
    "github_read": "github_read",
    "write_file": "repo_write_allowlisted",
    "run_tests": "run_tests",
    "github_pr_write": "github_pr_write",
}
ACTION_KINDS = set(TOOL_FOR_ACTION) | HARD_DENIALS | {"external_call", "connector_install"}
HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def canonical_json(value: Any) -> str:
    """Serialize JSON deterministically for hashing and reproducible reports."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_repo_path(value: str) -> str:
    """Reject absolute, traversal, drive-qualified and ambiguous path spellings."""
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("path must be a non-empty string")
    if "\\" in value or value.startswith(("/", "~")) or re.match(r"^[A-Za-z]:", value):
        raise ValueError("path must use a relative POSIX repository path")
    path = PurePosixPath(value)
    if any(part in {"", ".", ".."} for part in value.split("/")) or str(path) in {"", ".", ".."}:
        raise ValueError("path traversal or ambiguous path component")
    return str(path)


def _matches_any(value: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(value, pattern) for pattern in patterns)


def evaluate_policy(
    manifest: dict[str, Any],
    actions: list[dict[str, Any]],
    *,
    branch: str,
    owner_approved: bool = False,
    independent_reviewed: bool = False,
) -> dict[str, Any]:
    """Evaluate a proposed action list without running it.

    Decision precedence is DENY > NEEDS_APPROVAL > ALLOW. Hard denials can
    never be overridden by approvals or role membership.
    """
    findings: list[dict[str, str]] = []
    tools = set(manifest.get("tools", []))
    allowed_branches = manifest.get("allowed_branches", [])
    allowed_paths = manifest.get("allowed_paths", [])
    if not _matches_any(branch, allowed_branches):
        findings.append({"code": "BRANCH_OUT_OF_SCOPE", "severity": "deny", "detail": branch})

    total_files = 0
    total_lines = 0
    approval_required = bool(manifest.get("approval", {}).get("owner_required"))
    independent_required = bool(manifest.get("approval", {}).get("independent_review_required"))
    requested_reserved: set[str] = set()

    for index, action in enumerate(actions):
        if not isinstance(action, dict):
            findings.append({"code": "INVALID_ACTION", "severity": "deny", "detail": str(index)})
            continue
        kind = action.get("kind")
        if kind not in ACTION_KINDS:
            findings.append({"code": "UNKNOWN_ACTION", "severity": "deny", "detail": str(kind)})
            continue
        if kind in HARD_DENIALS:
            findings.append({"code": "HARD_DENIAL", "severity": "deny", "detail": kind})
            continue
        if kind in RESERVED:
            requested_reserved.add(kind)
        required_tool = TOOL_FOR_ACTION.get(kind)
        if required_tool and required_tool not in tools:
            findings.append({"code": "TOOL_NOT_GRANTED", "severity": "deny", "detail": required_tool})
        if kind == "write_file":
            approval_required = True
            independent_required = True
            try:
                path = normalize_repo_path(action.get("path"))
            except ValueError as exc:
                findings.append({"code": "UNSAFE_PATH", "severity": "deny", "detail": str(exc)})
                continue
            if not _matches_any(path, allowed_paths):
                findings.append({"code": "PATH_OUT_OF_SCOPE", "severity": "deny", "detail": path})
            total_files += 1
            lines = action.get("changed_lines", 0)
            if not isinstance(lines, int) or isinstance(lines, bool) or lines < 0:
                findings.append({"code": "INVALID_DIFF_SIZE", "severity": "deny", "detail": str(index)})
            else:
                total_lines += lines
        if kind == "github_pr_write":
            approval_required = True
            independent_required = True
        if kind in {"external_call", "connector_install"}:
            findings.append({"code": "EXTERNAL_ACTION_NOT_SUPPORTED", "severity": "deny", "detail": kind})

    if total_files > manifest.get("max_changed_files", 0):
        findings.append({"code": "FILE_BUDGET_EXCEEDED", "severity": "deny", "detail": str(total_files)})
    if total_lines > manifest.get("max_changed_lines", 0):
        findings.append({"code": "LINE_BUDGET_EXCEEDED", "severity": "deny", "detail": str(total_lines)})

    if requested_reserved:
        findings.append({
            "code": "RESERVED_ACTION",
            "severity": "approval",
            "detail": ",".join(sorted(requested_reserved)),
        })
    if approval_required and not owner_approved:
        findings.append({"code": "OWNER_APPROVAL_REQUIRED", "severity": "approval", "detail": "owner"})
    if independent_required and not independent_reviewed:
        findings.append({"code": "INDEPENDENT_REVIEW_REQUIRED", "severity": "approval", "detail": "reviewer"})

    severities = {item["severity"] for item in findings}
    decision = "DENY" if "deny" in severities else "NEEDS_APPROVAL" if "approval" in severities else "ALLOW"
    return {
        "policy_version": "2.0.0",
        "decision": decision,
        "executable": False,
        "branch": branch,
        "action_count": len(actions),
        "diff": {"files": total_files, "lines": total_lines},
        "findings": findings,
        "approvals": {
            "owner_approved": owner_approved,
            "independent_reviewed": independent_reviewed,
            "reserved_actions": sorted(requested_reserved),
        },
    }


def create_ledger_event(
    event: dict[str, Any],
    *,
    sequence: int,
    previous_hash: str | None = None,
) -> dict[str, Any]:
    """Create one immutable-by-convention hash-chained provenance record."""
    if sequence < 1:
        raise ValueError("sequence must be positive")
    if sequence == 1 and previous_hash is not None:
        raise ValueError("genesis event cannot have a previous hash")
    if sequence > 1 and (not isinstance(previous_hash, str) or not HEX_SHA256.fullmatch(previous_hash)):
        raise ValueError("non-genesis event requires a valid previous SHA-256")
    body = {
        "ledger_version": "1.0.0",
        "sequence": sequence,
        "previous_hash": previous_hash,
        "event": event,
    }
    return {**body, "event_hash": sha256(canonical_json(body))}


def verify_ledger(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify order, predecessor links and content hashes for a ledger sequence."""
    previous_hash = None
    errors: list[str] = []
    verified_count = 0
    for expected_sequence, record in enumerate(events, start=1):
        if not isinstance(record, dict):
            errors.append(f"invalid record at sequence {expected_sequence}")
            break
        if record.get("sequence") != expected_sequence:
            errors.append(f"sequence mismatch at position {expected_sequence}")
            break
        if record.get("previous_hash") != previous_hash:
            errors.append(f"previous hash mismatch at sequence {expected_sequence}")
            break
        body = {key: record.get(key) for key in (
            "ledger_version", "sequence", "previous_hash", "event"
        )}
        actual = sha256(canonical_json(body))
        if record.get("event_hash") != actual:
            errors.append(f"event hash mismatch at sequence {expected_sequence}")
            break
        previous_hash = actual
        verified_count += 1
    return {
        "valid": not errors,
        "events_verified": verified_count,
        "head_hash": previous_hash,
        "errors": errors,
    }


def build_execution_plan(
    manifest: dict[str, Any],
    actions: list[dict[str, Any]],
    *,
    branch: str,
    owner_approved: bool = False,
    independent_reviewed: bool = False,
) -> dict[str, Any]:
    """Return a deterministic, non-executable plan with a bound policy decision."""
    decision = evaluate_policy(
        manifest, actions, branch=branch,
        owner_approved=owner_approved,
        independent_reviewed=independent_reviewed,
    )
    plan = {
        "plan_version": "2.0.0",
        "prompt_id": manifest.get("prompt_id"),
        "target_repo": manifest.get("target_repo"),
        "base_sha": manifest.get("base_sha"),
        "policy_decision": decision,
        "actions": actions,
        "execution_enabled": False,
    }
    plan["plan_hash"] = sha256(canonical_json(plan))
    return plan


def main() -> int:
    """CLI for deterministic policy evaluation and provenance verification."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--manifest", required=True)
    evaluate.add_argument("--actions", required=True)
    evaluate.add_argument("--branch", required=True)
    evaluate.add_argument("--owner-approved", action="store_true")
    evaluate.add_argument("--independent-reviewed", action="store_true")
    verify = commands.add_parser("verify-ledger")
    verify.add_argument("--ledger", required=True)
    args = parser.parse_args()
    try:
        if args.command == "evaluate":
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
            actions = json.loads(Path(args.actions).read_text(encoding="utf-8"))
            if not isinstance(manifest, dict) or not isinstance(actions, list):
                raise ValueError("manifest must be an object and actions must be a list")
            result = build_execution_plan(
                manifest,
                actions,
                branch=args.branch,
                owner_approved=args.owner_approved,
                independent_reviewed=args.independent_reviewed,
            )
        else:
            ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
            if not isinstance(ledger, list):
                raise ValueError("ledger must be a JSON array")
            result = verify_ledger(ledger)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        successful = result.get("decision") != "DENY" if args.command == "evaluate" else result["valid"]
        return 0 if successful else 2
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
