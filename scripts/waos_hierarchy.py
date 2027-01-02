#!/usr/bin/env python3
"""Validate and deterministically plan bounded hierarchical WAOS campaigns.

Planning only: this module never dispatches agents, runs tools, or writes product code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SPEC = ROOT / "docs" / "AGENT_OS" / "PROMPT_SCRIPTS" / "hierarchy.v1.json"
REQUIRED = {"schema_version", "campaign_id", "target_repo", "base_sha", "budget", "reserved_actions", "nodes"}
NODE_REQUIRED = {"id", "parent_id", "prompt_script_id", "depends_on", "objective", "budget"}
BUDGET_KEYS = {"max_nodes", "max_depth", "max_total_tokens", "max_total_seconds", "max_total_tool_calls"}
NODE_BUDGET_KEYS = {"max_tokens", "max_seconds", "max_tool_calls"}
RESERVED = {"merge", "deploy", "production_migration", "secret_read", "credential_export", "permission_escalation", "billing_change"}


class InvalidHierarchy(ValueError):
    """Raised when a hierarchical campaign violates its contract."""


def _positive_int(value: Any, label: str, maximum: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= maximum:
        raise InvalidHierarchy(f"{label} must be an integer in [1, {maximum}]")


def validate(spec: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(spec, dict) or set(spec) != REQUIRED:
        raise InvalidHierarchy("hierarchy keys must match the v1 contract exactly")
    if spec["schema_version"] != "1.0.0" or spec["target_repo"] != "Neopram/whetzy":
        raise InvalidHierarchy("unsupported schema or target repository")
    if not isinstance(spec["campaign_id"], str) or not spec["campaign_id"].strip():
        raise InvalidHierarchy("campaign_id is required")
    sha = spec["base_sha"]
    if not isinstance(sha, str) or len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise InvalidHierarchy("base_sha must be an exact lowercase 40-character SHA")
    budget = spec["budget"]
    if not isinstance(budget, dict) or set(budget) != BUDGET_KEYS:
        raise InvalidHierarchy("invalid global budget keys")
    maxima = {"max_nodes": 10000, "max_depth": 100, "max_total_tokens": 10000000,
              "max_total_seconds": 604800, "max_total_tool_calls": 100000}
    for key, maximum in maxima.items():
        _positive_int(budget[key], f"budget.{key}", maximum)
    actions = spec["reserved_actions"]
    if not isinstance(actions, list) or not RESERVED.issubset(set(actions)):
        raise InvalidHierarchy("reserved actions must include every hard-denied action")
    nodes = spec["nodes"]
    if not isinstance(nodes, list) or not nodes or len(nodes) > budget["max_nodes"]:
        raise InvalidHierarchy("nodes must be non-empty and within max_nodes")

    index: dict[str, dict[str, Any]] = {}
    for node in nodes:
        if not isinstance(node, dict) or set(node) != NODE_REQUIRED:
            raise InvalidHierarchy("every node must match the node contract exactly")
        node_id = node["id"]
        if not isinstance(node_id, str) or not node_id.strip() or node_id in index:
            raise InvalidHierarchy(f"invalid or duplicate node id: {node_id}")
        if not isinstance(node["prompt_script_id"], str) or not node["prompt_script_id"].strip():
            raise InvalidHierarchy(f"missing prompt_script_id for {node_id}")
        if not isinstance(node["objective"], str) or len(node["objective"]) < 20:
            raise InvalidHierarchy(f"objective too short for {node_id}")
        deps = node["depends_on"]
        if not isinstance(deps, list) or any(not isinstance(dep, str) for dep in deps):
            raise InvalidHierarchy(f"depends_on must be a string array for {node_id}")
        if len(deps) != len(set(deps)) or node_id in deps:
            raise InvalidHierarchy(f"duplicate or self dependency for {node_id}")
        nb = node["budget"]
        if not isinstance(nb, dict) or set(nb) != NODE_BUDGET_KEYS:
            raise InvalidHierarchy(f"invalid node budget for {node_id}")
        _positive_int(nb["max_tokens"], f"{node_id}.max_tokens", 1000000)
        _positive_int(nb["max_seconds"], f"{node_id}.max_seconds", 86400)
        _positive_int(nb["max_tool_calls"], f"{node_id}.max_tool_calls", 10000)
        parent = node["parent_id"]
        if parent is not None and (not isinstance(parent, str) or not parent.strip()):
            raise InvalidHierarchy(f"invalid parent_id for {node_id}")
        index[node_id] = node

    for node_id, node in index.items():
        parent = node["parent_id"]
        if parent is not None and parent not in index:
            raise InvalidHierarchy(f"unknown parent {parent} for {node_id}")
        for dep in node["depends_on"]:
            if dep not in index:
                raise InvalidHierarchy(f"unknown dependency {dep} for {node_id}")
            if dep == parent:
                raise InvalidHierarchy(f"node {node_id} cannot depend on its parent")

    # Parent hierarchy must be acyclic and bounded independently of task dependencies.
    depths: dict[str, int] = {}
    def depth(node_id: str, trail: set[str]) -> int:
        if node_id in trail:
            raise InvalidHierarchy(f"parent cycle detected at {node_id}")
        if node_id in depths:
            return depths[node_id]
        parent = index[node_id]["parent_id"]
        value = 0 if parent is None else depth(parent, trail | {node_id}) + 1
        if value >= budget["max_depth"]:
            raise InvalidHierarchy(f"hierarchy exceeds max_depth at {node_id}")
        depths[node_id] = value
        return value
    for node_id in index:
        depth(node_id, set())

    totals = {key: sum(node["budget"][field] for node in nodes)
              for key, field in (("max_total_tokens", "max_tokens"),
                                 ("max_total_seconds", "max_seconds"),
                                 ("max_total_tool_calls", "max_tool_calls"))}
    for key, total in totals.items():
        if total > budget[key]:
            raise InvalidHierarchy(f"aggregate {key} exceeded: {total} > {budget[key]}")

    # Stable Kahn topological sort: ties are resolved lexicographically.
    remaining = {node_id: set(node["depends_on"]) for node_id, node in index.items()}
    ordered: list[dict[str, Any]] = []
    while remaining:
        ready = sorted(node_id for node_id, deps in remaining.items() if not deps)
        if not ready:
            raise InvalidHierarchy("dependency cycle detected")
        for node_id in ready:
            ordered.append(index[node_id])
            remaining.pop(node_id)
        for deps in remaining.values():
            deps.difference_update(ready)
    return ordered


def plan(spec: dict[str, Any]) -> dict[str, Any]:
    ordered = validate(spec)
    payload = {
        "campaign_id": spec["campaign_id"],
        "target_repo": spec["target_repo"],
        "base_sha": spec["base_sha"],
        "node_count": len(ordered),
        "execution_order": [
            {"sequence": i + 1, "id": node["id"], "parent_id": node["parent_id"],
             "prompt_script_id": node["prompt_script_id"], "depends_on": node["depends_on"]}
            for i, node in enumerate(ordered)
        ],
        "execution_authorized": False,
        "reserved_actions": sorted(spec["reserved_actions"]),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["plan_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        result = plan(spec)
        rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        print(f"VALID: campaign={result['campaign_id']} nodes={result['node_count']} plan_sha256={result['plan_sha256']}")
        return 0
    except (OSError, json.JSONDecodeError, InvalidHierarchy) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
