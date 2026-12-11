"""Adversarial tests for bounded hierarchical WAOS campaign planning."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from waos_hierarchy import InvalidHierarchy, plan, validate  # noqa: E402

SPEC = ROOT / "docs" / "AGENT_OS" / "PROMPT_SCRIPTS" / "hierarchy.v1.json"


def load():
    return json.loads(SPEC.read_text(encoding="utf-8"))


def rejects(spec, expected):
    try:
        validate(spec)
    except InvalidHierarchy as exc:
        assert expected in str(exc)
    else:
        raise AssertionError(f"invalid hierarchy accepted: {expected}")


def test_plan_is_deterministic_and_does_not_authorize_execution():
    spec = load()
    assert plan(spec) == plan(copy.deepcopy(spec))
    result = plan(spec)
    assert result["execution_authorized"] is False
    assert result["node_count"] == 7


def test_dependencies_precede_dependents():
    result = plan(load())
    positions = {item["id"]: item["sequence"] for item in result["execution_order"]}
    for item in load()["nodes"]:
        for dependency in item["depends_on"]:
            assert positions[dependency] < positions[item["id"]]


def test_rejects_duplicate_ids():
    spec = load()
    spec["nodes"][1]["id"] = spec["nodes"][0]["id"]
    rejects(spec, "duplicate")


def test_rejects_unknown_dependency():
    spec = load()
    spec["nodes"][1]["depends_on"] = ["missing"]
    rejects(spec, "unknown dependency")


def test_rejects_dependency_cycle():
    spec = load()
    node = next(item for item in spec["nodes"] if item["id"] == "forensic-audit")
    node["depends_on"] = ["test-matrix"]
    rejects(spec, "dependency cycle")


def test_rejects_parent_cycle():
    spec = load()
    spec["nodes"][0]["parent_id"] = "release-readiness"
    rejects(spec, "parent cycle")


def test_rejects_budget_overrun():
    spec = load()
    spec["nodes"][0]["budget"]["max_tokens"] = 900000
    rejects(spec, "aggregate max_total_tokens")


def test_rejects_depth_excess():
    spec = load()
    spec["budget"]["max_depth"] = 1
    rejects(spec, "max_depth")


def test_rejects_missing_hard_denial():
    spec = load()
    spec["reserved_actions"].remove("deploy")
    rejects(spec, "reserved actions")


def test_cli_emits_stable_plan(tmp_path: Path):
    output = tmp_path / "plan.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "waos_hierarchy.py"),
         "--spec", str(SPEC), "--output", str(output)],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["execution_authorized"] is False
    assert len(data["plan_sha256"]) == 64
