#!/usr/bin/env python3
"""Regression tests for the read-only session-start readiness classifier."""

import unittest

from session_start import classify_state


class SessionStartReadinessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pr = {"state": "open", "merged": False, "head": {"sha": "abc123"}}
        self.upstream = {"ref": "origin/feature", "ahead": 0, "behind": 0}

    def evaluate(self, **overrides):
        values = {
            "branch": "feature/session-work",
            "expected_branch": "feature/session-work",
            "local_head": "abc123",
            "dirty_paths": [],
            "commits_after_checkpoint": [],
            "upstream": self.upstream,
            "remote_pr": self.pr,
            "runs": [{"head_sha": "abc123", "status": "completed", "conclusion": "failure"}],
        }
        values.update(overrides)
        return classify_state(**values)

    def test_ready_when_remote_head_matches_and_no_ci_is_active(self) -> None:
        result = self.evaluate()
        self.assertEqual(result["status"], "READY")
        self.assertTrue(result["safe_to_edit"])
        self.assertTrue(result["safe_to_commit_or_push"])

    def test_active_exact_head_ci_blocks_mutations(self) -> None:
        result = self.evaluate(runs=[{"head_sha": "abc123", "status": "in_progress"}])
        self.assertEqual(result["status"], "WAITING_CI")
        self.assertFalse(result["safe_to_edit"])

    def test_commits_after_checkpoint_require_reconciliation(self) -> None:
        result = self.evaluate(commits_after_checkpoint=["def456 fix"])
        self.assertEqual(result["status"], "RECONCILIATION_REQUIRED")
        self.assertFalse(result["safe_to_edit"])

    def test_dirty_worktree_is_a_hard_stop(self) -> None:
        result = self.evaluate(dirty_paths=["backend/app/main.py"])
        self.assertEqual(result["status"], "STOP")
        self.assertFalse(result["safe_to_edit"])

    def test_wrong_or_protected_branch_is_a_hard_stop(self) -> None:
        self.assertEqual(self.evaluate(branch="master")["status"], "STOP")
        self.assertEqual(self.evaluate(branch="other")["status"], "STOP")

    def test_remote_head_mismatch_is_a_hard_stop(self) -> None:
        result = self.evaluate(remote_pr={"state": "open", "merged": False, "head": {"sha": "oldsha"}})
        self.assertEqual(result["status"], "STOP")

    def test_closed_or_merged_pr_is_a_hard_stop(self) -> None:
        result = self.evaluate(remote_pr={"state": "closed", "merged": True, "head": {"sha": "abc123"}})
        self.assertEqual(result["status"], "STOP")

    def test_remote_unavailable_does_not_claim_ready(self) -> None:
        result = self.evaluate(remote_pr=None, runs=None)
        self.assertEqual(result["status"], "REMOTE_UNVERIFIED")
        self.assertFalse(result["safe_to_edit"])

    def test_missing_exact_head_ci_blocks_mutations(self) -> None:
        result = self.evaluate(runs=[])
        self.assertEqual(result["status"], "CI_NOT_FOUND")
        self.assertFalse(result["safe_to_edit"])

    def test_branch_behind_upstream_is_a_hard_stop(self) -> None:
        result = self.evaluate(upstream={"ref": "origin/feature", "ahead": 0, "behind": 2})
        self.assertEqual(result["status"], "STOP")


    def test_deferred_validation_allows_authoring_but_never_release(self) -> None:
        result = self.evaluate(runs=[], validation_deferred=True, deferred_contract_valid=True)
        self.assertEqual(result["status"], "VALIDATION_DEFERRED")
        self.assertTrue(result["safe_to_edit"])
        self.assertTrue(result["safe_to_commit_or_push"])
        self.assertFalse(result["safe_to_merge_or_deploy"])

    def test_deferred_validation_without_contract_is_a_hard_stop(self) -> None:
        result = self.evaluate(runs=[], validation_deferred=True, deferred_contract_valid=False)
        self.assertEqual(result["status"], "STOP")
        self.assertFalse(result["safe_to_edit"])
        self.assertFalse(result["safe_to_commit_or_push"])

    def test_deferred_mode_does_not_override_active_ci_or_reconciliation(self) -> None:
        active = self.evaluate(runs=[{"head_sha":"abc123","status":"in_progress"}],
                                validation_deferred=True, deferred_contract_valid=True)
        unreconciled = self.evaluate(runs=[], commits_after_checkpoint=["def456"],
                                     validation_deferred=True, deferred_contract_valid=True)
        self.assertEqual(active["status"], "WAITING_CI")
        self.assertEqual(unreconciled["status"], "RECONCILIATION_REQUIRED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
