"""Negative/positive regressions for the QA case catalogue. Authored, not executed."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.check_test_case_catalog import TestCaseCatalogError, validate_payloads

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs/testing/acceptance-matrix.v1.json"
CATALOG_PATH = ROOT / "docs/testing/test-cases.v1.json"
FIXTURE_PATH = ROOT / "docs/testing/fixture-catalog.v1.json"


def _payloads():
    return tuple(
        json.loads(path.read_text(encoding="utf-8"))
        for path in (MATRIX_PATH, CATALOG_PATH, FIXTURE_PATH)
    )


class TestCaseCatalogContractTests(unittest.TestCase):
    def test_repository_catalog_covers_every_family_and_fixture(self):
        matrix, catalog, fixtures = _payloads()
        summary = validate_payloads(matrix, catalog, fixtures)
        self.assertEqual(summary["families"], 24)
        self.assertEqual(summary["cases"], 97)
        self.assertGreaterEqual(summary["fixtures"], 20)
        self.assertEqual(summary["execution_policy"], "DEFERRED_UNTIL_FINAL_ACCEPTANCE")

    def test_duplicate_case_identifier_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"].append(copy.deepcopy(catalog["cases"][0]))
        catalog["total_cases"] += 1
        matrix["test_case_count"] += 1
        with self.assertRaisesRegex(TestCaseCatalogError, "duplicate case_id"):
            validate_payloads(matrix, catalog, fixtures)

    def test_unknown_family_reference_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"][0]["family_id"] = "QA-99"
        with self.assertRaisesRegex(TestCaseCatalogError, "unknown family"):
            validate_payloads(matrix, catalog, fixtures)

    def test_unknown_fixture_reference_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"][0]["fixture_id"] = "FX-NOT-REGISTERED"
        with self.assertRaisesRegex(TestCaseCatalogError, "unknown fixture"):
            validate_payloads(matrix, catalog, fixtures)

    def test_case_cannot_claim_execution_in_deferred_mode(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"][0]["execution_status"] = "PASS"
        with self.assertRaisesRegex(TestCaseCatalogError, "must remain NOT_RUN"):
            validate_payloads(matrix, catalog, fixtures)

    def test_fabricated_execution_evidence_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"][0]["workflow_run_id"] = 123456
        with self.assertRaisesRegex(TestCaseCatalogError, "fabricated execution evidence"):
            validate_payloads(matrix, catalog, fixtures)

    def test_matrix_case_count_must_match_case_catalogue(self):
        matrix, catalog, fixtures = _payloads()
        matrix = copy.deepcopy(matrix)
        matrix["test_case_count"] -= 1
        with self.assertRaisesRegex(TestCaseCatalogError, "test_case_count"):
            validate_payloads(matrix, catalog, fixtures)

    def test_matrix_fixture_count_must_match_fixture_catalogue(self):
        matrix, catalog, fixtures = _payloads()
        matrix = copy.deepcopy(matrix)
        matrix["fixture_count"] -= 1
        with self.assertRaisesRegex(TestCaseCatalogError, "fixture_count"):
            validate_payloads(matrix, catalog, fixtures)

    def test_owner_blocked_case_requires_explicit_decision_reference(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        case = next(item for item in catalog["cases"] if item["state"] == "OWNER_DECISION_REQUIRED")
        case["owner_decision_ref"] = None
        with self.assertRaisesRegex(TestCaseCatalogError, "requires an explicit Owner decision"):
            validate_payloads(matrix, catalog, fixtures)

    def test_fixture_with_real_pii_or_live_provider_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        fixtures = copy.deepcopy(fixtures)
        fixtures["fixtures"][0]["contains_real_pii"] = True
        with self.assertRaisesRegex(TestCaseCatalogError, "must not contain real PII"):
            validate_payloads(matrix, catalog, fixtures)

    def test_path_traversal_is_rejected(self):
        matrix, catalog, fixtures = _payloads()
        catalog = copy.deepcopy(catalog)
        catalog["cases"][0]["target_path"] = "../../production"
        with self.assertRaisesRegex(TestCaseCatalogError, "must not escape the repository"):
            validate_payloads(matrix, catalog, fixtures)


if __name__ == "__main__":
    unittest.main()
