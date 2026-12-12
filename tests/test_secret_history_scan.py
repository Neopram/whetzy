"""Synthetic tests for the pinned, redacted history-scan runner; authored, not executed."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.check_secret_history import (
    LINUX_X64_SHA256,
    PINNED_VERSION,
    SecretHistoryScanError,
    build_scan_command,
    is_pinned_version,
    run_history_scan,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "supply_chain" / "secret_history_cases.json"


def _fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class SecretHistoryScanTests(unittest.TestCase):
    def test_scanner_release_and_published_asset_checksum_match_fixture(self):
        fixture = _fixture()
        self.assertEqual(PINNED_VERSION, fixture["scanner"]["version"])
        self.assertEqual(LINUX_X64_SHA256, fixture["scanner"]["sha256"])
        self.assertEqual(fixture["scanner"]["report_format"], "sarif")

    def test_version_gate_accepts_only_the_pinned_release(self):
        fixture = _fixture()
        self.assertTrue(is_pinned_version(fixture["version_outputs"]["valid"]))
        self.assertFalse(is_pinned_version(fixture["version_outputs"]["missing"]))
        self.assertFalse(is_pinned_version(fixture["version_outputs"]["wrong"]))

    def test_scan_command_covers_all_reachable_refs_and_redacts_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp) / "repo"
            repository.mkdir()
            (repository / ".git").mkdir()
            report = Path(tmp) / "reports" / "gitleaks.sarif"
            command = build_scan_command("gitleaks", repository)
        self.assertEqual(command[1], "git")
        self.assertIn("--redact", command)
        self.assertIn("--report-format", command)
        self.assertIn("json", command)
        self.assertIn("--log-opts=--all", command)
        self.assertEqual(command[-1], str(repository.resolve()))
        self.assertNotIn("--report-path", command)

    def test_scan_report_is_redacted_json_on_stdout_not_a_persisted_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp) / "repo"
            repository.mkdir()
            (repository / ".git").mkdir()
            command = build_scan_command("gitleaks", repository)
        self.assertIn("--redact", command)
        self.assertIn("--report-format", command)
        self.assertIn("json", command)
        self.assertNotIn("--report-path", command)

    def test_scan_requires_real_git_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(SecretHistoryScanError, "metadata is missing"):
                build_scan_command("gitleaks", tmp, Path(tmp).parent / "report.sarif")

    @patch("scripts.check_secret_history.subprocess.run")
    def test_wrapper_checks_version_then_runs_history_scan(self, mocked_run):
        fixture = _fixture()
        mocked_run.side_effect = [
            type("Completed", (), {"returncode": 0, "stdout": fixture["version_outputs"]["valid"], "stderr": ""})(),
            type("Completed", (), {"returncode": 0})(),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp) / "repo"
            repository.mkdir()
            (repository / ".git").mkdir()
            result = run_history_scan("gitleaks", repository)
        self.assertEqual(result, 0)
        self.assertEqual(mocked_run.call_count, 2)
        command = mocked_run.call_args_list[1].args[0]
        self.assertIn("--log-opts=--all", command)
        self.assertIn("--redact", command)

    @patch("scripts.check_secret_history.subprocess.run")
    def test_wrong_scanner_version_stops_before_history_scan(self, mocked_run):
        fixture = _fixture()
        mocked_run.return_value = type(
            "Completed", (),
            {"returncode": 0, "stdout": fixture["version_outputs"]["wrong"], "stderr": ""},
        )()
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp) / "repo"
            repository.mkdir()
            (repository / ".git").mkdir()
            with self.assertRaisesRegex(SecretHistoryScanError, "exactly version"):
                run_history_scan("gitleaks", repository, Path(tmp) / "report.sarif")
        self.assertEqual(mocked_run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
