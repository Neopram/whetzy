#!/usr/bin/env python3
"""Build a deterministic human-review queue from CycloneDX license evidence.

Offline and read-only with respect to dependencies: no package install, network
lookup, license approval, or legal conclusion is performed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SBOMS = {
    "npm": ROOT / "artifacts" / "sbom" / "frontend.cdx.json",
    "pypi": ROOT / "artifacts" / "sbom" / "backend.cdx.json",
}


class LicenseReviewError(ValueError):
    """Raised when a CycloneDX license review input is malformed."""


def _license_items(component: dict[str, Any]) -> list[dict[str, Any] | None]:
    raw = component.get("licenses")
    if raw is None:
        return [None]
    if not isinstance(raw, list):
        raise LicenseReviewError("component licenses must be an array")
    if not raw:
        return [None]
    result: list[dict[str, Any] | None] = []
    for item in raw:
        if not isinstance(item, dict):
            raise LicenseReviewError("CycloneDX license choice must be an object")
        expression = item.get("expression")
        license_data = item.get("license")
        if expression is not None:
            if not isinstance(expression, str) or not expression.strip():
                raise LicenseReviewError("CycloneDX license expression must be non-empty text")
            result.append({"expression": expression.strip()})
        elif license_data is None:
            result.append(None)
        elif isinstance(license_data, dict):
            result.append(license_data)
        else:
            raise LicenseReviewError("CycloneDX license field must be an object")
    return result or [None]


def _license_classification(item: dict[str, Any] | None) -> tuple[str, str, str | None, str | None]:
    if item is None:
        return "MISSING_DECLARATION", "MISSING_LICENSE_EVIDENCE", None, None
    expression = item.get("expression")
    if isinstance(expression, str) and expression.strip():
        return "SPDX_EXPRESSION_PENDING_REVIEW", "PENDING_HUMAN_REVIEW", expression.strip(), None

    license_id = item.get("id")
    license_name = item.get("name")
    license_url = item.get("url")
    if license_id is not None and (not isinstance(license_id, str) or not license_id.strip()):
        raise LicenseReviewError("CycloneDX license ID must be non-empty text")
    if license_name is not None and (not isinstance(license_name, str) or not license_name.strip()):
        raise LicenseReviewError("CycloneDX license name must be non-empty text")
    if license_url is not None and (not isinstance(license_url, str) or not license_url.strip()):
        raise LicenseReviewError("CycloneDX license URL must be non-empty text")

    normalized_id = license_id.strip() if isinstance(license_id, str) else None
    normalized_name = license_name.strip() if isinstance(license_name, str) else None
    normalized_url = license_url.strip() if isinstance(license_url, str) else None
    if normalized_id in {"NONE", "NOASSERTION"}:
        return "NO_ASSERTION", "MANUAL_REVIEW_REQUIRED", normalized_id, normalized_url
    if normalized_id:
        return "SPDX_ID_PENDING_REVIEW", "PENDING_HUMAN_REVIEW", normalized_id, normalized_url
    if normalized_name:
        return "CUSTOM_OR_UNMAPPED_NAME", "MANUAL_REVIEW_REQUIRED", normalized_name, normalized_url
    return "MISSING_DECLARATION", "MISSING_LICENSE_EVIDENCE", None, normalized_url


def build_license_review_queue(sboms: dict[str, Any]) -> dict[str, Any]:
    if set(sboms) != {"npm", "pypi"}:
        raise LicenseReviewError("both npm and pypi SBOM documents are required")
    rows: list[dict[str, Any]] = []
    for ecosystem in ("npm", "pypi"):
        payload = sboms[ecosystem]
        if not isinstance(payload, dict) or payload.get("bomFormat") != "CycloneDX":
            raise LicenseReviewError(f"{ecosystem}: expected a CycloneDX document")
        components = payload.get("components")
        if not isinstance(components, list) or not components:
            raise LicenseReviewError(f"{ecosystem}: components must be a non-empty array")
        for index, component in enumerate(components):
            if not isinstance(component, dict):
                raise LicenseReviewError(f"{ecosystem}: components[{index}] must be an object")
            name = component.get("name")
            version = component.get("version")
            purl = component.get("purl")
            if not all(isinstance(value, str) and value.strip() for value in (name, version, purl)):
                raise LicenseReviewError(f"{ecosystem}: components[{index}] needs name, version and purl")
            for item in _license_items(component):
                classification, status, declared, license_url = _license_classification(item)
                rows.append({
                    "ecosystem": ecosystem,
                    "component": name.strip(),
                    "version": version.strip(),
                    "purl": purl.strip(),
                    "declared_license": declared,
                    "license_url": license_url,
                    "classification": classification,
                    "review_status": status,
                    "reviewer": None,
                    "reviewed_at": None,
                    "decision": "PENDING",
                    "decision_evidence": None,
                })

    rows.sort(key=lambda row: (
        row["ecosystem"], row["component"].casefold(), row["version"],
        row["declared_license"] or "", row["classification"],
    ))
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["review_status"]] = counts.get(row["review_status"], 0) + 1
    return {
        "schema_version": 1,
        "format": "WHETZY_LICENSE_REVIEW_QUEUE",
        "policy": "NO_AUTOMATIC_LICENSE_APPROVAL",
        "component_count": len({(row["ecosystem"], row["purl"]) for row in rows}),
        "license_rows": len(rows),
        "status_counts": counts,
        "all_decisions_pending": all(row["decision"] == "PENDING" for row in rows),
        "rows": rows,
        "limitations": [
            "CycloneDX license fields are package declarations, not verified legal texts.",
            "SPDX IDs and expressions still require compatibility and obligation review.",
            "Custom names, NONE, NOASSERTION and missing declarations require manual investigation.",
            "This tool does not determine whether distribution, linking or service use is legally compatible.",
            "No upstream license URL is fetched and no legal approval is created.",
        ],
    }


def _read_sbom(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LicenseReviewError(f"cannot read SBOM {path}: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--npm-sbom", type=Path, default=DEFAULT_SBOMS["npm"])
    parser.add_argument("--python-sbom", type=Path, default=DEFAULT_SBOMS["pypi"])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    missing = [str(path) for path in (args.npm_sbom, args.python_sbom) if not path.is_file()]
    if missing:
        print(json.dumps({"status": "INCOMPLETE", "missing": missing}, indent=2))
        return 1 if args.require_complete else 0
    try:
        queue = build_license_review_queue({
            "npm": _read_sbom(args.npm_sbom),
            "pypi": _read_sbom(args.python_sbom),
        })
    except LicenseReviewError as exc:
        print(f"LICENSE_REVIEW_QUEUE_INVALID: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(queue, indent=2, sort_keys=True) + "\n"
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            print(f"LICENSE_REVIEW_QUEUE_WRITE_FAILED: {exc}", file=sys.stderr)
            return 1
    else:
        sys.stdout.write(rendered)
    print("NO_LICENSE_APPROVAL_NO_NETWORK_LOOKUP_NO_TESTS_EXECUTED", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
