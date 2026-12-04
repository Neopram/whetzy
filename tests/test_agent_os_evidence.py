"""Generation 4 exact-SHA evidence and release-readiness gate tests."""
import copy
import hashlib
import json
from pathlib import Path

from scripts.agent_os_evidence import verify_bundle

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = json.loads(
    (ROOT / "docs/AGENT_OS/evidence/example.json").read_text(encoding="utf-8")
)


def verify(bundle=None, **kwargs):
    return verify_bundle(copy.deepcopy(BUNDLE if bundle is None else bundle), **kwargs)


def test_complete_exact_sha_bundle_is_ready():
    report = verify()
    assert report["decision"] == "READY"
    assert report["ready"] is True
    assert report["execution_enabled"] is False
    assert len(report["report_hash"]) == 64


def test_ci_from_different_commit_blocks_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["ci_runs"][0]["head_sha"] = "b" * 40
    report = verify(bundle)
    assert report["ready"] is False
    assert any("exact commit SHA" in error for error in report["errors"])


def test_failed_ci_blocks_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["ci_runs"][0]["conclusion"] = "failure"
    assert verify(bundle)["decision"] == "BLOCKED"


def test_failed_or_wrong_sha_test_result_blocks_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["test_results"][0]["result"] = "failed"
    assert verify(bundle)["ready"] is False
    bundle = copy.deepcopy(BUNDLE)
    bundle["test_results"][0]["commit_sha"] = "b" * 40
    assert verify(bundle)["ready"] is False


def test_claim_without_evidence_is_blocked():
    bundle = copy.deepcopy(BUNDLE)
    bundle["claims"][0]["evidence_refs"] = []
    assert verify(bundle)["ready"] is False


def test_claim_with_unknown_evidence_reference_is_blocked():
    bundle = copy.deepcopy(BUNDLE)
    bundle["claims"][0]["evidence_refs"] = ["missing-evidence"]
    assert verify(bundle)["ready"] is False


def test_missing_independent_review_blocks_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["approvals"]["independent_reviewed"] = False
    assert verify(bundle)["ready"] is False


def test_review_on_different_commit_blocks_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["approvals"]["reviewed_sha"] = "b" * 40
    assert verify(bundle)["ready"] is False


def test_open_findings_block_readiness():
    bundle = copy.deepcopy(BUNDLE)
    bundle["open_findings"] = 1
    assert verify(bundle)["ready"] is False


def test_repo_file_evidence_is_verified_against_local_bytes(tmp_path):
    bundle = copy.deepcopy(BUNDLE)
    artifact = tmp_path / "source.txt"
    artifact.write_text("verifiable source evidence", encoding="utf-8")
    bundle["evidence"].append({
        "id": "source-file",
        "kind": "repo_file",
        "locator": "source.txt",
        "commit_sha": bundle["commit_sha"],
        "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
    })
    bundle["claims"][0]["evidence_refs"].append("source-file")
    assert verify(bundle, root=tmp_path)["ready"] is True
    bundle["evidence"][-1]["sha256"] = "0" * 64
    report = verify(bundle, root=tmp_path)
    assert report["ready"] is False
    assert any("digest mismatch" in error for error in report["errors"])


def test_repo_file_path_traversal_is_blocked():
    bundle = copy.deepcopy(BUNDLE)
    bundle["evidence"].append({
        "id": "escape",
        "kind": "repo_file",
        "locator": "../outside.txt",
        "commit_sha": bundle["commit_sha"],
        "sha256": "0" * 64,
    })
    bundle["claims"][0]["evidence_refs"].append("escape")
    report = verify(bundle)
    assert report["ready"] is False
    assert any("traversal" in error for error in report["errors"])


def test_malformed_bundle_is_blocked_without_exception():
    assert verify_bundle([])["decision"] == "BLOCKED"


def test_non_string_evidence_reference_is_blocked():
    bundle = copy.deepcopy(BUNDLE)
    bundle["claims"][0]["evidence_refs"] = [{"untrusted": "object"}]
    assert verify(bundle)["ready"] is False
