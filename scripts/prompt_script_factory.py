#!/usr/bin/env python3
"""Deterministic, bounded factory for large WAOS prompt-script campaigns.

This tool validates campaign blueprints and compiles prompts. It never dispatches
agents, executes prompt instructions, invokes connectors or changes product code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from agent_os import (
    InvalidManifest,
    OS_DIR,
    ROOT,
    render,
    resolve_packages,
    safe_relative_path,
    validate_manifest,
    validate_packages,
    validate_registry,
)

CAMPAIGN_PATH = OS_DIR / "PROMPT_SCRIPTS" / "campaign.v1.json"
CAMPAIGN_REQUIRED = {
    "schema_version", "campaign_id", "target_repo", "base_sha",
    "allowed_branches", "allowed_paths", "budget", "reserved_actions", "items",
}
ITEM_REQUIRED = {
    "id", "title", "objective", "mode", "acceptance", "tests",
    "stop_conditions", "output_contract",
}
SHA = re.compile(r"^[0-9a-f]{40}$")
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
MODES = {"inspect", "documentation", "implementation", "verification", "integration"}
BUDGET_KEYS = {"max_iterations", "max_tokens", "max_seconds", "max_tool_calls"}


class InvalidCampaign(ValueError):
    """Raised when a prompt campaign is malformed or exceeds its contract."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InvalidCampaign(f"cannot read {path}: {exc}") from exc


def validate_campaign(campaign: dict[str, Any] | None = None) -> tuple[dict, dict, dict]:
    registry = validate_registry()
    library = validate_packages(registry)
    data = campaign if campaign is not None else load_json(CAMPAIGN_PATH)
    if not isinstance(data, dict) or set(data) != CAMPAIGN_REQUIRED:
        raise InvalidCampaign("campaign keys must match the v1 contract exactly")
    if data["schema_version"] != "1.0.0" or data["target_repo"] != "Neopram/whetzy":
        raise InvalidCampaign("unsupported campaign schema or target repository")
    if not isinstance(data["campaign_id"], str) or not SLUG.fullmatch(data["campaign_id"]):
        raise InvalidCampaign("invalid campaign_id")
    if not isinstance(data["base_sha"], str) or not SHA.fullmatch(data["base_sha"]):
        raise InvalidCampaign("base_sha must be an exact 40-character SHA")

    for field in ("allowed_branches", "allowed_paths", "reserved_actions", "items"):
        if not isinstance(data[field], list) or not data[field]:
            raise InvalidCampaign(f"{field} must be a non-empty array")
    if any(not isinstance(item, str) or not item.strip() for item in data["allowed_branches"]):
        raise InvalidCampaign("allowed_branches contains invalid values")
    if len(data["allowed_branches"]) != len(set(data["allowed_branches"])):
        raise InvalidCampaign("duplicate allowed branch")
    if any(not isinstance(item, str) or not safe_relative_path(item) for item in data["allowed_paths"]):
        raise InvalidCampaign("allowed_paths contains an unsafe path")
    if any(not isinstance(item, str) or not item.strip() for item in data["reserved_actions"]):
        raise InvalidCampaign("reserved_actions contains invalid values")

    budget = data["budget"]
    if not isinstance(budget, dict) or set(budget) != BUDGET_KEYS:
        raise InvalidCampaign("invalid campaign budget contract")
    limits = {
        "max_iterations": (1, 5),
        "max_tokens": (256, 100000),
        "max_seconds": (30, 14400),
        "max_tool_calls": (1, 500),
    }
    for key, (minimum, maximum) in limits.items():
        value = budget[key]
        if not isinstance(value, int) or isinstance(value, bool) or not minimum <= value <= maximum:
            raise InvalidCampaign(f"budget.{key} out of bounds")

    package_index = {package["id"]: package for package in library["packages"]}
    seen: set[str] = set()
    for item in data["items"]:
        if not isinstance(item, dict) or set(item) != ITEM_REQUIRED:
            raise InvalidCampaign("every campaign item must match the item contract exactly")
        if not isinstance(item["id"], str) or not SLUG.fullmatch(item["id"]) or item["id"] in seen:
            raise InvalidCampaign(f"invalid or duplicate prompt script id: {item.get('id')}")
        seen.add(item["id"])
        if not isinstance(item["title"], str) or not 5 <= len(item["title"]) <= 120:
            raise InvalidCampaign(f"invalid title for {item['id']}")
        if not isinstance(item["objective"], str) or not 40 <= len(item["objective"]) <= 4000:
            raise InvalidCampaign(f"invalid objective for {item['id']}")
        if item["mode"] not in MODES:
            raise InvalidCampaign(f"unsupported mode for {item['id']}")
        if not isinstance(item["acceptance"], list) or not item["acceptance"]:
            raise InvalidCampaign(f"acceptance criteria missing for {item['id']}")
        for field in ("tests", "stop_conditions", "output_contract"):
            if not isinstance(item[field], list) or not item[field]:
                raise InvalidCampaign(f"{field} missing for {item['id']}")
        if any(not isinstance(value, str) or len(value) < 5 for value in item["acceptance"] + item["tests"] + item["stop_conditions"] + item["output_contract"]):
            raise InvalidCampaign(f"invalid list entry in {item['id']}")
        package_id = item["id"]
        if package_id not in package_index:
            raise InvalidCampaign(f"no WAOS package mapped to prompt script: {package_id}")

    return data, registry, library


def build_manifest(item: dict[str, Any], campaign: dict[str, Any], registry: dict, library: dict) -> dict:
    package_id = item["id"]
    resolved = resolve_packages([package_id], library)
    role_ids = sorted({role for package in resolved for role in package["required_roles"]})
    tool_ids = sorted({tool for package in resolved for tool in package["tools"]})
    write_mode = item["mode"] in {"implementation", "integration"}
    return {
        "schema_version": "1.1.0",
        "prompt_id": f"waos.mass.{item['id']}",
        "target_repo": campaign["target_repo"],
        "objective": item["objective"],
        "mode": item["mode"],
        "base_sha": campaign["base_sha"],
        "allowed_branches": campaign["allowed_branches"],
        "allowed_paths": campaign["allowed_paths"],
        "max_changed_files": 0 if item["mode"] == "inspect" else 30,
        "max_changed_lines": 0 if item["mode"] == "inspect" else 5000,
        "roles": role_ids,
        "packages": [package_id],
        "tools": tool_ids,
        "data_class": "INTERNAL",
        "budget": campaign["budget"],
        "acceptance": item["acceptance"],
        "tests": item["tests"],
        "stop_conditions": item["stop_conditions"],
        "approval": {
            "owner_required": True,
            "independent_review_required": True,
            "reserved_actions": campaign["reserved_actions"],
        },
        "rollback": (
            "Preserve the branch and exact-SHA evidence. Revert only an owner-approved, "
            "isolated commit; never reset, force-push, merge or deploy."
        ),
        "output_contract": item["output_contract"],
    }


def compile_campaign(campaign: dict | None = None) -> list[tuple[str, str]]:
    data, registry, library = validate_campaign(campaign)
    compiled: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory(prefix="waos-prompt-manifests-") as temp_dir:
        temp_root = Path(temp_dir)
        for item in data["items"]:
            manifest = build_manifest(item, data, registry, library)
            manifest_path = temp_root / f"{item['id']}.json"
            manifest_path.write_text(
                json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                encoding="utf-8",
            )
            validate_manifest(manifest_path, registry, library)
            compiled.append((item["id"], render(manifest_path)))
    return compiled


def write_outputs(output_dir: Path, compiled: list[tuple[str, str]], overwrite: bool = False) -> dict:
    output_dir = output_dir.expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    if not output_dir.is_dir():
        raise InvalidCampaign("output path is not a directory")

    index_items = []
    for prompt_id, content in compiled:
        destination = output_dir / f"{prompt_id}.prompt.md"
        if destination.is_symlink():
            raise InvalidCampaign(f"refusing to write through symlink: {destination.name}")
        if destination.exists() and not overwrite:
            raise InvalidCampaign(f"output exists; pass --overwrite to replace: {destination.name}")
        destination.write_text(content, encoding="utf-8")
        index_items.append({
            "id": prompt_id,
            "file": destination.name,
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "bytes": len(content.encode("utf-8")),
        })

    index = {
        "campaign": "whetzy-massive-prompt-scripts-v1",
        "script_count": len(index_items),
        "prompts": index_items,
    }
    index_path = output_dir / "index.json"
    if index_path.is_symlink():
        raise InvalidCampaign("refusing to write through index symlink")
    if index_path.exists() and not overwrite:
        raise InvalidCampaign("index.json exists; pass --overwrite to replace")
    index_path.write_text(json.dumps(index, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate")
    render_parser = subparsers.add_parser("render")
    render_parser.add_argument("--output-dir", required=True)
    render_parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            campaign, _, library = validate_campaign()
            compiled = compile_campaign(campaign)
            print(
                f"VALID: campaign={campaign['campaign_id']} scripts={len(compiled)} "
                f"packages={len(library['packages'])} base_sha={campaign['base_sha']}"
            )
            return 0
        compiled = compile_campaign()
        index = write_outputs(Path(args.output_dir), compiled, overwrite=args.overwrite)
        print(f"COMPILED: {index['script_count']} prompt scripts -> {Path(args.output_dir).expanduser().resolve()}")
        for item in index["prompts"]:
            print(f"{item['id']} sha256={item['sha256']} bytes={item['bytes']}")
        return 0
    except (InvalidCampaign, InvalidManifest, AssertionError, OSError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
