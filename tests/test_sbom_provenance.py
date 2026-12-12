"""Synthetic CycloneDX/lock inventory contract regressions; authored, not executed."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.check_sbom_provenance import (
    SbomProvenanceError,
    npm_lock_identities,
    python_lock_identities,
    validate_cyclonedx_sbom,
    validate_sbom_pair,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "supply_chain" / "cyclonedx_pair_cases.json"


def _fixture():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class SbomProvenanceTests(unittest.TestCase):
    def test_synthetic_npm_and_python_boms_match_frozen_lock_inventories(self):
        fixture = _fixture()
        result = validate_sbom_pair(
            fixture["npm_lock"],
            fixture["python_lock"],
            fixture["npm_sbom"],
            fixture["python_sbom"],
        )
        self.assertEqual(result["npm_components"], 1)
        self.assertEqual(result["python_components"], 1)
        self.assertTrue(result["lock_inventory_matches"])
        self.assertTrue(result["complete"])

    def test_npm_sbom_cannot_omit_or_add_packages_relative_to_lock(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["npm_sbom"])
        broken["components"][0]["purl"] = fixture["negative_cases"]["wrong_npm_inventory"]
        with self.assertRaisesRegex(SbomProvenanceError, "does not match its lock"):
            validate_sbom_pair(
                fixture["npm_lock"], fixture["python_lock"], broken, fixture["python_sbom"]
            )

    def test_component_without_license_metadata_is_rejected(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["npm_sbom"])
        del broken["components"][0]["licenses"]
        with self.assertRaisesRegex(SbomProvenanceError, "SPDX license ID or expression"):
            validate_cyclonedx_sbom(broken, "npm")

    def test_dangling_dependency_reference_is_rejected(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["npm_sbom"])
        broken["dependencies"][0]["dependsOn"] = [
            fixture["negative_cases"]["dangling_dependency"]
        ]
        with self.assertRaisesRegex(SbomProvenanceError, "unknown component"):
            validate_cyclonedx_sbom(broken, "npm")

    def test_unsupported_cyclonedx_version_is_rejected(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["python_sbom"])
        broken["specVersion"] = fixture["negative_cases"]["unknown_spec_version"]
        with self.assertRaisesRegex(SbomProvenanceError, "specVersion"):
            validate_cyclonedx_sbom(broken, "pypi")

    def test_component_without_dependency_graph_node_is_rejected(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["npm_sbom"])
        broken["dependencies"] = [{"ref": "frontend-root", "dependsOn": ["npm-left-pad"]}]
        with self.assertRaisesRegex(SbomProvenanceError, "omits component nodes"):
            validate_cyclonedx_sbom(broken, "npm")

    def test_invalid_sbom_timestamp_is_rejected(self):
        fixture = _fixture()
        broken = copy.deepcopy(fixture["npm_sbom"])
        broken["metadata"]["timestamp"] = "not-a-timestamp"
        with self.assertRaisesRegex(SbomProvenanceError, "ISO-8601"):
            validate_cyclonedx_sbom(broken, "npm")

    def test_python_lock_requires_exact_pinned_versions(self):
        with self.assertRaisesRegex(SbomProvenanceError, "no exact package==version"):
            python_lock_identities("requests>=2.0\n")

    def test_python_lock_rejects_a_pinned_package_without_artifact_hashes(self):
        with self.assertRaisesRegex(SbomProvenanceError, "no SHA-256 artifact hash"):
            python_lock_identities("certifi==2026.1.4 \\\n")

    def test_python_lock_accepts_environment_markers_with_sha256_hashes(self):
        lock = (
            "importlib-metadata==8.0.0; python_version < '3.13' \\\n"
            "    --hash=sha256:" + ("a" * 64) + "\n"
        )
        self.assertEqual(python_lock_identities(lock), {("importlib-metadata", "8.0.0")})

    def test_scoped_npm_package_identity_is_normalized(self):
        lock = {
            "lockfileVersion": 3,
            "packages": {
                "": {},
                "node_modules/@scope/package": {"version": "2.4.0"},
            },
        }
        self.assertEqual(npm_lock_identities(lock), {("@scope/package", "2.4.0")})


if __name__ == "__main__":
    unittest.main()
