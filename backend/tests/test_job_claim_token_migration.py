"""Safety tests for the reversible background-job claim-token migration."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "20261130_job_claim_token.py"
)


def _load_migration():
    spec = importlib.util.spec_from_file_location("job_claim_token_migration", MIGRATION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _ScalarResult:
    def __init__(self, value: int) -> None:
        self.value = value

    def scalar_one(self) -> int:
        return self.value


class _Bind:
    def __init__(self, active_claims: int) -> None:
        self.active_claims = active_claims
        self.statements: list[str] = []

    def execute(self, statement):
        self.statements.append(str(statement))
        return _ScalarResult(self.active_claims)


def test_downgrade_refuses_to_drop_live_claim_ownership(monkeypatch) -> None:
    migration = _load_migration()
    bind = _Bind(active_claims=2)
    dropped: list[tuple[str, str]] = []
    migration.op = SimpleNamespace(
        get_bind=lambda: bind,
        drop_column=lambda table, column: dropped.append((table, column)),
    )

    with pytest.raises(RuntimeError, match="2 job claim token"):
        migration.downgrade()

    assert dropped == []
    assert "claim_token IS NOT NULL" in bind.statements[0]


def test_downgrade_can_remove_empty_claim_token_column(monkeypatch) -> None:
    migration = _load_migration()
    bind = _Bind(active_claims=0)
    dropped: list[tuple[str, str]] = []
    migration.op = SimpleNamespace(
        get_bind=lambda: bind,
        drop_column=lambda table, column: dropped.append((table, column)),
    )

    migration.downgrade()

    assert dropped == [("jobs", "claim_token")]
