"""Positive and adversarial contract tests for final evidence governance. NOT RUN."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.check_final_evidence_bundle import FinalEvidenceError, validate_bundle

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "docs/testing/test-cases.v1.json"
FINAL_SHA = "a" * 40


def _catalog():
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _valid_bundle(catalog):
    ci_runs = [{
        "run_id": 70001,
        "commit_sha": FINAL_SHA,
        "workflow": "CI",
        "conclusion": "success",
    }]
    reviews = []
    decisions = []
    records = []
    for case in catalog["cases"]:
        if case["state"] == "INDEPENDENT_REVIEW_REQUIRED":
            review_id = "REV-" + case["case_id"]
            reviews.append({
                "review_id": review_id,
                "commit_sha": FINAL_SHA,
                "reviewer_role": "independent-editor-or-security-reviewer",
                "independent": True,
                "decision": "APPROVED",
                "case_ids": [case["case_id"]],
                "reference": "synthetic-review-reference",
            })
            records.append({
                "case_id": case["case_id"], "status": "PASS", "commit_sha": FINAL_SHA,
                "verification_type": "independent_review", "execution_status": "REVIEWED",
                "review_id": review_id,
            })
        else:
            if case["state"] == "OWNER_DECISION_REQUIRED":
                decisions.append({
                    "decision_id": "DEC-" + case["case_id"],
                    "commit_sha": FINAL_SHA,
                    "approved": True,
                    "approver_role": "Owner",
                    "case_ids": [case["case_id"]],
                    "reference": "synthetic-owner-decision-reference",
                })
            records.append({
                "case_id": case["case_id"], "status": "PASS", "commit_sha": FINAL_SHA,
                "verification_type": "automated", "execution_status": "EXECUTED",
                "command": "python -m pytest <synthetic-case>",
                "workflow_run_id": 70001,
            })
    return {
        "schema_version": 1,
        "repository": "Neopram/whetzy",
        "validation_mode": "final",
        "frozen": True,
        "final_sha": FINAL_SHA,
        "ci_runs": ci_runs,
        "cases": records,
        "independent_reviews": reviews,
        "owner_decisions": decisions,
        "open_blockers": [],
        "owner_approval": {
            "commit_sha": FINAL_SHA,
            "approved": True,
            "approver_role": "Owner",
            "reference": "synthetic-owner-final-approval",
        },
    }


class FinalEvidenceBundleTests(unittest.TestCase):
    def test_complete_exact_sha_bundle_is_only_declared_evidence_complete(self):
        catalog = _catalog()
        summary = validate_bundle(catalog, _valid_bundle(catalog))
        self.assertEqual(summary["cases"], len(catalog["cases"]))
        self.assertEqual(summary["verdict"], "ACCEPTANCE_EVIDENCE_COMPLETE_NO_DEPLOY")

    def test_mixed_case_sha_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["cases"][0]["commit_sha"] = "b" * 40
        with self.assertRaisesRegex(FinalEvidenceError, "belongs to another SHA"):
            validate_bundle(catalog, bundle)

    def test_successful_non_ci_workflow_cannot_satisfy_release(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["ci_runs"][0]["workflow"] = "Cloudflare Pages"
        with self.assertRaisesRegex(FinalEvidenceError, "not the required CI workflow"):
            validate_bundle(catalog, bundle)

    def test_missing_case_evidence_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["cases"].pop()
        with self.assertRaisesRegex(FinalEvidenceError, "coverage mismatch"):
            validate_bundle(catalog, bundle)

    def test_skipped_or_flaky_case_is_never_pass(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["cases"][0]["status"] = "SKIP"
        with self.assertRaisesRegex(FinalEvidenceError, "non-accepted status SKIP"):
            validate_bundle(catalog, bundle)

    def test_automated_pass_without_successful_run_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["ci_runs"][0]["conclusion"] = "failure"
        with self.assertRaisesRegex(FinalEvidenceError, "not successful"):
            validate_bundle(catalog, bundle)

    def test_missing_independent_review_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["independent_reviews"].clear()
        with self.assertRaisesRegex(FinalEvidenceError, "lacks a scoped independent review"):
            validate_bundle(catalog, bundle)

    def test_independent_review_cannot_cover_an_automated_case(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["independent_reviews"][0]["case_ids"] = ["QA-01-001"]
        with self.assertRaisesRegex(FinalEvidenceError, "valid independent-review case_ids"):
            validate_bundle(catalog, bundle)

    def test_owner_decision_cannot_approve_an_ordinary_test_case(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["owner_decisions"][0]["case_ids"] = ["QA-01-001"]
        with self.assertRaisesRegex(FinalEvidenceError, "valid Owner-blocked catalogue case_ids"):
            validate_bundle(catalog, bundle)

    def test_non_string_status_is_rejected_without_type_error(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["cases"][0]["status"] = []
        with self.assertRaisesRegex(FinalEvidenceError, "status must be a string"):
            validate_bundle(catalog, bundle)

    def test_owner_decision_is_required_for_owner_blocked_cases(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["owner_decisions"].clear()
        with self.assertRaisesRegex(FinalEvidenceError, "lacks an exact-SHA Owner decision"):
            validate_bundle(catalog, bundle)

    def test_wrong_sha_owner_approval_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["owner_approval"]["commit_sha"] = "b" * 40
        with self.assertRaisesRegex(FinalEvidenceError, "Owner approval"):
            validate_bundle(catalog, bundle)

    def test_open_release_blocker_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["open_blockers"] = ["P0 sandbox"]
        with self.assertRaisesRegex(FinalEvidenceError, "open_blockers"):
            validate_bundle(catalog, bundle)

    def test_owner_decision_cannot_approve_an_unknown_case(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["owner_decisions"][0]["case_ids"] = ["QA-99-999"]
        with self.assertRaisesRegex(FinalEvidenceError, "valid Owner-blocked catalogue case_ids"):
            validate_bundle(catalog, bundle)

    def test_duplicate_owner_decision_id_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["owner_decisions"].append(copy.deepcopy(bundle["owner_decisions"][0]))
        with self.assertRaisesRegex(FinalEvidenceError, "duplicate Owner decision id"):
            validate_bundle(catalog, bundle)

    def test_deferred_mode_cannot_be_submitted_as_final_bundle(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["validation_mode"] = "deferred"
        with self.assertRaisesRegex(FinalEvidenceError, "frozen in final validation mode"):
            validate_bundle(catalog, bundle)


    def test_boolean_workflow_run_id_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["ci_runs"][0]["run_id"] = True
        with self.assertRaisesRegex(FinalEvidenceError, "positive integer"):
            validate_bundle(catalog, bundle)

    def test_duplicate_workflow_run_id_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["ci_runs"].append(copy.deepcopy(bundle["ci_runs"][0]))
        with self.assertRaisesRegex(FinalEvidenceError, "duplicate workflow run_id"):
            validate_bundle(catalog, bundle)

    def test_duplicate_case_evidence_record_is_rejected(self):
        catalog = _catalog()
        bundle = _valid_bundle(catalog)
        bundle["cases"].append(copy.deepcopy(bundle["cases"][0]))
        with self.assertRaisesRegex(FinalEvidenceError, "duplicate case evidence record"):
            validate_bundle(catalog, bundle)


if __name__ == "__main__":
    unittest.main()
