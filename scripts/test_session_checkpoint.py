#!/usr/bin/env python3
"""Standard-library regression tests for session_checkpoint.py."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT_SOURCE = Path(__file__).with_name("session_checkpoint.py")


def run_git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=root, text=True, capture_output=True, check=True
    )


class SessionCheckpointCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="whetzy-checkpoint-test-")
        self.root = Path(self.temp.name)
        (self.root / "scripts").mkdir()
        (self.root / "docs").mkdir()
        shutil.copy2(SCRIPT_SOURCE, self.root / "scripts" / "session_checkpoint.py")
        run_git(self.root, "init")
        run_git(self.root, "checkout", "-b", "feat/checkpoint-test")
        run_git(self.root, "config", "user.name", "Checkpoint Test")
        run_git(self.root, "config", "user.email", "checkpoint@example.invalid")
        (self.root / "README.md").write_text("baseline\n", encoding="utf-8")
        run_git(self.root, "add", "README.md", "scripts/session_checkpoint.py")
        run_git(self.root, "commit", "-m", "test: baseline")
        self.script = self.root / "scripts" / "session_checkpoint.py"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def invoke(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            cwd=self.root, text=True, capture_output=True, check=False,
            env={**os.environ, "PYTHONUTF8": "1"},
        )

    def test_save_commit_and_resume_exact_task(self) -> None:
        saved = self.invoke(
            "save", "--task", "P0-CONTINUITY", "--substep", "implement-and-test-cli",
            "--next-action", "inspect exact-SHA CI run",
            "--pending", "rerun CI on updated branch",
            "--verification", "baseline branch and HEAD inspected",
            "--ci-run", "46725749717", "--ci-status", "queued", "--commit",
        )
        self.assertEqual(saved.returncode, 0, saved.stderr + saved.stdout)
        self.assertIn("CHECKPOINT_COMMITTED", saved.stdout)
        resumed = self.invoke("resume")
        self.assertEqual(resumed.returncode, 0, resumed.stderr + resumed.stdout)
        payload = json.loads(resumed.stdout)
        self.assertEqual(payload["result"], "RESUME_OK")
        self.assertEqual(payload["active_task"], "P0-CONTINUITY")
        self.assertEqual(payload["substep"], "implement-and-test-cli")
        self.assertEqual(payload["last_ci_run"]["run_id"], "46725749717")
        self.assertEqual(payload["pending_actions"], ["rerun CI on updated branch"])
        self.assertEqual(payload["current_uncommitted_paths"], [])

    def test_dirty_worktree_is_rejected_unless_explicitly_recorded(self) -> None:
        (self.root / "README.md").write_text("uncommitted change\n", encoding="utf-8")
        common = ["save", "--task", "T1", "--substep", "dirty-check", "--next-action", "commit the code"]
        rejected = self.invoke(*common)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("Uncommitted files exist", rejected.stderr)
        allowed = self.invoke(*common, "--allow-dirty", "--commit")
        self.assertEqual(allowed.returncode, 0, allowed.stderr + allowed.stdout)
        resumed = self.invoke("resume")
        self.assertEqual(resumed.returncode, 0, resumed.stderr + resumed.stdout)
        payload = json.loads(resumed.stdout)
        self.assertEqual(payload["uncommitted_paths_recorded_at_checkpoint"], ["README.md"])
        self.assertEqual(payload["current_uncommitted_paths"], ["README.md"])

    def test_resume_refuses_a_different_branch(self) -> None:
        saved = self.invoke(
            "save", "--task", "T1", "--substep", "saved",
            "--next-action", "continue", "--commit",
        )
        self.assertEqual(saved.returncode, 0, saved.stderr + saved.stdout)
        run_git(self.root, "checkout", "-b", "other-branch")
        resumed = self.invoke("resume")
        self.assertEqual(resumed.returncode, 2)
        self.assertIn("differs from checkpoint branch", resumed.stderr)

    def test_protected_branch_is_refused(self) -> None:
        run_git(self.root, "checkout", "-b", "master")
        saved = self.invoke(
            "save", "--task", "T1", "--substep", "saved",
            "--next-action", "continue", "--commit",
        )
        self.assertEqual(saved.returncode, 2)
        self.assertIn("Refusing to checkpoint protected branch", saved.stderr)

    def test_validate_rejects_malformed_checkpoint(self) -> None:
        (self.root / "docs" / "SESSION_CHECKPOINT.json").write_text(
            '{"schema_version": 99}\n', encoding="utf-8"
        )
        result = self.invoke("validate")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing required fields", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
