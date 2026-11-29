"""Downgrade safety for the provider billing event evidence table."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

MIGRATION_PATH = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
    / "20261130_provider_event_log.py"
)
_SPEC = importlib.util.spec_from_file_location("provider_event_migration", MIGRATION_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_migration = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_migration)


class _Result:
    def __init__(self, row):
        self._row = row

    def first(self):
        return self._row


class _Connection:
    def __init__(self, row):
        self.row = row

    def execute(self, statement):
        assert "billing_provider_events" in str(statement)
        return _Result(self.row)


def test_downgrade_refuses_to_delete_provider_event_evidence(monkeypatch):
    dropped = []
    monkeypatch.setattr(_migration.op, "get_bind", lambda: _Connection(("exists",)))
    monkeypatch.setattr(_migration.op, "drop_index", lambda *a, **k: dropped.append(("index", a, k)))
    monkeypatch.setattr(_migration.op, "drop_table", lambda *a, **k: dropped.append(("table", a, k)))

    with pytest.raises(RuntimeError, match="Refusing to drop billing_provider_events"):
        _migration.downgrade()

    assert dropped == []


def test_downgrade_drops_empty_provider_event_table(monkeypatch):
    dropped = []
    monkeypatch.setattr(_migration.op, "get_bind", lambda: _Connection(None))
    monkeypatch.setattr(_migration.op, "drop_index", lambda *a, **k: dropped.append(("index", a, k)))
    monkeypatch.setattr(_migration.op, "drop_table", lambda *a, **k: dropped.append(("table", a, k)))

    _migration.downgrade()

    assert [entry[0] for entry in dropped] == ["index", "table"]
