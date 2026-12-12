#!/usr/bin/env python3
"""Validate paired CycloneDX SBOMs against frozen npm/Python dependency locks.

Offline and read-only: it does not install packages, generate SBOMs, contact
registries, or query vulnerability databases. Missing final artifacts are
reported as incomplete unless --require-complete is explicitly supplied.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = {
    "npm_lock": ROOT / "frontend" / "package-lock.json",
    "python_lock": ROOT / "backend" / "requirements.lock",
    "npm_sbom": ROOT / "artifacts" / "sbom" / "frontend.cdx.json",
    "python_sbom": ROOT / "artifacts" / "sbom" / "backend.cdx.json",
}
SUPPORTED_CDX_VERSIONS = {"1.5", "1.6", "1.7"}
SERIAL_RE = re.compile(r"^urn:uuid:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
LOCK_REQUIREMENT_RE = re.compile(
    r"^([A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9_,.-]+\])?)==([A-Za-z0-9][A-Za-z0-9.!+_-]*)"
)
SECRET_PATTERNS = {
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "github_fine_grained_token": re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}\b"),
    "slack_token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "stripe_live_secret": re.compile(r"\bsk_live_[A-Za-z0-9]{20,}\b"),
}


class SbomProvenanceError(ValueError):
    """Raised when an SBOM is incomplete or inconsistent with its lock."""


def _canonical_name(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).lower()


def _purl_identity(purl: Any, ecosystem: str) -> tuple[str, str]:
    prefix = f"pkg:{ecosystem}/"
    if not isinstance(purl, str) or not purl.startswith(prefix):
        raise SbomProvenanceError(f"component PackageURL must use {prefix}")
    body = purl[len(prefix):].split("?", 1)[0].split("#", 1)[0]
    if "@" not in body:
        raise SbomProvenanceError(f"component PackageURL has no exact version: {purl!r}")
    raw_name, raw_version = body.rsplit("@", 1)
    name, version = unquote(raw_name), unquote(raw_version)
    if not name or not version:
        raise SbomProvenanceError(f"component PackageURL has an empty name/version: {purl!r}")
    return _canonical_name(name), version


def _has_declared_license(component: dict[str, Any]) -> bool:
    licenses = component.get("licenses")
    if not isinstance(licenses, list) or not licenses:
        return False
    for choice in licenses:
        if not isinstance(choice, dict):
            continue
        if isinstance(choice.get("expression"), str) and choice["expression"].strip():
            return True
        license_data = choice.get("license")
        if isinstance(license_data, dict) and any(
            isinstance(license_data.get(field), str) and license_data[field].strip()
            for field in ("id", "name")
        ):
            return True
    return False


def validate_cyclonedx_sbom(payload: Any, ecosystem: str) -> dict[str, Any]:
    if ecosystem not in {"npm", "pypi"}:
        raise SbomProvenanceError(f"unsupported ecosystem: {ecosystem!r}")
    if not isinstance(payload, dict) or payload.get("bomFormat") != "CycloneDX":
        raise SbomProvenanceError("SBOM root must declare bomFormat=CycloneDX")
    if payload.get("specVersion") not in SUPPORTED_CDX_VERSIONS:
        raise SbomProvenanceError("CycloneDX specVersion must be one of 1.5, 1.6 or 1.7")
    if not isinstance(payload.get("serialNumber"), str) or not SERIAL_RE.fullmatch(payload["serialNumber"]):
        raise SbomProvenanceError("CycloneDX serialNumber must be a UUID URN")
    if not isinstance(payload.get("version"), int) or payload["version"] < 1:
        raise SbomProvenanceError("CycloneDX BOM version must be a positive integer")

    metadata = payload.get("metadata")
    if not isinstance(metadata, dict):
        raise SbomProvenanceError("SBOM metadata is required")
    timestamp = metadata.get("timestamp")
    if not isinstance(timestamp, str) or not timestamp.strip():
        raise SbomProvenanceError("SBOM generation timestamp is required")
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SbomProvenanceError("SBOM generation timestamp must be ISO-8601") from exc
    tools = metadata.get("tools")
    tool_items = tools if isinstance(tools, list) else (
        tools.get("components", []) if isinstance(tools, dict) else []
    )
    if not isinstance(tool_items, list) or not any(
        isinstance(tool, dict)
        and isinstance(tool.get("name"), str) and tool["name"].strip()
        and isinstance(tool.get("version"), str) and tool["version"].strip()
        for tool in tool_items
    ):
        raise SbomProvenanceError("SBOM generator name and version provenance is required")

    components = payload.get("components")
    if not isinstance(components, list) or not components:
        raise SbomProvenanceError("SBOM must contain third-party components")
    refs: set[str] = set()
    observed: set[tuple[str, str]] = set()
    for index, component in enumerate(components):
        label = f"components[{index}]"
        if not isinstance(component, dict):
            raise SbomProvenanceError(f"{label} must be an object")
        ref = component.get("bom-ref")
        if not isinstance(ref, str) or not ref.strip() or ref in refs:
            raise SbomProvenanceError(f"{label} must have a unique bom-ref")
        refs.add(ref)
        if not isinstance(component.get("name"), str) or not component["name"].strip():
            raise SbomProvenanceError(f"{label} name is required")
        if not isinstance(component.get("version"), str) or not component["version"].strip():
            raise SbomProvenanceError(f"{label} exact version is required")
        if not _has_declared_license(component):
            raise SbomProvenanceError(f"{label} must carry SPDX license ID or expression metadata")
        identity = _purl_identity(component.get("purl"), ecosystem)
        if identity[1] != component["version"]:
            raise SbomProvenanceError(f"{label} PackageURL version disagrees with component version")
        observed.add(identity)

    root_component = metadata.get("component")
    if root_component is not None:
        if not isinstance(root_component, dict):
            raise SbomProvenanceError("metadata.component must be an object when present")
        root_ref = root_component.get("bom-ref")
        if root_ref is not None:
            if not isinstance(root_ref, str) or not root_ref.strip() or root_ref in refs:
                raise SbomProvenanceError("root component bom-ref must be unique")
            refs.add(root_ref)

    dependency_items = payload.get("dependencies")
    if not isinstance(dependency_items, list) or not dependency_items:
        raise SbomProvenanceError("SBOM dependency graph is required")
    dependency_refs: set[str] = set()
    for index, dependency in enumerate(dependency_items):
        if not isinstance(dependency, dict):
            raise SbomProvenanceError(f"dependencies[{index}] must be an object")
        ref = dependency.get("ref")
        if not isinstance(ref, str) or ref not in refs or ref in dependency_refs:
            raise SbomProvenanceError(f"dependencies[{index}] has an unknown or duplicate ref")
        dependency_refs.add(ref)
        depends_on = dependency.get("dependsOn", [])
        if not isinstance(depends_on, list):
            raise SbomProvenanceError(f"dependencies[{index}].dependsOn must be an array")
        for target in depends_on:
            if not isinstance(target, str) or target not in refs:
                raise SbomProvenanceError(f"dependencies[{index}] references an unknown component")
    missing_nodes = sorted(refs - dependency_refs)
    if missing_nodes:
        raise SbomProvenanceError(
            f"dependency graph omits component nodes: {missing_nodes[:10]}"
        )

    text = json.dumps(payload, ensure_ascii=False)
    for kind, pattern in SECRET_PATTERNS.items():
        if pattern.search(text):
            raise SbomProvenanceError(f"SBOM contains a recognizable credential pattern: {kind}")

    return {
        "ecosystem": ecosystem,
        "components": len(components),
        "dependency_nodes": len(dependency_items),
        "package_identities": observed,
    }


def npm_lock_identities(lock: Any) -> set[tuple[str, str]]:
    if not isinstance(lock, dict) or lock.get("lockfileVersion") != 3:
        raise SbomProvenanceError("npm lock must use lockfileVersion 3")
    packages = lock.get("packages")
    if not isinstance(packages, dict) or "" not in packages:
        raise SbomProvenanceError("npm lock package map/root entry is required")
    expected: set[tuple[str, str]] = set()
    for path, entry in packages.items():
        if not path or not isinstance(entry, dict) or entry.get("link") is True:
            continue
        if "node_modules/" not in path:
            continue
        package_tail = path.rsplit("node_modules/", 1)[1]
        parts = package_tail.split("/")
        name = "/".join(parts[:2]) if parts[0].startswith("@") and len(parts) >= 2 else parts[0]
        version = entry.get("version")
        if not isinstance(version, str) or not version:
            raise SbomProvenanceError(f"npm lock entry lacks version: {path}")
        expected.add((_canonical_name(name), version))
    if not expected:
        raise SbomProvenanceError("npm lock contains no resolved package identities")
    return expected


def python_lock_identities(lock_text: str) -> set[tuple[str, str]]:
    if not isinstance(lock_text, str):
        raise SbomProvenanceError("Python requirements lock must be text")
    expected: set[tuple[str, str]] = set()
    hashes_seen: dict[tuple[str, str], bool] = {}
    current_identity: tuple[str, str] | None = None

    def close_current() -> None:
        if current_identity is not None and not hashes_seen.get(current_identity, False):
            raise SbomProvenanceError(
                f"Python locked package has no SHA-256 artifact hash: {current_identity}"
            )

    for raw in lock_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("--hash="):
            hash_token = line.rstrip("\\").strip()
            if current_identity is None or not re.fullmatch(r"--hash=sha256:[0-9a-fA-F]{64}", hash_token):
                raise SbomProvenanceError("Python lock hash must be SHA-256 and follow its pinned package")
            hashes_seen[current_identity] = True
            continue
        if line.startswith("--"):
            continue
        if line.startswith("-"):
            raise SbomProvenanceError("Python lock must not include nested requirements or editable/VCS inputs")
        match = LOCK_REQUIREMENT_RE.match(line)
        if not match:
            continue
        close_current()
        package = match.group(1).split("[", 1)[0]
        current_identity = (_canonical_name(package), match.group(2))
        expected.add(current_identity)
        hashes_seen[current_identity] = False
        trailing = line[match.end():].strip()
        if trailing.startswith("--hash="):
            hash_token = trailing.rstrip("\\").strip()
            if not re.fullmatch(r"--hash=sha256:[0-9a-fA-F]{64}", hash_token):
                raise SbomProvenanceError("Python lock hash must be SHA-256")
            hashes_seen[current_identity] = True
        elif trailing and trailing != "\\" and not trailing.startswith(";"):
            raise SbomProvenanceError(f"unrecognized Python lock suffix for {current_identity}")
    close_current()
    if not expected:
        raise SbomProvenanceError("Python lock contains no exact package==version entries")
    return expected

def validate_sbom_pair(
    npm_lock: Any,
    python_lock: str,
    npm_sbom: Any,
    python_sbom: Any,
) -> dict[str, Any]:
    npm = validate_cyclonedx_sbom(npm_sbom, "npm")
    pypi = validate_cyclonedx_sbom(python_sbom, "pypi")
    expected_npm = npm_lock_identities(npm_lock)
    expected_python = python_lock_identities(python_lock)
    for ecosystem, expected, actual in (
        ("npm", expected_npm, npm["package_identities"]),
        ("pypi", expected_python, pypi["package_identities"]),
    ):
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        if missing or extra:
            raise SbomProvenanceError(
                f"{ecosystem} SBOM does not match its lock; missing={missing[:10]}, extra={extra[:10]}"
            )
    return {
        "npm_components": npm["components"],
        "python_components": pypi["components"],
        "npm_dependency_nodes": npm["dependency_nodes"],
        "python_dependency_nodes": pypi["dependency_nodes"],
        "lock_inventory_matches": True,
        "complete": True,
    }


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SbomProvenanceError(f"cannot read {path}: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--npm-lock", type=Path, default=DEFAULTS["npm_lock"])
    parser.add_argument("--python-lock", type=Path, default=DEFAULTS["python_lock"])
    parser.add_argument("--npm-sbom", type=Path, default=DEFAULTS["npm_sbom"])
    parser.add_argument("--python-sbom", type=Path, default=DEFAULTS["python_sbom"])
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    inputs = (args.npm_lock, args.python_lock, args.npm_sbom, args.python_sbom)
    missing = [str(path) for path in inputs if not path.is_file()]
    if missing:
        print(json.dumps({"status": "INCOMPLETE", "missing": missing}, indent=2))
        return 1 if args.require_complete else 0
    try:
        result = validate_sbom_pair(
            _load_json(args.npm_lock),
            args.python_lock.read_text(encoding="utf-8"),
            _load_json(args.npm_sbom),
            _load_json(args.python_sbom),
        )
    except (OSError, SbomProvenanceError) as exc:
        print(f"SBOM_PROVENANCE_INVALID: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "COMPLETE", **result}, indent=2, sort_keys=True))
    print("NO_INSTALL_NO_GENERATION_NO_NETWORK_AUDIT_NO_TESTS_EXECUTED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
