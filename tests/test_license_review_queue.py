"""Synthetic license-review queue contracts; authored, not executed."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.export_license_review import (
    LicenseReviewError,
    build_license_review_queue,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "supply_chain" / "cyclonedx_pair_cases.json"


def _sboms():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return {
        "npm": fixture["npm_sbom"],
        "pypi": fixture["python_sbom"],
    }


class LicenseReviewQueueTests(unittest.TestCase):
    def test_synthetic_sboms_produce_pending_rows_without_auto_approval(self):
        result = build_license_review_queue(_sboms())
        self.assertEqual(result["component_count"], 2)
        self.assertEqual(result["license_rows"], 2)
        self.assertTrue(result["all_decisions_pending"])
        self.assertTrue(all(row["decision"] == "PENDING" for row in result["rows"]))
        self.assertTrue(all(row["review_status"] == "PENDING_HUMAN_REVIEW" for row in result["rows"]))

    def test_missing_license_is_explicitly_flagged(self):
        sboms = _sboms()
        del sboms["npm"]["components"][0]["licenses"]
        result = build_license_review_queue(sboms)
        row = next(item for item in result["rows"] if item["ecosystem"] == "npm")
        self.assertEqual(row["classification"], "MISSING_DECLARATION")
        self.assertEqual(row["review_status"], "MISSING_LICENSE_EVIDENCE")
        self.assertEqual(row["decision"], "PENDING")

    def test_spdx_expression_is_not_automatically_approved(self):
        sboms = _sboms()
        sboms["npm"]["components"][0]["licenses"] = [{"expression": "MIT OR Apache-2.0"}]
        result = build_license_review_queue(sboms)
        row = next(item for item in result["rows"] if item["ecosystem"] == "npm")
        self.assertEqual(row["classification"], "SPDX_EXPRESSION_PENDING_REVIEW")
        self.assertEqual(row["review_status"], "PENDING_HUMAN_REVIEW")
        self.assertEqual(row["decision"], "PENDING")

    def test_noassertion_and_custom_name_require_manual_review(self):
        sboms = _sboms()
        sboms["npm"]["components"][0]["licenses"] = [
            {"license": {"id": "NOASSERTION"}},
            {"license": {"name": "Vendor custom terms"}},
        ]
        result = build_license_review_queue(sboms)
        rows = [item for item in result["rows"] if item["ecosystem"] == "npm"]
        self.assertEqual(
            {item["classification"] for item in rows},
            {"NO_ASSERTION", "CUSTOM_OR_UNMAPPED_NAME"},
        )
        self.assertTrue(all(item["review_status"] == "MANUAL_REVIEW_REQUIRED" for item in rows))

    def test_rows_are_sorted_and_have_no_reviewer_or_decision_attached(self):
        result = build_license_review_queue(_sboms())
        order = [(row["ecosystem"], row["component"].casefold(), row["version"]) for row in result["rows"]]
        self.assertEqual(order, sorted(order))
        self.assertTrue(all(row["reviewer"] is None for row in result["rows"]))
        self.assertTrue(all(row["reviewed_at"] is None for row in result["rows"]))
        self.assertTrue(all(row["decision_evidence"] is None for row in result["rows"]))

    def test_missing_component_provenance_is_rejected(self):
        sboms = _sboms()
        broken = copy.deepcopy(sboms["pypi"])
        del broken["components"][0]["purl"]
        sboms["pypi"] = broken
        with self.assertRaisesRegex(LicenseReviewError, "name, version and purl"):
            build_license_review_queue(sboms)

    def test_both_ecosystems_are_required(self):
        with self.assertRaisesRegex(LicenseReviewError, "both npm and pypi"):
            build_license_review_queue({"npm": _sboms()["npm"]})


if __name__ == "__main__":
    unittest.main()
