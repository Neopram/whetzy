#!/usr/bin/env python3
"""WAOS Generation 5: least-privilege connector contract validator (plan only)."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
DOMAIN = re.compile(r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)(?:\.(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?))+$")
SCOPE = re.compile(r"^[A-Za-z0-9:_./-]{1,100}$")
READ_OPERATIONS = {
    "repository.read", "issue.read", "pull_request.read", "workflow.read",
    "artifact.read", "commit.read", "file.read",
}
WRITE_OPERATIONS = {
    "issue.comment", "pull_request.create", "branch.write", "workflow.dispatch",
    "repository.write",
}
DENIED_OPERATIONS = {
    "repository.delete", "branch.delete", "branch.force_push", "pull_request.merge",
    "workflow.disable", "secret.read", "secret.write", "deployment.create",
    "billing.manage", "credential.export", "permission.escalate",
}
SECRET_KEYS = {"token", "access_token", "refresh_token", "secret", "client_secret", "password", "api_key", "private_key"}


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _contains_secret_material(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).lower().replace("-", "_")
            if normalized in SECRET_KEYS or normalized.endswith(("_token", "_secret", "_password", "_api_key")):
                return True
            if _contains_secret_material(child):
                return True
    elif isinstance(value, list):
        return any(_contains_secret_material(item) for item in value)
    return False


def validate_connector(descriptor: dict[str, Any]) -> dict[str, Any]:
    """Validate an adapter descriptor; never authenticates or invokes a connector."""
    errors: list[str] = []
    required = {
        "schema_version", "connector_id", "provider", "enabled", "auth_mode",
        "capabilities", "scopes", "operations", "allowed_domains", "data_class",
        "risk_level", "rate_limit", "approval",
    }
    if not isinstance(descriptor, dict) or set(descriptor) != required:
        return {"decision": "DENY", "valid": False, "errors": ["invalid connector descriptor keys"]}
    if descriptor["schema_version"] != "1.0.0":
        errors.append("unsupported connector schema")
    if not isinstance(descriptor["connector_id"], str) or not SLUG.fullmatch(descriptor["connector_id"]):
        errors.append("invalid connector_id")
    if not isinstance(descriptor["provider"], str) or not descriptor["provider"].strip():
        errors.append("provider is required")
    if descriptor["enabled"] is not False:
        errors.append("connector runtime must remain disabled in Generation 5")
    if not isinstance(descriptor["auth_mode"], str) or descriptor["auth_mode"] not in {"oauth2", "managed_identity", "api_token"}:
        errors.append("unsupported authentication mode")
    if _contains_secret_material(descriptor):
        errors.append("secret material or secret-bearing field names are forbidden in descriptors")

    for field in ("capabilities", "scopes", "operations", "allowed_domains"):
        values = descriptor[field]
        if not isinstance(values, list) or not values:
            errors.append(f"{field} must be a non-empty list")
            continue
        if any(not isinstance(item, str) or not item.strip() for item in values):
            errors.append(f"{field} contains an invalid entry")
        elif len(values) != len(set(values)):
            errors.append(f"{field} contains duplicates")

    scopes = descriptor["scopes"] if isinstance(descriptor["scopes"], list) else []
    for scope in scopes:
        if not isinstance(scope, str) or scope == "*" or "*" in scope or not SCOPE.fullmatch(scope):
            errors.append(f"wildcard or invalid permission scope: {scope}")

    domains = descriptor["allowed_domains"] if isinstance(descriptor["allowed_domains"], list) else []
    for domain in domains:
        if not isinstance(domain, str) or not DOMAIN.fullmatch(domain) or "*" in domain:
            errors.append(f"invalid or wildcard egress domain: {domain}")

    operations = descriptor["operations"] if isinstance(descriptor["operations"], list) else []
    valid_operations = {item for item in operations if isinstance(item, str)}
    unknown = valid_operations - READ_OPERATIONS - WRITE_OPERATIONS - DENIED_OPERATIONS
    denied = valid_operations & DENIED_OPERATIONS
    if unknown:
        errors.append(f"unknown connector operations: {sorted(unknown)}")
    if denied:
        errors.append(f"hard-denied connector operations: {sorted(denied)}")

    if not isinstance(descriptor["data_class"], str) or descriptor["data_class"] not in {"PUBLIC", "INTERNAL", "CONFIDENTIAL"}:
        errors.append("unsupported data classification")
    if not isinstance(descriptor["risk_level"], str) or descriptor["risk_level"] not in {"low", "medium", "high"}:
        errors.append("invalid risk level")

    approval = descriptor["approval"]
    if not isinstance(approval, dict) or set(approval) != {"owner_required", "independent_review_required"}:
        errors.append("invalid approval contract")
        approval = {}
    if any(not isinstance(approval.get(key), bool) for key in ("owner_required", "independent_review_required")):
        errors.append("approval flags must be booleans")
    if valid_operations & WRITE_OPERATIONS or descriptor["risk_level"] == "high":
        if approval.get("owner_required") is not True or approval.get("independent_review_required") is not True:
            errors.append("write or high-risk connectors require owner approval and independent review")

    limits = descriptor["rate_limit"]
    if not isinstance(limits, dict) or set(limits) != {
        "max_requests_per_minute", "max_payload_bytes", "timeout_seconds"
    }:
        errors.append("invalid rate_limit contract")
    else:
        bounds = {
            "max_requests_per_minute": (1, 120),
            "max_payload_bytes": (1, 5_000_000),
            "timeout_seconds": (1, 60),
        }
        for key, (minimum, maximum) in bounds.items():
            amount = limits[key]
            if not isinstance(amount, int) or isinstance(amount, bool) or not minimum <= amount <= maximum:
                errors.append(f"rate_limit.{key} outside allowed bounds")

    normalized = {
        "connector_id": descriptor["connector_id"],
        "provider": descriptor["provider"],
        "capabilities": descriptor["capabilities"],
        "scopes": sorted(scopes),
        "operations": sorted(valid_operations),
        "allowed_domains": sorted(domains),
        "data_class": descriptor["data_class"],
        "risk_level": descriptor["risk_level"],
        "rate_limit": limits,
        "runtime_enabled": False,
    }
    result = {
        "decision": "ACCEPT_FOR_ADAPTER_REVIEW" if not errors else "DENY",
        "valid": not errors,
        "runtime_enabled": False,
        "connector_id": descriptor["connector_id"],
        "normalized_capability_contract": normalized,
        "errors": errors,
    }
    result["contract_hash"] = sha256(canonical_json(normalized))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--descriptor", required=True)
    args = parser.parse_args()
    try:
        descriptor = json.loads(Path(args.descriptor).read_text(encoding="utf-8"))
        result = validate_connector(descriptor)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0 if result["valid"] else 2
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
