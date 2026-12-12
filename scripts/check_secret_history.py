#!/usr/bin/env python3
"""Run the pinned Gitleaks Git-history scan with redacted SARIF output.

The binary is provisioned by CI from the upstream release archive and verified
against the published SHA-256 before this wrapper is invoked. This script
checks the version and scans all reachable refs; it never downloads the tool.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import Sequence

PINNED_VERSION = "8.30.1"
LINUX_X64_ASSET = "gitleaks_8.30.1_linux_x64.tar.gz"
LINUX_X64_SHA256 = "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
LINUX_X64_URL = (
    "https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/"
    + LINUX_X64_ASSET
)
VERSION_RE = re.compile(r"(?:^|[^0-9])v?8\.30\.1(?:$|[^0-9])")
ROOT = Path(__file__).resolve().parents[1]


class SecretHistoryScanError(ValueError):
    """Raised when the scanner or repository history contract is not met."""


def is_pinned_version(output: str) -> bool:
    return isinstance(output, str) and VERSION_RE.search(output.strip()) is not None


def build_scan_command(
    binary: str | Path,
    repository: str | Path,
    report_path: str | Path,
) -> list[str]:
    repo = Path(repository).resolve()
    report = Path(report_path).resolve()
    if not (repo / ".git").exists():
        raise SecretHistoryScanError(f"Git repository metadata is missing: {repo}")
    if repo == report or repo in report.parents:
        raise SecretHistoryScanError("secret scan report must be written outside the scanned repository")
    return [
        str(binary),
        "git",
        "--redact",
        "--report-format",
        "sarif",
        "--report-path",
        str(report),
        "--log-opts=--all",
        str(repo),
    ]


def run_history_scan(
    binary: str | Path,
    repository: str | Path,
    report_path: str | Path,
) -> int:
    try:
        version = subprocess.run(
            [str(binary), "version"],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError as exc:
        raise SecretHistoryScanError(f"cannot start Gitleaks: {exc}") from exc
    if version.returncode != 0 or not is_pinned_version(version.stdout + version.stderr):
        raise SecretHistoryScanError(
            f"Gitleaks must be exactly version {PINNED_VERSION}; observed output was not accepted"
        )
    command = build_scan_command(binary, repository, report_path)
    completed = subprocess.run(command, cwd=Path(repository).resolve(), check=False)
    return completed.returncode


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", default="gitleaks")
    parser.add_argument("--repository", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=Path("/tmp/whetzy-gitleaks.sarif"))
    args = parser.parse_args(argv)
    try:
        result = run_history_scan(args.binary, args.repository, args.report)
    except SecretHistoryScanError as exc:
        print(f"SECRET_HISTORY_SCAN_INVALID: {exc}", file=sys.stderr)
        return 2
    if result == 0:
        print(f"SECRET_HISTORY_SCAN_NO_FINDINGS version={PINNED_VERSION} scope=all_reachable_refs")
    elif result == 1:
        print(f"SECRET_HISTORY_SCAN_FINDINGS version={PINNED_VERSION} report={args.report}")
    else:
        print(f"SECRET_HISTORY_SCAN_ERROR version={PINNED_VERSION} exit_code={result}", file=sys.stderr)
    return result


if __name__ == "__main__":
    raise SystemExit(main())
