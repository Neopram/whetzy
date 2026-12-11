#!/usr/bin/env python3
"""Persist and validate the exact execution cursor for a Whetzy work session.

The checkpoint complements (and never replaces) AUTONOMOUS_STATE.md:
- the ledger owns task status, priorities, acceptance criteria and human blockers;
- this file owns the active session's task, substep, evidence and next action.

Only a feature branch may be checkpointed. This script never switches branches,
resets files, merges, pushes or deploys anything.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_CHECKPOINT = Path("docs/SESSION_CHECKPOINT.json")
EXPECTED_REPOSITORY = "Neopram/whetzy"
DEFAULT_PR = 516
SCHEMA_VERSION = 1
COMMIT_MESSAGE = "chore: checkpoint Whetzy session continuity"
STATUSES = {"in_progress", "blocked", "completed"}
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class CheckpointError(RuntimeError):
    """An actionable checkpoint or repository validation error."""


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args], cwd=root, text=True, capture_output=True, check=False
    )
    if check and result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise CheckpointError(f"git {' '.join(args)} failed: {detail}")
    return result


def _repo_root(start: Path | None = None) -> Path:
    result = _git(start or Path.cwd(), "rev-parse", "--show-toplevel")
    return Path(result.stdout.strip()).resolve()


def _current_branch(root: Path) -> str:
    branch = _git(root, "branch", "--show-current").stdout.strip()
    if not branch:
        raise CheckpointError("Detached HEAD: switch to the assigned feature branch before checkpointing.")
    if branch in {"master", "main"}:
        raise CheckpointError(f"Refusing to checkpoint protected branch {branch!r}; use the assigned PR branch.")
    return branch


def _head(root: Path) -> str:
    sha = _git(root, "rev-parse", "HEAD").stdout.strip().lower()
    if not SHA_RE.fullmatch(sha):
        raise CheckpointError(f"Git returned an invalid HEAD SHA: {sha!r}")
    return sha


def _status_paths(root: Path, checkpoint_path: Path) -> list[str]:
    raw = _git(root, "status", "--porcelain", "--untracked-files=all").stdout
    checkpoint_rel = checkpoint_path.as_posix()
    paths: list[str] = []
    for line in raw.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        for part in path.split(" -> "):
            normalized = part.strip().replace("\\", "/")
            if normalized != checkpoint_rel:
                paths.append(normalized)
    return sorted(set(paths))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise CheckpointError(
            f"Checkpoint not found at {path.as_posix()}. Start with the save command after identifying the exact task."
        )
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CheckpointError(f"Cannot read checkpoint {path}: {exc}") from exc
    validate_payload(payload)
    return payload


def validate_payload(payload: Any) -> None:
    if not isinstance(payload, dict):
        raise CheckpointError("Checkpoint root must be a JSON object.")
    required = {
        "schema_version", "repository", "pr_number", "branch", "status",
        "active_task", "substep", "next_action", "anchor_sha", "created_at",
        "updated_at", "completed_steps", "pending_actions", "changed_paths",
        "uncommitted_paths", "verification", "last_ci_run", "owner_note",
    }
    missing = sorted(required - payload.keys())
    if missing:
        raise CheckpointError(f"Checkpoint is missing required fields: {', '.join(missing)}")
    if type(payload["schema_version"]) is not int or payload["schema_version"] != SCHEMA_VERSION:
        raise CheckpointError(f"Unsupported checkpoint schema {payload['schema_version']!r}; expected {SCHEMA_VERSION}.")
    if payload["repository"] != EXPECTED_REPOSITORY:
        raise CheckpointError(f"Unexpected repository {payload['repository']!r}.")
    if type(payload["pr_number"]) is not int or payload["pr_number"] <= 0:
        raise CheckpointError("pr_number must be a positive integer.")
    for field in ("branch", "active_task", "substep", "next_action", "created_at", "updated_at"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise CheckpointError(f"{field} must be a non-empty string.")
    if payload["branch"] in {"master", "main"}:
        raise CheckpointError("Checkpoint cannot target master/main.")
    if payload["status"] not in STATUSES:
        raise CheckpointError(f"status must be one of {sorted(STATUSES)}.")
    if not isinstance(payload["anchor_sha"], str) or not SHA_RE.fullmatch(payload["anchor_sha"]):
        raise CheckpointError("anchor_sha must be a full 40-character Git SHA.")
    for field in ("completed_steps", "pending_actions", "changed_paths", "uncommitted_paths", "verification"):
        value = payload[field]
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise CheckpointError(f"{field} must be an array of strings.")
    last_ci = payload["last_ci_run"]
    if last_ci is not None and not isinstance(last_ci, dict):
        raise CheckpointError("last_ci_run must be null or an object.")
    if not isinstance(payload["owner_note"], str):
        raise CheckpointError("owner_note must be a string.")
    validation_mode = payload.get("validation_mode", "final")
    if validation_mode not in {"final", "deferred"}:
        raise CheckpointError("validation_mode must be 'final' or 'deferred'.")


def _atomic_json_write(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    ) as handle:
        temp_path = Path(handle.name)
        handle.write(content)
        handle.flush()
    temp_path.replace(path)


def _dedupe(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value.strip() for value in values if value.strip()))


def cmd_validate(args: argparse.Namespace) -> int:
    payload = _load(Path(args.file))
    print(
        f"CHECKPOINT_SCHEMA_PASS schema={payload['schema_version']} "
        f"branch={payload['branch']} task={payload['active_task']}"
    )
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    root = _repo_root()
    branch = _current_branch(root)
    head = _head(root)
    path = (root / args.file).resolve()
    relative_path = path.relative_to(root).as_posix()

    existing: dict[str, Any] | None = None
    if path.exists():
        existing = _load(path)
        if existing["branch"] != branch:
            raise CheckpointError(
                f"Current branch {branch!r} differs from checkpoint branch {existing['branch']!r}; inspect before changing it."
            )

    dirty_paths = _status_paths(root, Path(relative_path))
    if dirty_paths and not args.allow_dirty:
        preview = ", ".join(dirty_paths[:12])
        suffix = " …" if len(dirty_paths) > 12 else ""
        raise CheckpointError(
            "Uncommitted files exist outside the checkpoint: " + preview + suffix
            + ". Commit the code first, or use --allow-dirty to record that these local edits are not recoverable from Git."
        )

    now = _utc_now()
    created_at = existing["created_at"] if existing else now
    completed = list(existing["completed_steps"]) if existing else []
    pending = list(existing["pending_actions"]) if existing else []
    verification = list(existing["verification"]) if existing else []
    completed.extend(args.completed or [])
    if args.pending is not None:
        pending = list(args.pending)
    if args.clear_pending:
        pending = []
    verification.extend(args.verification or [])

    ci_run = existing["last_ci_run"] if existing else None
    if args.ci_run is not None:
        ci_run = {
            "run_id": args.ci_run,
            "associated_head_sha": head,
            "observed_status": args.ci_status,
        }

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "repository": EXPECTED_REPOSITORY,
        "pr_number": args.pr_number,
        "branch": branch,
        "status": args.status,
        "active_task": args.task,
        "substep": args.substep,
        "next_action": args.next_action,
        "anchor_sha": head,
        "created_at": created_at,
        "updated_at": now,
        "completed_steps": _dedupe(completed),
        "pending_actions": _dedupe(pending),
        "changed_paths": _dedupe((existing or {}).get("changed_paths", []) + (args.changed_path or [])),
        "uncommitted_paths": dirty_paths,
        "verification": _dedupe(verification),
        "last_ci_run": ci_run,
        "owner_note": args.owner_note if args.owner_note is not None else (existing or {}).get("owner_note", ""),
        "validation_mode": args.validation_mode or (existing or {}).get("validation_mode", "final"),
    }
    validate_payload(payload)
    _atomic_json_write(path, payload)

    if args.commit:
        _git(root, "add", "--", relative_path)
        commit = _git(root, "commit", "--only", "-m", COMMIT_MESSAGE, "--", relative_path, check=False)
        if commit.returncode != 0:
            detail = commit.stderr.strip() or commit.stdout.strip()
            raise CheckpointError(
                f"Checkpoint file was written but its dedicated commit failed: {detail}. "
                f"Inspect git status and commit only {relative_path}."
            )
        commit_sha = _git(root, "log", "-1", "--format=%H", "--", relative_path).stdout.strip()
        print(f"CHECKPOINT_COMMITTED {commit_sha}")
    else:
        print("CHECKPOINT_WRITTEN_NOT_COMMITTED")

    print(json.dumps({
        "branch": branch,
        "anchor_sha": head,
        "status": args.status,
        "active_task": args.task,
        "substep": args.substep,
        "next_action": args.next_action,
        "uncommitted_paths": dirty_paths,
        "committed": bool(args.commit),
        "checkpoint_path": relative_path,
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    root = _repo_root()
    payload = _load(root / args.file)
    branch = _current_branch(root)
    head = _head(root)
    if branch != payload["branch"]:
        raise CheckpointError(
            f"STOP: current branch {branch!r} differs from checkpoint branch {payload['branch']!r}. "
            "Do not switch/reset automatically; inspect PR and branch first."
        )
    ancestor = _git(root, "merge-base", "--is-ancestor", payload["anchor_sha"], head, check=False)
    if ancestor.returncode != 0:
        raise CheckpointError(
            "STOP: checkpoint anchor is not an ancestor of current HEAD. The branch was rewritten or diverged; reconcile manually."
        )

    rel = Path(args.file).as_posix()
    dirty_paths = _status_paths(root, Path(rel))
    checkpoint_commit = _git(root, "log", "-1", "--format=%H", "--", rel).stdout.strip()
    commits_after_checkpoint: list[str] = []
    if checkpoint_commit:
        raw_log = _git(root, "log", "--format=%h %s", f"{checkpoint_commit}..{head}").stdout
        commits_after_checkpoint = [line for line in raw_log.splitlines() if line.strip()]

    report = {
        "result": "RESUME_OK",
        "repository": payload["repository"],
        "pr_number": payload["pr_number"],
        "branch": branch,
        "current_head": head,
        "checkpoint_anchor_sha": payload["anchor_sha"],
        "checkpoint_commit_sha": checkpoint_commit or None,
        "commits_after_checkpoint": commits_after_checkpoint,
        "status": payload["status"],
        "active_task": payload["active_task"],
        "substep": payload["substep"],
        "completed_steps": payload["completed_steps"],
        "pending_actions": payload["pending_actions"],
        "next_action": payload["next_action"],
        "last_ci_run": payload["last_ci_run"],
        "verification": payload["verification"],
        "changed_paths": payload["changed_paths"],
        "uncommitted_paths_recorded_at_checkpoint": payload["uncommitted_paths"],
        "current_uncommitted_paths": dirty_paths,
        "owner_note": payload["owner_note"],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if dirty_paths:
        print(
            "WARNING: current worktree has uncommitted paths. They are not recoverable from the remote branch until committed.",
            file=sys.stderr,
        )
    if commits_after_checkpoint:
        print(
            "WARNING: commits exist after the checkpoint file commit. Inspect them before continuing the recorded substep.",
            file=sys.stderr,
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", default=DEFAULT_CHECKPOINT.as_posix(), help="checkpoint path relative to the repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", help="validate JSON schema without requiring Git metadata")
    sub.add_parser("resume", help="verify branch/anchor and print the precise continuation point")
    save = sub.add_parser("save", help="atomically write a checkpoint; optionally commit only this file")
    save.add_argument("--task", required=True, help="ledger task ID or approved workstream")
    save.add_argument("--substep", required=True, help="exact step reached; do not use a vague phase name")
    save.add_argument("--next-action", required=True, help="one concrete command/action to execute next")
    save.add_argument("--status", choices=sorted(STATUSES), default="in_progress")
    save.add_argument("--pr-number", type=int, default=DEFAULT_PR)
    save.add_argument("--validation-mode", choices=["final", "deferred"], help="defer validation until final acceptance")
    save.add_argument("--completed", action="append", help="completed checkpoint step; repeatable")
    save.add_argument("--pending", action="append", help="replace pending actions; repeatable")
    save.add_argument("--clear-pending", action="store_true", help="clear the prior pending-action list")
    save.add_argument("--changed-path", action="append", help="changed path to retain in the handoff; repeatable")
    save.add_argument("--verification", action="append", help="test/check result and exact evidence reference; repeatable")
    save.add_argument("--ci-run", help="latest GitHub Actions workflow run ID")
    save.add_argument("--ci-status", choices=["queued", "in_progress", "success", "failure", "cancelled", "unknown"], default="unknown", help="observed state of --ci-run")
    save.add_argument("--owner-note", help="decision or unresolved owner dependency")
    save.add_argument("--allow-dirty", action="store_true", help="record (but do not preserve) uncommitted files explicitly")
    save.add_argument("--commit", action="store_true", help="create a dedicated commit containing only the checkpoint file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            return cmd_validate(args)
        if args.command == "save":
            return cmd_save(args)
        if args.command == "resume":
            return cmd_resume(args)
    except (CheckpointError, OSError) as exc:
        print(f"CHECKPOINT_ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
