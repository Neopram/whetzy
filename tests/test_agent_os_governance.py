"""Generation 2 policy and provenance regression tests."""
import copy
import json
from pathlib import Path

import pytest

from scripts.agent_os_governance import (
    build_execution_plan,
    create_ledger_event,
    evaluate_policy,
    normalize_repo_path,
    verify_ledger,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "docs/AGENT_OS/tasks/example.json").read_text(encoding="utf-8"))


def manifest_for_write():
    data = copy.deepcopy(MANIFEST)
    data["mode"] = "implementation"
    data["allowed_branches"] = ["feat/waos-generation2-*"]
    data["allowed_paths"] = ["docs/AGENT_OS/**", "scripts/**", "tests/**"]
    data["max_changed_files"] = 3
    data["max_changed_lines"] = 300
    data["tools"] = ["repo_read", "git_read", "github_read", "repo_write_allowlisted", "run_tests", "github_pr_write"]
    data["approval"] = {
        "owner_required": True,
        "independent_review_required": True,
        "reserved_actions": ["github_pr_write"],
    }
    return data


def test_read_only_plan_is_deterministic_and_non_executable():
    data = copy.deepcopy(MANIFEST)
    data["approval"]["independent_review_required"] = False
    actions = [{"kind": "read_repo"}, {"kind": "run_tests"}]
    first = build_execution_plan(data, actions, branch="work/waos-generation1-expansion-2026-12-04")
    second = build_execution_plan(data, actions, branch="work/waos-generation1-expansion-2026-12-04")
    assert first == second
    assert first["policy_decision"]["decision"] == "ALLOW"
    assert first["execution_enabled"] is False


def test_write_requires_owner_and_independent_approval():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "write_file", "path": "docs/AGENT_OS/README.md", "changed_lines": 12}],
        branch="feat/waos-generation2-governance-2026-12-04",
    )
    assert result["decision"] == "NEEDS_APPROVAL"
    codes = {item["code"] for item in result["findings"]}
    assert {"OWNER_APPROVAL_REQUIRED", "INDEPENDENT_REVIEW_REQUIRED"} <= codes


def test_approved_in_scope_write_is_allowed():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "write_file", "path": "docs/AGENT_OS/README.md", "changed_lines": 12}],
        branch="feat/waos-generation2-governance-2026-12-04",
        owner_approved=True,
        independent_reviewed=True,
    )
    assert result["decision"] == "ALLOW"


def test_path_escape_is_denied_even_with_approval():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "write_file", "path": "../secrets.txt", "changed_lines": 1}],
        branch="feat/waos-generation2-governance-2026-12-04",
        owner_approved=True,
        independent_reviewed=True,
    )
    assert result["decision"] == "DENY"
    assert any(item["code"] == "UNSAFE_PATH" for item in result["findings"])


@pytest.mark.parametrize("path", ["../x", "a/../../x", "/etc/passwd", "C:/Windows/x", r"a\..\x", ".", ""])
def test_normalize_repo_path_rejects_unsafe_paths(path):
    with pytest.raises(ValueError):
        normalize_repo_path(path)


def test_branch_and_path_scope_are_enforced():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "write_file", "path": "src/secret.py", "changed_lines": 1}],
        branch="main",
        owner_approved=True,
        independent_reviewed=True,
    )
    codes = {item["code"] for item in result["findings"]}
    assert result["decision"] == "DENY"
    assert {"BRANCH_OUT_OF_SCOPE", "PATH_OUT_OF_SCOPE"} <= codes


def test_hard_denials_cannot_be_overridden_by_approval():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "deploy"}],
        branch="feat/waos-generation2-governance-2026-12-04",
        owner_approved=True,
        independent_reviewed=True,
    )
    assert result["decision"] == "DENY"
    assert any(item["code"] == "HARD_DENIAL" for item in result["findings"])


def test_diff_budgets_are_enforced():
    result = evaluate_policy(
        manifest_for_write(),
        [
            {"kind": "write_file", "path": "docs/AGENT_OS/a.json", "changed_lines": 200},
            {"kind": "write_file", "path": "docs/AGENT_OS/b.json", "changed_lines": 200},
            {"kind": "write_file", "path": "docs/AGENT_OS/c.json", "changed_lines": 200},
            {"kind": "write_file", "path": "docs/AGENT_OS/d.json", "changed_lines": 1},
        ],
        branch="feat/waos-generation2-governance-2026-12-04",
        owner_approved=True,
        independent_reviewed=True,
    )
    codes = {item["code"] for item in result["findings"]}
    assert result["decision"] == "DENY"
    assert {"FILE_BUDGET_EXCEEDED", "LINE_BUDGET_EXCEEDED"} <= codes


def test_pull_request_publication_requires_approval():
    result = evaluate_policy(
        manifest_for_write(),
        [{"kind": "github_pr_write"}],
        branch="feat/waos-generation2-governance-2026-12-04",
    )
    assert result["decision"] == "NEEDS_APPROVAL"


def test_hash_chained_ledger_verifies_and_detects_tampering():
    first = create_ledger_event({"kind": "task_created", "prompt_id": "test"}, sequence=1)
    second = create_ledger_event(
        {"kind": "policy_evaluated", "decision": "ALLOW"},
        sequence=2,
        previous_hash=first["event_hash"],
    )
    assert verify_ledger([first, second])["valid"] is True
    tampered = copy.deepcopy(second)
    tampered["event"]["decision"] = "DENY"
    assert verify_ledger([first, tampered])["valid"] is False


def test_ledger_rejects_broken_chain():
    first = create_ledger_event({"kind": "start"}, sequence=1)
    second = create_ledger_event({"kind": "finish"}, sequence=2, previous_hash="0" * 64)
    assert verify_ledger([first, second])["valid"] is False


def test_malformed_action_is_denied_without_crashing():
    result = evaluate_policy(MANIFEST, [None], branch="work/waos-generation1-expansion-2026-12-04")
    assert result["decision"] == "DENY"
    assert any(item["code"] == "INVALID_ACTION" for item in result["findings"])


def test_malformed_ledger_record_is_reported_as_invalid():
    result = verify_ledger([None])
    assert result["valid"] is False
