"""Safety tests for the reversible background-job ownership and lease migration."""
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


def test_downgrade_refuses_to_drop_live_claim_and_lease_evidence() -> None:
    migration = _load_migration()
    bind = _Bind(active_claims=2)
    dropped: list[tuple[str, str]] = []
    dropped_indexes: list[tuple[str, str]] = []
    migration.op = SimpleNamespace(
        get_bind=lambda: bind,
        drop_column=lambda table, column: dropped.append((table, column)),
        drop_index=lambda index, table_name: dropped_indexes.append((table_name, index)),
    )

    with pytest.raises(RuntimeError, match="2 job rows retain claim/lease evidence"):
        migration.downgrade()

    assert dropped == []
    assert "claim_token IS NOT NULL" in bind.statements[0]
    assert "heartbeat_at IS NOT NULL" in bind.statements[0]
    assert "lease_expires_at IS NOT NULL" in bind.statements[0]


def test_downgrade_can_remove_empty_claim_token_column() -> None:
    migration = _load_migration()
    bind = _Bind(active_claims=0)
    dropped: list[tuple[str, str]] = []
    dropped_indexes: list[tuple[str, str]] = []
    migration.op = SimpleNamespace(
        get_bind=lambda: bind,
        drop_column=lambda table, column: dropped.append((table, column)),
        drop_index=lambda index, table_name: dropped_indexes.append((table_name, index)),
    )

    migration.downgrade()

    assert dropped_indexes == [
        ("jobs", "ix_jobs_status_created_at_id"),
        ("jobs", "ix_jobs_status_lease_expires_at"),
    ]
    assert dropped == [
        ("jobs", "lease_expires_at"),
        ("jobs", "heartbeat_at"),
        ("jobs", "claim_token"),
    ]


def test_upgrade_adds_claim_token_and_both_lease_columns() -> None:
    migration = _load_migration()
    added: list[tuple[str, str]] = []
    indexes: list[tuple[str, str, tuple[str, ...]]] = []

    def add_column(table, column):
        added.append((table, column.name))

    def create_index(name, table, columns, **_kwargs):
        indexes.append((name, table, tuple(columns)))

    migration.op = SimpleNamespace(
        add_column=add_column,
        create_index=create_index,
    )
    migration.upgrade()

    assert added == [
        ("jobs", "claim_token"),
        ("jobs", "heartbeat_at"),
        ("jobs", "lease_expires_at"),
    ]
    assert indexes == [
        ("ix_jobs_status_lease_expires_at", "jobs", ("status", "lease_expires_at")),
        ("ix_jobs_status_created_at_id", "jobs", ("status", "created_at", "id")),
    ]
