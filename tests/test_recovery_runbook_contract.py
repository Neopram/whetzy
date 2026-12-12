"""Static recovery and rollback guardrails; authored, not executed."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNBOOK = ROOT / "docs" / "RUNBOOK.md"
DRILL = ROOT / "docs" / "testing" / "operations" / "rollback-drill.md"
RESTORE_SMOKE = ROOT / "scripts" / "db_restore_test.sh"
FIXTURE = ROOT / "tests" / "fixtures" / "operations" / "restore_contracts.json"


class RecoveryRunbookContractTests(unittest.TestCase):
    def test_runbook_forbids_generic_production_alembic_downgrade(self):
        runbook = RUNBOOK.read_text(encoding="utf-8")
        self.assertIn("Do not run a generic", runbook)
        self.assertIn("alembic downgrade -1", runbook)
        self.assertNotRegex(
            runbook,
            re.compile(r"If migration was applied:\s*alembic downgrade -1 against the prod DB", re.I),
        )

    def test_runbook_requires_owner_approval_before_production_recovery_or_cutover(self):
        runbook = RUNBOOK.read_text(encoding="utf-8")
        self.assertIn("explicit Owner authorization", runbook)
        self.assertIn("does not authorize replacing a production database", runbook)
        self.assertIn("Restore into an isolated local target", runbook)

    def test_rollback_drill_requires_exact_sha_and_isolated_staging(self):
        drill = DRILL.read_text(encoding="utf-8")
        self.assertIn("isolated staging only", drill)
        self.assertIn("Full source commit SHA", drill)
        self.assertIn("Exact from/to revisions", drill)
        self.assertIn("Owner-approved", drill)
        self.assertIn("NOT RUN", drill)
        self.assertIn("RPO/RTO", drill)

    def test_restore_smoke_refuses_non_loopback_or_unacknowledged_targets(self):
        script = RESTORE_SMOKE.read_text(encoding="utf-8")
        self.assertIn('WHETZY_RESTORE_TEST_ACK:-', script)
        self.assertIn('!= "DISPOSABLE_ONLY"', script)
        self.assertIn("localhost|127.0.0.1|::1", script)
        self.assertIn('DB_PORT" != "5433"', script)

    def test_fixture_contains_only_synthetic_restore_metadata(self):
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self.assertEqual(fixture["policy"], "SYNTHETIC_ONLY_NO_LIVE_SERVICES")
        self.assertFalse(fixture["backup"]["contains_real_data"])
        self.assertFalse(fixture["forbidden"]["real_personal_data"])
        self.assertFalse(fixture["forbidden"]["live_credentials"])
        self.assertTrue(fixture["restore"]["target_must_differ_from_source"])
        self.assertTrue(fixture["restore"]["target_must_be_empty"])
        self.assertEqual(fixture["restore"]["restore_transaction"], "single")
        scenarios = {item["id"] for item in fixture["scenarios"]}
        self.assertIn("checksum_mismatch", scenarios)
        self.assertIn("truncated_archive", scenarios)
        self.assertIn("restore_failure", scenarios)


if __name__ == "__main__":
    unittest.main()
