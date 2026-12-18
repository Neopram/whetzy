"""Adversarial safety contracts for evidence-preserving Alembic downgrades.

These tests execute migration Python functions against deterministic in-process
connection/DDL doubles. They do not connect to a database or run Alembic.
The database-backed migration rehearsal remains a separate final-acceptance gate.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import re
from typing import Any

import pytest

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"

PROTECTED_DOWNGRADE_CASES = [
    (
        "20261129_cert_purchase_revoked.py",
        [1],
        "refunded users",
        ("certification_purchases", "revoked_at"),
    ),
    (
        "20261130_admin_action_log_context.py",
        [1],
        "outcome/correlation evidence",
        ("admin_action_log", "request_id"),
    ),
    (
        "20261130_admin_failure_audit.py",
        [("failure-row",)],
        "failure evidence exists",
        ("admin_action_failures",),
    ),
    (
        "20261213_admin_action_idempotency.py",
        [("keyed-action",)],
        "Refusing to remove admin action idempotency evidence",
        ("admin_action_log", "idempotency_key", "request_fingerprint", "actor_session_id"),
    ),
    (
        "20261130_bkt_parameter_provenance.py",
        [1],
        "BKT provenance record(s) contain new evidence",
        ("skill_bkt_params", "provenance"),
    ),
    (
        "20261130_engine_transition_snapshots.py",
        [1],
        "engine transition snapshot(s) exist",
        ("responses", "engine_transition_snapshot"),
    ),
    (
        "20261130_exam_question_snapshots.py",
        [1],
        "timed exam snapshot(s) exist",
        ("mock_exam_attempts", "question_snapshots"),
    ),
    (
        "20261130_learning_assistance_events.py",
        [1, 0],
        "learning assistance event(s)",
        ("learning_assistance_events", "study_sessions"),
    ),
    (
        "20261130_learning_assistance_events.py",
        [0, 1],
        "covered session(s) exist",
        ("assistance_audit_version",),
    ),
    (
        "20261130_session_delivery_snapshots.py",
        [1, 0],
        "response snapshot(s)",
        ("responses", "question_snapshot", "result_snapshot"),
    ),
    (
        "20261130_session_delivery_snapshots.py",
        [0, 1],
        "pending session snapshot(s)",
        ("study_sessions", "current_question_snapshot"),
    ),
    (
        "20261130_test_out_engine_ledger.py",
        [1],
        "test-out engine ledger(s) exist",
        ("mock_exam_attempts", "engine_transition_ledger"),
    ),
]


def _load_migration(filename: str) -> Any:
    path = VERSIONS / filename
    spec = importlib.util.spec_from_file_location(f"migration_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _Result:
    def __init__(self, value: Any) -> None:
        self.value = value

    def scalar_one(self) -> Any:
        return self.value

    def first(self) -> Any:
        return self.value


class _Bind:
    def __init__(self, results: list[Any]) -> None:
        self._results = iter(results)
        self.statements: list[str] = []
        self.parameters: list[Any] = []

    def execute(self, statement: Any, parameters: Any = None) -> _Result:
        self.statements.append(str(statement))
        self.parameters.append(parameters)
        try:
            value = next(self._results)
        except StopIteration as exc:
            raise AssertionError("migration issued more SQL than the fixture declared") from exc
        return _Result(value)


class _BatchOperations:
    def __init__(self, owner: "_OperationSpy") -> None:
        self._owner = owner

    def __enter__(self) -> "_BatchOperations":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        return False

    def __getattr__(self, name: str) -> Any:
        def record(*args: Any, **kwargs: Any) -> None:
            self._owner.calls.append((name, args, kwargs))

        return record


class _OperationSpy:
    """Records every Alembic operation other than obtaining the read-only bind."""

    def __init__(self, bind: _Bind) -> None:
        self._bind = bind
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def get_bind(self) -> _Bind:
        return self._bind

    def batch_alter_table(self, *args: Any, **kwargs: Any) -> _BatchOperations:
        self.calls.append(("batch_alter_table", args, kwargs))
        return _BatchOperations(self)

    def __getattr__(self, name: str) -> Any:
        def record(*args: Any, **kwargs: Any) -> None:
            self.calls.append((name, args, kwargs))

        return record


@pytest.mark.parametrize(
    ("filename", "query_results", "error_fragment", "sql_fragments"),
    PROTECTED_DOWNGRADE_CASES,
)
def test_protected_downgrade_refuses_before_any_schema_mutation(
    filename: str,
    query_results: list[Any],
    error_fragment: str,
    sql_fragments: tuple[str, ...],
) -> None:
    migration = _load_migration(filename)
    bind = _Bind(query_results)
    operations = _OperationSpy(bind)
    migration.op = operations

    with pytest.raises(RuntimeError, match=re.escape(error_fragment)):
        migration.downgrade()

    assert operations.calls == [], (
        f"{filename} attempted Alembic schema operations before refusing the downgrade"
    )
    assert len(bind.statements) == len(query_results)
    executed_sql = " ".join(bind.statements).lower()
    for fragment in sql_fragments:
        assert fragment.lower() in executed_sql

def test_owner_action_idempotency_downgrade_can_remove_only_empty_metadata() -> None:
    migration = _load_migration("20261213_admin_action_idempotency.py")
    bind = _Bind([None])
    operations = _OperationSpy(bind)
    migration.op = operations

    migration.downgrade()

    assert len(bind.statements) == 1
    assert "idempotency_key" in bind.statements[0]
    assert "request_fingerprint" in bind.statements[0]
    assert "actor_session_id" in bind.statements[0]
    names = [name for name, _, _ in operations.calls]
    assert names == [
        "batch_alter_table",
        "drop_index",
        "drop_index",
        "drop_constraint",
        "drop_column",
        "drop_column",
        "drop_column",
    ]

def test_owner_action_idempotency_upgrade_creates_session_fk_and_partial_unique_index() -> None:
    migration = _load_migration("20261213_admin_action_idempotency.py")
    operations = _OperationSpy(_Bind([]))
    migration.op = operations

    migration.upgrade()

    names = [name for name, _, _ in operations.calls]
    assert names == [
        "batch_alter_table",
        "add_column",
        "add_column",
        "add_column",
        "create_foreign_key",
        "create_index",
        "create_index",
    ]
    unique_index = next(
        kwargs
        for name, _, kwargs in operations.calls
        if name == "create_index" and kwargs.get("unique") is True
    )
    assert "postgresql_where" in unique_index
    assert "sqlite_where" in unique_index

