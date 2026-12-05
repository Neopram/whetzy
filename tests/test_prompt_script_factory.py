"""Regression tests for the deterministic mass prompt-script factory."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from prompt_script_factory import (  # noqa: E402
    InvalidCampaign,
    compile_campaign,
    load_json,
    validate_campaign,
    write_outputs,
)

SCRIPT = ROOT / "scripts" / "prompt_script_factory.py"
CAMPAIGN = ROOT / "docs" / "AGENT_OS" / "PROMPT_SCRIPTS" / "campaign.v1.json"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_campaign_has_fifteen_unique_specialist_scripts():
    campaign, _, library = validate_campaign()
    assert len(campaign["items"]) == 15
    assert len({item["id"] for item in campaign["items"]}) == 15
    assert {item["id"] for item in campaign["items"]} == {
        package["id"] for package in library["packages"]
    }


def test_all_scripts_compile_deterministically():
    first = compile_campaign()
    second = compile_campaign()
    assert first == second
    assert len(first) == 15
    assert all(content.startswith("# COMPILED WHETZY ENGINEERING PROMPT") for _, content in first)
    assert len({content for _, content in first}) == 15


def test_validate_command_reports_campaign_and_sha():
    result = run("validate")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "scripts=15" in result.stdout
    assert "28790ac5a23b8dc31e1f16306e23b1cfdeb184f" in result.stdout


def test_render_writes_prompt_files_and_hash_index(tmp_path: Path):
    result = run("render", "--output-dir", str(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert index["script_count"] == 15
    for item in index["prompts"]:
        output = tmp_path / item["file"]
        assert output.is_file()
        assert len(item["sha256"]) == 64
        assert output.read_text(encoding="utf-8").startswith("# COMPILED WHETZY ENGINEERING PROMPT")


def test_render_refuses_overwrite_without_partial_output(tmp_path: Path):
    (tmp_path / "full-audit.prompt.md").write_text("owner data", encoding="utf-8")
    result = run("render", "--output-dir", str(tmp_path))
    assert result.returncode == 2
    assert (tmp_path / "full-audit.prompt.md").read_text(encoding="utf-8") == "owner data"
    assert not (tmp_path / "reverse-engineering.prompt.md").exists()


def test_campaign_rejects_duplicate_ids():
    campaign = load_json(CAMPAIGN)
    campaign["items"][1]["id"] = campaign["items"][0]["id"]
    try:
        validate_campaign(campaign)
    except InvalidCampaign as exc:
        assert "duplicate" in str(exc)
    else:
        raise AssertionError("duplicate prompt IDs were accepted")


def test_campaign_rejects_unknown_package_mapping():
    campaign = load_json(CAMPAIGN)
    campaign["items"][0]["id"] = "missing-package"
    try:
        validate_campaign(campaign)
    except InvalidCampaign as exc:
        assert "no WAOS package mapped" in str(exc)
    else:
        raise AssertionError("unknown package mapping was accepted")


def test_campaign_rejects_path_traversal():
    campaign = load_json(CAMPAIGN)
    campaign["allowed_paths"] = ["docs/**", "../../secrets"]
    try:
        validate_campaign(campaign)
    except InvalidCampaign as exc:
        assert "unsafe path" in str(exc)
    else:
        raise AssertionError("path traversal was accepted")


def test_campaign_rejects_invalid_sha():
    campaign = load_json(CAMPAIGN)
    campaign["base_sha"] = "latest"
    try:
        validate_campaign(campaign)
    except InvalidCampaign as exc:
        assert "exact 40-character SHA" in str(exc)
    else:
        raise AssertionError("mutable baseline was accepted")
