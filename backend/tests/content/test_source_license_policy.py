"""La marca reusar exige una licencia que permita reutilización comercial.

Las fuentes cita siguen siendo citables, pero no se convierten en fuentes de
reutilización aunque estén indexadas. La política se aplica al índice antes de
aceptar nuevos lotes de contenido.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = ROOT / "scripts" / "check_source_licenses.py"
_SPEC = importlib.util.spec_from_file_location("check_source_licenses", _SCRIPT)
assert _SPEC and _SPEC.loader
check_source_licenses = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_source_licenses)


def _entry(
    *,
    mark: str = "reusar",
    spdx: str = "MIT",
    license: str = "MIT",
    name: str = "sample",
) -> dict:
    return {
        "url": "https://example.com/source",
        "name": name,
        "license": license,
        "spdx": spdx,
        "mark": mark,
        "verified_date": "2026-11-28",
    }


def test_all_existing_reusable_sources_have_approved_licenses() -> None:
    entries = json.loads((ROOT / "content" / "sources" / "index.json").read_text(encoding="utf-8"))
    problems = [
        f"{entry.get('name')}: {check_source_licenses.reuse_policy_error(entry)}"
        for entry in entries
        if check_source_licenses.reuse_policy_error(entry)
    ]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    ("spdx", "license"),
    [
        ("CC-BY", "Creative Commons Attribution (version not specified)"),
        ("CC-BY-SA-4.0", "CC BY-SA 4.0"),
        ("CC-BY-NC-4.0", "CC BY-NC 4.0"),
        ("CC-BY-NC-SA-4.0", "CC BY-NC-SA 4.0"),
        ("CC-BY-ND-4.0", "CC BY-ND 4.0"),
        ("BSL-1.1", "Business Source License 1.1"),
        ("NOASSERTION", "All Rights Reserved"),
        (None, "license not confirmed"),
    ],
)
def test_restricted_or_unknown_license_cannot_be_marked_reusar(spdx, license) -> None:
    entry = _entry(spdx=spdx, license=license)
    assert check_source_licenses.reuse_policy_error(entry)


def test_cita_sources_are_not_rejected_as_reuse_candidates() -> None:
    entry = _entry(mark="cita", spdx="CC-BY-SA-4.0", license="CC BY-SA 4.0")
    assert check_source_licenses.reuse_policy_error(entry) is None


def test_mitre_custom_commercial_license_is_explicitly_whitelisted() -> None:
    entry = _entry(
        name="attack-stix-data",
        spdx="NOASSERTION",
        license=(
            "MITRE custom (non-exclusive royalty-free, permits research and commercial use "
            "with attribution)"
        ),
    )
    assert check_source_licenses.reuse_policy_error(entry) is None


def test_unknown_noassertion_license_is_not_whitelisted() -> None:
    entry = _entry(
        name="unknown-source",
        spdx="NOASSERTION",
        license="No explicit reuse license",
    )
    assert check_source_licenses.reuse_policy_error(entry)

def test_unknown_or_malformed_spdx_value_fails_closed() -> None:
    entry = _entry(spdx=["MIT"])
    assert check_source_licenses.reuse_policy_error(entry)

@pytest.mark.parametrize(
    ("payload", "expected_fragment"),
    [
        ('{"not":"an array"}', "root must be an array"),
        ("42", "root must be an array"),
        ('["not-an-object"]', "must be an object"),
    ],
)
def test_malformed_source_index_returns_actionable_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    payload: str,
    expected_fragment: str,
) -> None:
    index = tmp_path / "index.json"
    index.write_text(payload, encoding="utf-8")
    monkeypatch.setattr(check_source_licenses, "INDEX", index)

    errors = check_source_licenses.check_index()

    assert any(expected_fragment in error for error in errors)

def test_source_index_requires_at_least_five_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index = tmp_path / "index.json"
    index.write_text(json.dumps([_entry() for _ in range(4)]), encoding="utf-8")
    monkeypatch.setattr(check_source_licenses, "INDEX", index)

    errors = check_source_licenses.check_index()

    assert any("only 4 entries" in error for error in errors)


def test_source_index_requires_minimum_entries_and_complete_valid_fields(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries = [_entry() for _ in range(5)]
    entries[0].pop("verified_date")
    entries[1]["mark"] = "unknown"
    index = tmp_path / "index.json"
    index.write_text(json.dumps(entries), encoding="utf-8")
    monkeypatch.setattr(check_source_licenses, "INDEX", index)

    errors = check_source_licenses.check_index()

    assert any("missing fields" in error and "verified_date" in error for error in errors)
    assert any("unknown mark" in error for error in errors)


def test_source_index_rejects_invalid_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    index = tmp_path / "index.json"
    index.write_text("{", encoding="utf-8")
    monkeypatch.setattr(check_source_licenses, "INDEX", index)

    errors = check_source_licenses.check_index()

    assert len(errors) == 1
    assert "is not valid JSON" in errors[0]


def test_catalogue_license_gate_only_checks_rows_in_section_2_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    catalog = tmp_path / "CATALOGO_MAESTRO.md"
    catalog.write_text(
        "# Catálogo\n\n### 2.2 Fuentes\n\n"
        "Esta nota menciona verificar una licencia, pero no es una fila.\n\n"
        "| Fuente | Marca |\n|---|---|\n| Fuente A | verificar |\n\n"
        "## 3. Otra sección\n| Fuente B | verificar |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_source_licenses, "CATALOG", catalog)

    errors = check_source_licenses.check_no_verificar()

    assert len(errors) == 1
    assert "§2.2 table has 1 row(s)" in errors[0]


def test_catalogue_license_gate_accepts_no_verificar_in_table(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    catalog = tmp_path / "CATALOGO_MAESTRO.md"
    catalog.write_text(
        "# Catálogo\n\n### 2.2 Fuentes\n"
        "| Fuente | Marca |\n|---|---|\n| Fuente A | MIT / reusar |\n\n"
        "## 3. Otra sección\n| Fuente B | verificar |\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(check_source_licenses, "CATALOG", catalog)

    assert check_source_licenses.check_no_verificar() == []


def test_optional_url_check_uses_head_and_reports_http_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import urllib.error

    class _Response:
        def __init__(self, status: int) -> None:
            self.status = status

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    calls: list[tuple[str, str, int]] = []

    def fake_urlopen(request, timeout: int):
        calls.append((request.get_method(), request.full_url, timeout))
        if request.full_url.endswith("/ok"):
            return _Response(200)
        if request.full_url.endswith("/redirect"):
            return _Response(302)
        raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(check_source_licenses.urllib.request, "urlopen", fake_urlopen)
    entries = [
        {"name": "ok", "url": "https://example.com/ok"},
        {"name": "redirect", "url": "https://example.com/redirect"},
        {"name": "missing", "url": "https://example.com/missing"},
        {"name": "local", "url": ""},
    ]

    errors = check_source_licenses.check_urls(entries)

    assert calls == [
        ("HEAD", "https://example.com/ok", 10),
        ("HEAD", "https://example.com/redirect", 10),
        ("HEAD", "https://example.com/missing", 10),
    ]
    assert len(errors) == 1
    assert "missing" in errors[0]
    assert "https://example.com/missing" in errors[0]

