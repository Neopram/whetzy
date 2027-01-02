"""Generation 5 connector contract and least-privilege regression tests."""
import copy
import json
from pathlib import Path

from scripts.agent_os_connectors import validate_connector

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTOR = json.loads(
    (ROOT / "docs/AGENT_OS/connectors/github-readonly.example.json").read_text(encoding="utf-8")
)


def validate(descriptor=None):
    return validate_connector(copy.deepcopy(DESCRIPTOR if descriptor is None else descriptor))


def test_read_only_connector_contract_is_accepted_for_review_only():
    result = validate()
    assert result["valid"] is True
    assert result["decision"] == "ACCEPT_FOR_ADAPTER_REVIEW"
    assert result["runtime_enabled"] is False
    assert len(result["contract_hash"]) == 64


def test_runtime_cannot_be_enabled_in_generation_five():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["enabled"] = True
    assert validate(descriptor)["valid"] is False


def test_wildcard_permission_scope_is_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["scopes"] = ["*"]
    assert validate(descriptor)["valid"] is False


def test_wildcard_egress_domain_is_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["allowed_domains"] = ["*.github.com"]
    assert validate(descriptor)["valid"] is False


def test_secret_material_is_never_accepted_in_descriptor():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["access_token"] = "not-a-real-token"
    assert validate(descriptor)["valid"] is False


def test_hard_denied_operations_are_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["operations"] = ["repository.read", "pull_request.merge"]
    assert validate(descriptor)["valid"] is False


def test_unknown_operations_are_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["operations"] = ["repository.read", "arbitrary.shell"]
    assert validate(descriptor)["valid"] is False


def test_write_operations_require_both_approvals():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["operations"] = ["repository.read", "pull_request.create"]
    assert validate(descriptor)["valid"] is False
    descriptor["approval"] = {
        "owner_required": True,
        "independent_review_required": True,
    }
    assert validate(descriptor)["valid"] is True


def test_high_risk_connector_requires_both_approvals():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["risk_level"] = "high"
    assert validate(descriptor)["valid"] is False


def test_rate_limit_out_of_bounds_is_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["rate_limit"]["max_requests_per_minute"] = 10000
    assert validate(descriptor)["valid"] is False


def test_sensitive_data_classification_is_rejected():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["data_class"] = "SENSITIVE"
    assert validate(descriptor)["valid"] is False


def test_malformed_operation_types_are_denied_without_crashing():
    descriptor = copy.deepcopy(DESCRIPTOR)
    descriptor["operations"] = [["nested"]]
    assert validate(descriptor)["valid"] is False
