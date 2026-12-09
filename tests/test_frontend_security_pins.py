"""Static regressions for frontend security pins. Authored, not executed."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.check_frontend_security_pins import SecurityPinError, validate_security_pins

ROOT = Path(__file__).resolve().parents[1]


def _load():
    package = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    lock = json.loads((ROOT / "frontend/package-lock.json").read_text(encoding="utf-8"))
    return package, lock


class FrontendSecurityPinTests(unittest.TestCase):
    def test_repository_security_overrides_match_lockfile(self):
        package, lock = _load()
        result = validate_security_pins(package, lock)
        self.assertEqual(result["overrides"], 7)
        self.assertEqual(result["lock_entries"], 9)

    def test_vulnerable_override_regression_is_rejected(self):
        package, lock = _load()
        package = copy.deepcopy(package)
        package["overrides"]["cross-spawn"] = "7.0.6"
        with self.assertRaisesRegex(SecurityPinError, "security override mismatch"):
            validate_security_pins(package, lock)

    def test_lockfile_version_drift_is_rejected(self):
        package, lock = _load()
        lock = copy.deepcopy(lock)
        lock["packages"]["node_modules/ws"]["version"] = "8.22.2"
        with self.assertRaisesRegex(SecurityPinError, "version mismatch"):
            validate_security_pins(package, lock)

    def test_node_engine_declares_the_minimum_required_by_the_pinned_toolchain(self):
        package, lock = _load()
        package = copy.deepcopy(package)
        package["engines"]["node"] = ">=20.19.0"
        with self.assertRaisesRegex(SecurityPinError, "Node.js engine must be >=22.0.0"):
            validate_security_pins(package, lock)

    def test_lockfile_transitive_graph_must_follow_patched_glob_and_minimatch(self):
        package, lock = _load()
        lock = copy.deepcopy(lock)
        lock["packages"]["node_modules/glob"]["dependencies"]["path-scurry"] = "^2.0.2"
        with self.assertRaisesRegex(SecurityPinError, "path-scurry"):
            validate_security_pins(package, lock)


if __name__ == "__main__":
    unittest.main()
