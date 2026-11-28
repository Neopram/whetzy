"""La marca reusar exige una licencia que permita reutilización comercial.

Las fuentes cita siguen siendo referencias, pero no se convierten en fuentes
reutilizables aunque estén indexadas. La política se aplica al índice antes de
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
    spdx: str | None = "MIT",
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
    entries = json.loads(
        (ROOT / "content" / "sources" / "index.json").read_text(encoding="utf-8")
    )
    problems = [
        f"{entry.get('name')}: {check_source_licenses.reuse_policy_error(entry)}"
        for entry in entries
        if isinstance(entry, dict) and check_source_licenses.reuse_policy_error(entry)
    ]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize(
    ("spdx", "license"),
    [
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
    assert check_source_licenses.reuse_policy_error(_entry(spdx=spdx, license=license))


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


def test_malformed_spdx_value_fails_closed() -> None:
    entry = _entry(spdx=["MIT"])
    assert check_source_licenses.reuse_policy_error(entry)


def test_non_object_index_entry_is_reported_as_error(tmp_path, monkeypatch) -> None:
    import check_source_licenses as module

    index = tmp_path / "index.json"
    catalog = tmp_path / "CATALOGO_MAESTRO.md"
    index.write_text(json.dumps(["not-an-object"]), encoding="utf-8")
    catalog.write_text("### 2.2 fuentes\n| no verificar |\n", encoding="utf-8")
    monkeypatch.setattr(module, "INDEX", index)
    monkeypatch.setattr(module, "CATALOG", catalog)
    errors = module.check_index()
    assert any("must be an object" in error for error in errors)
