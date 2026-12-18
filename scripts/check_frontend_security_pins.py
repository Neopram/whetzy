#!/usr/bin/env python3
"""Check exact npm security overrides and lockfile metadata without installing packages."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_JSON = ROOT / "frontend" / "package.json"
PACKAGE_LOCK = ROOT / "frontend" / "package-lock.json"

EXPECTED_OVERRIDES = {
    "cross-spawn": "7.1.2",
    "dompurify": "3.5.0",
    "glob": "14.0.7",
    "minimatch": "11.0.9",
    "rimraf": "6.1.4",
    "tar": "8.0.4",
    "ws": "8.23.1",
}


class SecurityPinError(ValueError):
    """Raised when an expected security pin is missing or inconsistent."""


def validate_security_pins(package: Any, lock: Any) -> dict[str, int]:
    if not isinstance(package, dict) or not isinstance(lock, dict):
        raise SecurityPinError("package and lock roots must be JSON objects")
    engines = package.get("engines", {})
    if not isinstance(engines, dict) or engines.get("node") != ">=22.0.0":
        raise SecurityPinError("frontend Node.js engine must be >=22.0.0 for the pinned toolchain/tar release")
    overrides = package.get("overrides")
    if not isinstance(overrides, dict):
        raise SecurityPinError("package.json overrides must be an object")

    mismatches = {
        name: {"expected": version, "actual": overrides.get(name)}
        for name, version in EXPECTED_OVERRIDES.items()
        if overrides.get(name) != version
    }
    if mismatches:
        raise SecurityPinError(f"security override mismatch: {mismatches}")

    packages = lock.get("packages")
    if not isinstance(packages, dict):
        raise SecurityPinError("package-lock.json packages must be an object")

    for name, expected_version in EXPECTED_OVERRIDES.items():
        key = f"node_modules/{name}"
        entry = packages.get(key)
        if not isinstance(entry, dict):
            raise SecurityPinError(f"missing lock entry: {key}")
        if entry.get("version") != expected_version:
            raise SecurityPinError(
                f"{key} version mismatch: expected {expected_version}, got {entry.get('version')!r}"
            )
        if not str(entry.get("resolved", "")).startswith("https://registry.npmjs.org/"):
            raise SecurityPinError(f"{key} must resolve from the canonical npm registry")
        if not str(entry.get("integrity", "")).startswith("sha512-"):
            raise SecurityPinError(f"{key} must have SHA-512 tarball integrity metadata")

    if packages["node_modules/tar"].get("engines", {}).get("node") != ">=22":
        raise SecurityPinError("pinned tar release requires Node.js >=22")
    glob = packages["node_modules/glob"]
    if glob.get("dependencies", {}).get("path-scurry") != "^3.0.0":
        raise SecurityPinError("glob must use path-scurry ^3.0.0")
    if glob.get("dependencies", {}).get("minimatch") != "^11.0.5":
        raise SecurityPinError("glob must use minimatch ^11.0.5")
    minimatch = packages["node_modules/minimatch"]
    if minimatch.get("dependencies", {}).get("@isaacs/nonrecursive-glob-match") != "^1.1.0":
        raise SecurityPinError("minimatch must declare the nonrecursive matcher")
    if "node_modules/path-scurry" not in packages:
        raise SecurityPinError("missing path-scurry 3 lock entry")
    if "node_modules/@isaacs/nonrecursive-glob-match" not in packages:
        raise SecurityPinError("missing @isaacs/nonrecursive-glob-match lock entry")

    root_package = packages.get("")
    if not isinstance(root_package, dict):
        raise SecurityPinError("package-lock root package metadata is missing")
    for field in ("dependencies", "devDependencies", "optionalDependencies", "engines"):
        if package.get(field, {}) != root_package.get(field, {}):
            raise SecurityPinError(f"package-lock root {field} does not match package.json")

    return {"overrides": len(EXPECTED_OVERRIDES), "lock_entries": len(EXPECTED_OVERRIDES) + 2}


def main() -> int:
    try:
        package = json.loads(PACKAGE_JSON.read_text(encoding="utf-8"))
        lock = json.loads(PACKAGE_LOCK.read_text(encoding="utf-8"))
        summary = validate_security_pins(package, lock)
    except (OSError, json.JSONDecodeError, SecurityPinError) as exc:
        print(f"FRONTEND_SECURITY_PINS_INVALID: {exc}", file=sys.stderr)
        return 1
    print(
        "FRONTEND_SECURITY_PINS_VALID "
        f"overrides={summary['overrides']} lock_entries={summary['lock_entries']}"
    )
    print("NO_INSTALL_OR_AUDIT_PERFORMED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
