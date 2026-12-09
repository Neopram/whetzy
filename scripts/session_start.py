#!/usr/bin/env python3
"""Read-only preflight that reconstructs a Whetzy session from repository state."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Sequence

ACTIVE_CI_STATES = {"queued", "in_progress", "requested", "waiting", "pending"}
REQUIRED_PATHS = (
    "AGENTS.md",
    "CLAUDE.md",
    "docs/PROMPT_CONTROL_TOTAL.md",
    "docs/ORCHESTRATOR.md",
    "docs/SESSION_CHECKPOINT.json",
    "docs/AUTONOMOUS_STATE.md",
    "scripts/session_checkpoint.py",
    "scripts/ledger.py",
)


def _run(command: Sequence[str], cwd: Path, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            list(command), cwd=cwd, text=True, capture_output=True,
            check=False, timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return subprocess.CompletedProcess(list(command), 124, stdout, stderr or "command timed out")



def _deferred_validation_contract(root: Path) -> bool:
    """Accept deferred authoring only when its explicit final gate is valid."""
    manifest = root / "docs" / "testing" / "acceptance-matrix.v1.json"
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    gate = payload.get("final_gate", {})
    return (
        payload.get("execution_policy") == "DEFERRED_UNTIL_FINAL_ACCEPTANCE"
        and gate.get("required") is True
        and gate.get("run_all_suites_on_exact_final_sha") is True
        and gate.get("merge_or_deploy_before_pass") is False
    )

def _git(root: Path, *args: str) -> str:
    result = _run(["git", *args], root)
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout.strip()


def _repo_root() -> Path:
    start = Path(__file__).resolve().parents[1]
    return Path(_git(start, "rev-parse", "--show-toplevel")).resolve()


def _upstream_state(root: Path) -> dict[str, Any] | None:
    result = _run(
        ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}"],
        root,
    )
    if result.returncode:
        return None
    upstream = result.stdout.strip()
    counts = _run(["git", "rev-list", "--left-right", "--count", f"HEAD...{upstream}"], root)
    if counts.returncode:
        return {"ref": upstream, "error": counts.stderr.strip() or "cannot compare upstream"}
    pieces = counts.stdout.split()
    if len(pieces) != 2:
        return {"ref": upstream, "error": f"unexpected rev-list output: {counts.stdout.strip()}"}
    return {"ref": upstream, "ahead": int(pieces[0]), "behind": int(pieces[1])}


def _remote_snapshot(
    root: Path,
    repository: str,
    pr_number: int,
    head_sha: str,
    disabled: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    if disabled:
        return None, "remote check disabled by --no-remote"
    if shutil.which("gh") is None:
        return None, "GitHub CLI 'gh' is not installed; verify PR and CI through the connected GitHub integration"
    pr_result = _run(["gh", "api", f"repos/{repository}/pulls/{pr_number}"], root)
    if pr_result.returncode:
        detail = pr_result.stderr.strip() or pr_result.stdout.strip() or f"exit {pr_result.returncode}"
        return None, f"cannot read PR #{pr_number}: {detail[:500]}"
    try:
        pr = json.loads(pr_result.stdout)
    except json.JSONDecodeError as exc:
        return None, f"invalid PR JSON: {exc}"
    runs_result = _run(
        ["gh", "api", f"repos/{repository}/actions/runs?head_sha={head_sha}&event=pull_request&per_page=10"],
        root,
    )
    if runs_result.returncode:
        detail = runs_result.stderr.strip() or runs_result.stdout.strip() or f"exit {runs_result.returncode}"
        return {"pr": pr, "runs": None}, f"cannot read exact-SHA workflow runs: {detail[:500]}"
    try:
        payload = json.loads(runs_result.stdout)
    except json.JSONDecodeError as exc:
        return {"pr": pr, "runs": None}, f"invalid workflow-runs JSON: {exc}"
    return {"pr": pr, "runs": payload.get("workflow_runs", [])}, None


def classify_state(
    *,
    branch: str,
    expected_branch: str,
    local_head: str,
    dirty_paths: list[str],
    commits_after_checkpoint: list[str],
    upstream: dict[str, Any] | None,
    remote_pr: dict[str, Any] | None,
    runs: list[dict[str, Any]] | None,
    validation_deferred: bool = False,
    deferred_contract_valid: bool = False,
) -> dict[str, Any]:
    blockers: list[str] = []
    warnings: list[str] = []
    if validation_deferred and not deferred_contract_valid:
        blockers.append("deferred validation mode requires the valid final-only acceptance matrix")

    if not branch:
        blockers.append("detached HEAD: there is no active branch")
    elif branch in {"master", "main"}:
        blockers.append(f"protected branch {branch!r}: work must remain on the approved PR branch")
    if expected_branch and branch != expected_branch:
        blockers.append(f"branch mismatch: checkpoint expects {expected_branch!r}, current branch is {branch!r}")
    if dirty_paths:
        blockers.append("working tree is not clean; inspect and preserve all local changes before proceeding")
    if upstream is None:
        warnings.append("no upstream tracking branch is configured")
    elif upstream.get("error"):
        blockers.append(f"cannot compare upstream: {upstream['error']}")
    elif upstream.get("behind", 0) > 0:
        blockers.append(
            f"local branch is behind {upstream.get('ref')} by {upstream['behind']} commit(s); reconcile without reset/force"
        )

    if remote_pr is None:
        warnings.append("remote PR state is unverified")
    else:
        state = remote_pr.get("state")
        merged = remote_pr.get("merged", False)
        remote_head = (remote_pr.get("head") or {}).get("sha")
        if state != "open" or merged:
            blockers.append(f"PR is not open and unmerged (state={state!r}, merged={merged!r})")
        if not remote_head:
            blockers.append("remote PR response has no head SHA")
        elif remote_head != local_head:
            blockers.append(f"local HEAD {local_head} differs from remote PR HEAD {remote_head}")

    if runs is None:
        warnings.append("exact-HEAD CI state is unverified")
        active_runs: list[dict[str, Any]] = []
        exact_runs_found = False
    else:
        exact_runs = [run for run in runs if run.get("head_sha") == local_head]
        exact_runs_found = bool(exact_runs)
        active_runs = [run for run in exact_runs if run.get("status") in ACTIVE_CI_STATES]
        if not exact_runs_found:
            warnings.append("no exact-HEAD pull_request workflow run was found; do not assume dispatch succeeded")

    if blockers:
        status = "STOP"
    elif active_runs:
        status = "WAITING_CI"
    elif commits_after_checkpoint:
        status = "RECONCILIATION_REQUIRED"
    elif remote_pr is None or runs is None:
        status = "REMOTE_UNVERIFIED"
    elif validation_deferred and not exact_runs_found:
        # Skipped CI is not evidence; this is authoring-only.
        status = "VALIDATION_DEFERRED"
    elif not exact_runs_found:
        status = "CI_NOT_FOUND"
    else:
        status = "READY"

    authoring_allowed = status in {"READY", "VALIDATION_DEFERRED"}
    return {
        "status": status,
        "safe_to_edit": authoring_allowed,
        "safe_to_commit_or_push": authoring_allowed,
        "safe_to_merge_or_deploy": False,
        "blockers": blockers,
        "warnings": warnings,
        "active_exact_head_runs": [
            {"id": run.get("id"), "name": run.get("name"), "status": run.get("status")}
            for run in active_runs
        ],
    }


def _collect_ledger(root: Path) -> dict[str, Any]:
    commands = {
        "next": [sys.executable, "scripts/ledger.py", "--json", "next", "--limit", "5"],
        "stats": [sys.executable, "scripts/ledger.py", "--json", "stats"],
        "blocked": [sys.executable, "scripts/ledger.py", "--json", "blocked"],
    }
    output: dict[str, Any] = {}
    errors: list[str] = []
    for key, command in commands.items():
        result = _run(command, root)
        if result.returncode:
            errors.append(f"{key}: {result.stderr.strip() or result.stdout.strip() or result.returncode}")
            output[key] = None
            continue
        try:
            output[key] = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            errors.append(f"{key}: invalid JSON ({exc})")
            output[key] = None
    blocked = output.get("blocked")
    output["blocked_count"] = len(blocked) if isinstance(blocked, list) else None
    output.pop("blocked", None)
    output["errors"] = errors
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-remote", action="store_true", help="skip gh queries; resulting state will not be READY")
    parser.add_argument("--skip-ledger", action="store_true", help="skip ledger queries (diagnostic use only)")
    args = parser.parse_args(argv)

    try:
        root = _repo_root()
        branch = _git(root, "branch", "--show-current")
        head = _git(root, "rev-parse", "HEAD")
        raw_status = _git(root, "status", "--porcelain", "--untracked-files=all")
    except RuntimeError as exc:
        print(json.dumps({"status": "STOP", "safe_to_edit": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 2

    dirty_paths = [line[3:].strip() for line in raw_status.splitlines() if len(line) >= 4]
    resume = _run([sys.executable, "scripts/session_checkpoint.py", "resume"], root)
    if resume.returncode:
        detail = resume.stderr.strip() or resume.stdout.strip() or f"exit {resume.returncode}"
        print(
            json.dumps(
                {
                    "status": "STOP",
                    "safe_to_edit": False,
                    "repository_root": str(root),
                    "branch": branch,
                    "head": head,
                    "working_tree": dirty_paths,
                    "checkpoint_error": detail,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    try:
        checkpoint_resume = json.loads(resume.stdout)
        checkpoint_payload = json.loads((root / "docs/SESSION_CHECKPOINT.json").read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        print(json.dumps({"status": "STOP", "safe_to_edit": False, "checkpoint_error": str(exc)}, indent=2))
        return 2

    expected_branch = str(checkpoint_payload.get("branch", checkpoint_resume.get("branch", "")))
    repository = str(checkpoint_payload.get("repository", "Neopram/whetzy"))
    pr_number = int(checkpoint_payload.get("pr_number", 489))
    upstream = _upstream_state(root)
    remote, remote_error = _remote_snapshot(root, repository, pr_number, head, args.no_remote)
    remote_pr = remote.get("pr") if remote else None
    remote_runs = remote.get("runs") if remote else None

    readiness = classify_state(
        branch=branch,
        expected_branch=expected_branch,
        local_head=head,
        dirty_paths=dirty_paths,
        commits_after_checkpoint=checkpoint_resume.get("commits_after_checkpoint", []),
        upstream=upstream,
        remote_pr=remote_pr,
        runs=remote_runs,
        validation_deferred=checkpoint_payload.get("validation_mode", "final") == "deferred",
        deferred_contract_valid=_deferred_validation_contract(root),
    )

    missing_paths = [path for path in REQUIRED_PATHS if not (root / path).is_file()]
    if missing_paths:
        readiness["blockers"].append("required continuity files are missing: " + ", ".join(missing_paths))
    ledger = None if args.skip_ledger else _collect_ledger(root)
    if ledger and ledger["errors"]:
        readiness["blockers"].append("ledger query failed: " + " | ".join(ledger["errors"]))
    if readiness["blockers"]:
        readiness["status"] = "STOP"
    readiness["safe_to_edit"] = readiness["status"] in {"READY", "VALIDATION_DEFERRED"}
    readiness["safe_to_commit_or_push"] = readiness["safe_to_edit"]
    readiness["safe_to_merge_or_deploy"] = False

    report = {
        "repository": repository,
        "repository_root": str(root),
        "branch": branch,
        "head": head,
        "working_tree": {"clean": not dirty_paths, "paths": dirty_paths},
        "upstream": upstream,
        "checkpoint": checkpoint_resume,
        "checkpoint_payload": {
            "active_task": checkpoint_payload.get("active_task"),
            "substep": checkpoint_payload.get("substep"),
            "next_action": checkpoint_payload.get("next_action"),
            "anchor_sha": checkpoint_payload.get("anchor_sha"),
            "last_ci_run": checkpoint_payload.get("last_ci_run"),
        },
        "remote": {
            "verified": remote is not None and remote_runs is not None,
            "error": remote_error,
            "pr": (
                {
                    "number": remote_pr.get("number"),
                    "state": remote_pr.get("state"),
                    "draft": remote_pr.get("draft"),
                    "merged": remote_pr.get("merged"),
                    "head_sha": (remote_pr.get("head") or {}).get("sha"),
                }
                if remote_pr
                else None
            ),
            "exact_head_runs": (
                [
                    {
                        "id": run.get("id"),
                        "name": run.get("name"),
                        "status": run.get("status"),
                        "conclusion": run.get("conclusion"),
                    }
                    for run in remote_runs
                    if run.get("head_sha") == head
                ]
                if remote_runs is not None
                else None
            ),
        },
        "ledger": ledger,
        **readiness,
        "policy": {
            "merge_allowed": False,
            "production_changes_allowed": False,
            "checkpoint_is_not_approval": True,
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "READY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
