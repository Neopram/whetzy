"""Regression tests for the acceptance matrix contract. Authored, not executed."""
from __future__ import annotations
import copy
import json
import unittest
from pathlib import Path
from scripts.check_acceptance_matrix import MatrixValidationError, load_matrix, validate_payload

MATRIX_PATH = Path(__file__).resolve().parents[1] / "docs" / "testing" / "acceptance-matrix.v1.json"


class AcceptanceMatrixTests(unittest.TestCase):
    def _payload(self):
        return json.loads(MATRIX_PATH.read_text(encoding="utf-8"))

    def test_repository_matrix_has_unique_families_and_final_gate(self):
        summary = load_matrix()
        self.assertGreaterEqual(summary["families"], 20)
        self.assertEqual(summary["families"], summary["unique_ids"])
        self.assertEqual(summary["policy"], "DEFERRED_UNTIL_FINAL_ACCEPTANCE")

    def test_duplicate_family_ids_are_rejected(self):
        payload = self._payload()
        payload["families"].append(copy.deepcopy(payload["families"][0]))
        with self.assertRaisesRegex(MatrixValidationError, "duplicate family id"):
            validate_payload(payload)

    def test_merge_before_final_pass_is_rejected(self):
        payload = self._payload()
        payload["final_gate"]["merge_or_deploy_before_pass"] = True
        with self.assertRaisesRegex(MatrixValidationError, "merge_or_deploy_before_pass"):
            validate_payload(payload)

    def test_case_level_registries_are_required(self):
        payload = self._payload()
        payload.pop("case_catalog")
        with self.assertRaisesRegex(MatrixValidationError, "case_catalog"):
            validate_payload(payload)

    def test_final_evidence_bundle_schema_reference_is_required(self):
        payload = self._payload()
        payload.pop("final_evidence_bundle_schema")
        with self.assertRaisesRegex(MatrixValidationError, "final_evidence_bundle_schema"):
            validate_payload(payload)

    def test_deferred_mode_must_forbid_execution(self):
        payload = self._payload()
        payload["deferred_mode_contract"]["forbidden"].remove("execute_tests")
        with self.assertRaisesRegex(MatrixValidationError, "forbidden operations"):
            validate_payload(payload)


if __name__ == "__main__":
    unittest.main()
