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
