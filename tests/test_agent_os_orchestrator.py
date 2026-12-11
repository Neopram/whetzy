"""Generation 3 deterministic mission DAG regression tests."""
import copy
import json
from pathlib import Path

import pytest

from scripts.agent_os_orchestrator import InvalidMission, compile_mission

ROOT = Path(__file__).resolve().parents[1]
MISSION = json.loads(
    (ROOT / "docs/AGENT_OS/missions/example.json").read_text(encoding="utf-8")
)
REGISTRY = json.loads(
    (ROOT / "docs/AGENT_OS/registry.json").read_text(encoding="utf-8")
)
PACKAGES = json.loads(
    (ROOT / "docs/AGENT_OS/packages.json").read_text(encoding="utf-8")
)
KNOWN_ROLES = {item["id"] for item in REGISTRY["roles"]}
KNOWN_PACKAGES = {item["id"] for item in PACKAGES["packages"]}


def compile_example(mission=None):
    return compile_mission(
        copy.deepcopy(MISSION if mission is None else mission),
        known_roles=KNOWN_ROLES,
        known_packages=KNOWN_PACKAGES,
    )


def test_mission_compiles_to_deterministic_non_executable_plan():
    first = compile_example()
    second = compile_example()
    assert first == second
    assert first["parallel_waves"] == [
        ["inventory-baseline"],
        ["implement-approved-scope"],
        ["verify-and-review"],
    ]
    assert first["execution_enabled"] is False
    assert first["dispatch_enabled"] is False
    assert len(first["plan_hash"]) == 64


def test_independent_tasks_share_a_parallel_wave():
    mission = copy.deepcopy(MISSION)
    independent = copy.deepcopy(mission["tasks"][0])
    independent["id"] = "independent-doc-audit"
    independent["objective"] = "Inspect the documentation corpus independently and report missing or contradictory evidence."
    independent["roles"] = ["documentation-engineer"]
    independent["packages"] = ["documentation"]
    mission["tasks"].append(independent)
    mission["budget"] = {
        "max_iterations": 8,
        "max_tokens": 66000,
        "max_seconds": 4200,
        "max_tool_calls": 130,
    }
    plan = compile_example(mission)
    assert plan["parallel_waves"][0] == [
        "independent-doc-audit",
        "inventory-baseline",
    ]


def test_unknown_dependency_is_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][1]["depends_on"] = ["missing-task"]
    with pytest.raises(InvalidMission, match="unknown dependencies"):
        compile_example(mission)


def test_dependency_cycle_is_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][0]["depends_on"] = ["verify-and-review"]
    with pytest.raises(InvalidMission, match="cycle"):
        compile_example(mission)


def test_write_task_requires_owner_and_independent_approval():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][1]["approval"]["owner_required"] = False
    with pytest.raises(InvalidMission, match="requires owner"):
        compile_example(mission)


def test_aggregate_budget_cannot_exceed_mission_ceiling():
    mission = copy.deepcopy(MISSION)
    mission["budget"]["max_tokens"] = 1000
    with pytest.raises(InvalidMission, match="aggregate max_tokens"):
        compile_example(mission)


def test_unknown_role_is_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][0]["roles"] = ["unknown-specialist"]
    with pytest.raises(InvalidMission, match="unknown role"):
        compile_example(mission)


def test_unknown_package_is_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][0]["packages"] = ["unknown-package"]
    with pytest.raises(InvalidMission, match="unknown package"):
        compile_example(mission)


def test_missing_expected_evidence_is_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][0]["expected_evidence"] = []
    with pytest.raises(InvalidMission, match="expected_evidence"):
        compile_example(mission)


def test_duplicate_task_ids_are_rejected():
    mission = copy.deepcopy(MISSION)
    mission["tasks"][1]["id"] = mission["tasks"][0]["id"]
    with pytest.raises(InvalidMission, match="duplicate task id"):
        compile_example(mission)
