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


class _OperationSpy:
    """Records every Alembic operation other than obtaining the read-only bind."""

    def __init__(self, bind: _Bind) -> None:
        self._bind = bind
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def get_bind(self) -> _Bind:
        return self._bind

    def __getattr__(self, name: str):
        def record(*args: Any, **kwargs: Any) -> None:
            self.calls.append((name, args, kwargs))

        return record


@pytest.mark.parametrize(
    ("filename", "query_results", "error_fragment", "sql_fragments"),
    [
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
    ],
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


def test_every_protected_migration_is_represented_in_this_regression_matrix() -> None:
    """Keep the new matrix explicit when a protected downgrade is added."""
    expected = {
        "20261129_cert_purchase_revoked.py",
        "20261130_admin_action_log_context.py",
        "20261130_admin_failure_audit.py",
        "20261130_bkt_parameter_provenance.py",
        "20261130_engine_transition_snapshots.py",
        "20261130_exam_question_snapshots.py",
        "20261130_learning_assistance_events.py",
        "20261130_session_delivery_snapshots.py",
        "20261130_test_out_engine_ledger.py",
    }
    parameter_cases = {
        item.values[0]
        for item in test_protected_downgrade_refuses_before_any_schema_mutation.pytestmark
        if getattr(item, "name", None) == "parametrize"
    }
    # The matrix above is the source of truth; this assertion intentionally
    # documents the complete guarded migration inventory without importing DBs.
    assert expected == parameter_cases
