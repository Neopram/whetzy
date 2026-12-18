"""Synthetic offline supply-chain provenance regressions; authored, not executed."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.check_supply_chain_provenance import (
    SupplyChainError,
    build_provenance_summary,
    decode_tracked_text,
    find_high_confidence_secrets,
    validate_action_pins,
    validate_npm_lock,
    validate_python_requirements,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "supply_chain" / "provenance_cases.json"


def _fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class SupplyChainProvenanceTests(unittest.TestCase):
    def test_synthetic_provenance_inputs_are_accepted_but_reported_incomplete(self):
        fixture = _fixture()
        summary = build_provenance_summary(
            fixture["npm_lock"],
            fixture["python_requirements"],
            fixture["workflows"],
            fixture["secret_scan_safe_files"],
        )
        self.assertEqual(summary["npm_components"], 1)
        self.assertEqual(summary["python_direct_dependencies"], 1)
        self.assertEqual(summary["external_actions"], 1)
        self.assertFalse(summary["python_transitive_lock_available"])
        self.assertFalse(summary["sbom_generated"])
        self.assertFalse(summary["complete"])

    def test_npm_component_without_license_provenance_is_rejected(self):
        fixture = _fixture()
        with self.assertRaisesRegex(SupplyChainError, "license metadata is missing"):
            validate_npm_lock(fixture["negative_cases"]["missing_license"])

    def test_python_dependency_range_is_not_mistaken_for_an_exact_lock(self):
        fixture = _fixture()
        with self.assertRaisesRegex(SupplyChainError, "exact == pin"):
            validate_python_requirements(fixture["negative_cases"]["unlocked_python"])

    def test_workflow_action_branch_tag_is_rejected(self):
        fixture = _fixture()
        with self.assertRaisesRegex(SupplyChainError, "not pinned to a full commit SHA"):
            validate_action_pins({"ci.yml": fixture["negative_cases"]["unpinned_action"]})

    def test_recognizable_credential_shapes_are_reported_without_echoing_secret(self):
        synthetic_aws_key = "AKIA" + ("A" * 16)
        findings = find_high_confidence_secrets({"sample.py": f"ACCESS_KEY = '{synthetic_aws_key}'"})
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "aws_access_key")
        self.assertNotIn(synthetic_aws_key, json.dumps(findings))

    def test_tracked_markdown_is_included_in_bounded_text_scan(self):
        self.assertEqual(
            decode_tracked_text(b"Example documentation: use a VAPID public key.\n"),
            "Example documentation: use a VAPID public key.\n",
        )

    def test_binary_and_oversized_tracked_blobs_are_not_decoded(self):
        self.assertIsNone(decode_tracked_text(b"binary\x00payload"))
        self.assertIsNone(decode_tracked_text(b"x" * 9, max_file_bytes=8))

    def test_environment_variable_references_are_not_secrets(self):
        fixture = _fixture()
        self.assertEqual(find_high_confidence_secrets(fixture["secret_scan_safe_files"]), [])


if __name__ == "__main__":
    unittest.main()
