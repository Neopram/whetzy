#!/usr/bin/env python3
"""Read-only, offline supply-chain metadata checks; never installs or audits packages.

This is a provenance preflight, not a vulnerability scanner or a complete SBOM.
The current repository has an npm lockfile but no Python transitive lockfile.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_LOCK = ROOT / "frontend" / "package-lock.json"
PYTHON_REQUIREMENTS = ROOT / "backend" / "requirements.txt"
WORKFLOWS = ROOT / ".github" / "workflows"

REQUIREMENT_RE = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9_,.-]+\])?==[A-Za-z0-9][A-Za-z0-9.!+_-]*$"
)
ACTION_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", re.MULTILINE)
PINNED_ACTION_RE = re.compile(r"^.+@[0-9a-f]{40}(?:#.*)?$")
SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "github_fine_grained_token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "stripe_live_secret": re.compile(r"\bsk_live_[A-Za-z0-9]{20,}\b"),
}


class SupplyChainError(ValueError):
    """Raised when static provenance metadata is incomplete or inconsistent."""


def validate_npm_lock(lock: Any) -> dict[str, int]:
    if not isinstance(lock, dict) or lock.get("lockfileVersion") != 3:
        raise SupplyChainError("npm lockfile must be a version-3 object")
    packages = lock.get("packages")
    if not isinstance(packages, dict) or not isinstance(packages.get(""), dict):
        raise SupplyChainError("npm lockfile package map/root metadata is missing")

    checked = 0
    for name, entry in packages.items():
        if name == "" or not isinstance(entry, dict) or entry.get("link") is True:
            continue
        if not isinstance(entry.get("version"), str) or not entry["version"]:
            raise SupplyChainError(f"{name}: package version is missing")
        if not isinstance(entry.get("license"), (str, dict)) or not entry["license"]:
            raise SupplyChainError(f"{name}: license metadata is missing")
        resolved = entry.get("resolved")
        if not isinstance(resolved, str) or not resolved.startswith("https://"):
            raise SupplyChainError(f"{name}: HTTPS package provenance URL is missing")
        integrity = entry.get("integrity")
        if not isinstance(integrity, str) or not integrity.startswith("sha512-"):
            raise SupplyChainError(f"{name}: SHA-512 integrity metadata is missing")
        checked += 1
    return {"npm_components": checked}


def validate_python_requirements(requirements: str) -> dict[str, int]:
    if not isinstance(requirements, str):
        raise SupplyChainError("Python requirements must be text")
    entries: list[str] = []
    for line_number, raw in enumerate(requirements.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("-", "git+", "http:", "https:")) or not REQUIREMENT_RE.fullmatch(line):
            raise SupplyChainError(
                f"requirements line {line_number} must be a direct exact == pin: {raw.strip()!r}"
            )
        entries.append(line)
    if not entries:
        raise SupplyChainError("Python requirements contain no direct dependencies")
    return {"python_direct_dependencies": len(entries)}


def validate_action_pins(workflows: dict[str, str]) -> dict[str, int]:
    if not isinstance(workflows, dict) or not workflows:
        raise SupplyChainError("at least one workflow source is required")
    checked = 0
    for path, source in workflows.items():
        if not isinstance(source, str):
            raise SupplyChainError(f"{path}: workflow content must be text")
        for reference in ACTION_RE.findall(source):
            if reference.startswith("./"):
                continue
            if not PINNED_ACTION_RE.fullmatch(reference):
                raise SupplyChainError(f"{path}: external action is not pinned to a full commit SHA: {reference}")
            checked += 1
    return {"external_actions": checked}


def decode_tracked_text(raw_content: bytes, max_file_bytes: int = 2 * 1024 * 1024) -> str | None:
    """Decode bounded UTF-8 text files regardless of extension; skip binary/oversized blobs."""
    if len(raw_content) > max_file_bytes or b"\0" in raw_content:
        return None
    try:
        return raw_content.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None


def find_high_confidence_secrets(files: dict[str, str]) -> list[dict[str, str]]:
    """Find a narrow set of recognizable credential formats; not a full secret scan."""
    findings: list[dict[str, str]] = []
    for path, content in files.items():
        if not isinstance(content, str):
            continue
        for kind, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(content):
                findings.append({"path": path, "kind": kind, "offset": str(match.start())})
    return findings


def build_provenance_summary(
    lock: Any,
    requirements: str,
    workflows: dict[str, str],
    files_for_secret_scan: dict[str, str],
) -> dict[str, Any]:
    npm = validate_npm_lock(lock)
    python = validate_python_requirements(requirements)
    actions = validate_action_pins(workflows)
    findings = find_high_confidence_secrets(files_for_secret_scan)
    if findings:
        raise SupplyChainError(f"high-confidence credential patterns found: {findings}")
    return {
        **npm,
        **python,
        **actions,
        "secret_findings": 0,
        "python_transitive_lock_available": False,
        "sbom_generated": False,
        "secret_scan_scope": "high-confidence credential patterns only",
        "complete": False,
        "limitations": [
            "backend/requirements.txt pins direct dependencies only; no Python transitive lockfile is present.",
            "This script does not generate an SBOM or verify licenses against upstream legal texts.",
            "Secret patterns are deliberately narrow and do not replace a dedicated history-aware secret scanner.",
            "Only workflow files supplied to this check are covered; repository-wide action provenance remains pending.",
            "No package installation, network audit, vulnerability database lookup or build is performed.",
        ],
    }


def _read_repository_inputs() -> tuple[Any, str, dict[str, str], dict[str, str]]:
    lock = json.loads(PACKAGE_LOCK.read_text(encoding="utf-8"))
    requirements = PYTHON_REQUIREMENTS.read_text(encoding="utf-8")
    workflow_paths = sorted(WORKFLOWS.rglob("*.yml")) + sorted(WORKFLOWS.rglob("*.yaml"))
    workflows = {
        path.relative_to(ROOT).as_posix(): path.read_text(encoding="utf-8")
        for path in workflow_paths
    }
    tracked = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=False,
    ).stdout.split(b"\0")
    secret_files: dict[str, str] = {}
    for raw_path in tracked:
        if not raw_path:
            continue
        relative = raw_path.decode("utf-8", errors="strict")
        candidate = ROOT / relative
        try:
            if candidate.is_symlink() or not candidate.is_file():
                continue
            raw_content = candidate.read_bytes()
            decoded = decode_tracked_text(raw_content)
            if decoded is not None:
                secret_files[relative] = decoded
        except OSError:
            continue
    return lock, requirements, workflows, secret_files


def main() -> int:
    try:
        summary = build_provenance_summary(*_read_repository_inputs())
    except (OSError, json.JSONDecodeError, subprocess.SubprocessError, SupplyChainError) as exc:
        print(f"SUPPLY_CHAIN_PROVENANCE_INVALID: {exc}", file=sys.stderr)
        return 1
    print("SUPPLY_CHAIN_PROVENANCE_PARTIAL")
    print(json.dumps(summary, indent=2, sort_keys=True))
    print("NO_INSTALL_NO_NETWORK_AUDIT_NO_SBOM_NO_TESTS_EXECUTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
