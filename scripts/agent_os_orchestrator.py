#!/usr/bin/env python3
"""WAOS Generation 3: deterministic multi-agent mission DAG planner.

The planner validates and orders work. It never schedules workers or executes
commands, prompts, tools, connectors or repository mutations.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BUDGET_LIMITS = {
    "max_iterations": 50,
    "max_tokens": 500_000,
    "max_seconds": 86_400,
    "max_tool_calls": 2_500,
}
BUDGET_KEYS = tuple(BUDGET_LIMITS)
SLUG = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")


class InvalidMission(ValueError):
    """Raised when a mission graph or its governance contract is invalid."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _validate_budget(value: Any, label: str) -> dict[str, int]:
    if not isinstance(value, dict) or set(value) != set(BUDGET_KEYS):
        raise InvalidMission(f"{label} must contain exactly {list(BUDGET_KEYS)}")
    result: dict[str, int] = {}
    for key, maximum in BUDGET_LIMITS.items():
        amount = value[key]
        if not isinstance(amount, int) or isinstance(amount, bool) or not 1 <= amount <= maximum:
            raise InvalidMission(f"{label}.{key} is outside allowed bounds")
        result[key] = amount
    return result


def _validate_task(
    task: Any,
    known_roles: set[str] | None,
    known_packages: set[str] | None,
) -> dict[str, Any]:
    required = {
        "id", "objective", "depends_on", "roles", "packages", "budget",
        "write_scope", "approval", "acceptance", "expected_evidence",
        "stop_conditions",
    }
    if not isinstance(task, dict) or set(task) != required:
        raise InvalidMission(f"task must contain exactly {sorted(required)}")
    if not isinstance(task["id"], str) or not SLUG.fullmatch(task["id"]):
        raise InvalidMission("task id must be a stable lowercase slug")
    if not isinstance(task["objective"], str) or not 20 <= len(task["objective"]) <= 2000:
        raise InvalidMission(f"invalid objective for {task['id']}")
    for field in ("depends_on", "roles", "packages", "acceptance", "expected_evidence", "stop_conditions"):
        values = task[field]
        if not isinstance(values, list) or (field != "depends_on" and not values):
            raise InvalidMission(f"{task['id']}.{field} must be a non-empty list")
        if any(not isinstance(item, str) or not item.strip() for item in values):
            raise InvalidMission(f"{task['id']}.{field} contains an invalid entry")
        if len(values) != len(set(values)):
            raise InvalidMission(f"{task['id']}.{field} contains duplicates")
    if task["id"] in task["depends_on"]:
        raise InvalidMission(f"task cannot depend on itself: {task['id']}")
    if known_roles is not None and not set(task["roles"]).issubset(known_roles):
        raise InvalidMission(f"unknown role in task {task['id']}")
    if known_packages is not None and not set(task["packages"]).issubset(known_packages):
        raise InvalidMission(f"unknown package in task {task['id']}")
    if not isinstance(task["write_scope"], bool):
        raise InvalidMission(f"write_scope must be boolean for {task['id']}")
    approval = task["approval"]
    if not isinstance(approval, dict) or set(approval) != {"owner_required", "independent_review_required"}:
        raise InvalidMission(f"invalid approval contract for {task['id']}")
    if any(not isinstance(approval[key], bool) for key in approval):
        raise InvalidMission(f"approval flags must be booleans for {task['id']}")
    if task["write_scope"] and not all(approval.values()):
        raise InvalidMission(f"write task {task['id']} requires owner and independent approval")
    task = dict(task)
    task["budget"] = _validate_budget(task["budget"], f"task {task['id']} budget")
    return task


def compile_mission(
    mission: dict[str, Any],
    *,
    known_roles: set[str] | None = None,
    known_packages: set[str] | None = None,
) -> dict[str, Any]:
    """Validate a mission DAG and compile deterministic parallel execution waves."""
    required = {"schema_version", "mission_id", "target_repo", "base_sha", "budget", "tasks"}
    if not isinstance(mission, dict) or set(mission) != required:
        raise InvalidMission(f"mission must contain exactly {sorted(required)}")
    if mission["schema_version"] != "1.0.0":
        raise InvalidMission("unsupported mission schema version")
    if not isinstance(mission["mission_id"], str) or not SLUG.fullmatch(mission["mission_id"]):
        raise InvalidMission("invalid mission_id")
    if mission["target_repo"] != "Neopram/whetzy":
        raise InvalidMission("unsupported target repository")
    if not isinstance(mission["base_sha"], str) or not re.fullmatch(r"[0-9a-f]{40}", mission["base_sha"]):
        raise InvalidMission("base_sha must be an exact 40-character SHA")
    mission_budget = _validate_budget(mission["budget"], "mission budget")
    raw_tasks = mission["tasks"]
    if not isinstance(raw_tasks, list) or not 1 <= len(raw_tasks) <= 100:
        raise InvalidMission("mission must contain between 1 and 100 tasks")
    raw_ids = [task.get("id") for task in raw_tasks if isinstance(task, dict)]
    valid_raw_ids = [task_id for task_id in raw_ids if isinstance(task_id, str)]
    if len(valid_raw_ids) != len(set(valid_raw_ids)):
        raise InvalidMission("duplicate task id")
    tasks = [_validate_task(task, known_roles, known_packages) for task in raw_tasks]
    ids = [task["id"] for task in tasks]
    index = {task["id"]: task for task in tasks}
    for task in tasks:
        missing = set(task["depends_on"]) - set(index)
        if missing:
            raise InvalidMission(f"unknown dependencies for {task['id']}: {sorted(missing)}")

    remaining = set(ids)
    completed: set[str] = set()
    waves: list[list[str]] = []
    while remaining:
        ready = sorted(
            task_id for task_id in remaining
            if set(index[task_id]["depends_on"]).issubset(completed)
        )
        if not ready:
            raise InvalidMission(f"dependency cycle detected among: {sorted(remaining)}")
        waves.append(ready)
        completed.update(ready)
        remaining.difference_update(ready)

    aggregate = {key: sum(task["budget"][key] for task in tasks) for key in BUDGET_KEYS}
    for key, amount in aggregate.items():
        if amount > mission_budget[key]:
            raise InvalidMission(
                f"aggregate {key} reservation {amount} exceeds mission ceiling {mission_budget[key]}"
            )

    longest: dict[str, int] = {}
    for task_id in [item for wave in waves for item in wave]:
        task = index[task_id]
        parent_duration = max((longest[parent] for parent in task["depends_on"]), default=0)
        longest[task_id] = parent_duration + task["budget"]["max_seconds"]
    critical_path = max(longest.values(), default=0)

    plan = {
        "planner_version": "3.0.0",
        "mission_id": mission["mission_id"],
        "target_repo": mission["target_repo"],
        "base_sha": mission["base_sha"],
        "parallel_waves": waves,
        "task_count": len(tasks),
        "aggregate_budget": aggregate,
        "mission_budget_ceiling": mission_budget,
        "critical_path_seconds": critical_path,
        "tasks": [
            {
                "id": task_id,
                "depends_on": index[task_id]["depends_on"],
                "roles": index[task_id]["roles"],
                "packages": index[task_id]["packages"],
                "write_scope": index[task_id]["write_scope"],
                "approval": index[task_id]["approval"],
                "acceptance": index[task_id]["acceptance"],
                "expected_evidence": index[task_id]["expected_evidence"],
                "stop_conditions": index[task_id]["stop_conditions"],
                "budget": index[task_id]["budget"],
            }
            for wave in waves for task_id in wave
        ],
        "execution_enabled": False,
        "dispatch_enabled": False,
    }
    plan["plan_hash"] = sha256(canonical_json(plan))
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mission", required=True)
    args = parser.parse_args()
    try:
        mission = json.loads(Path(args.mission).read_text(encoding="utf-8"))
        registry = json.loads((ROOT / "docs/AGENT_OS/registry.json").read_text(encoding="utf-8"))
        packages = json.loads((ROOT / "docs/AGENT_OS/packages.json").read_text(encoding="utf-8"))
        known_roles = {role["id"] for role in registry["roles"]}
        known_packages = {package["id"] for package in packages["packages"]}
        result = compile_mission(
            mission,
            known_roles=known_roles,
            known_packages=known_packages,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, InvalidMission, KeyError, TypeError) as exc:
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
