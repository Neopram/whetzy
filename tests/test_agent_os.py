"""Focused WAOS regression tests; full negative suite runs through the compiler."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "agent_os.py"), *args],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )


def test_registry_and_packages_validate():
    result = run("validate")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "16 roles" in result.stdout
    assert "15 packages" in result.stdout


def test_prompt_render_is_deterministic():
    args = ("render", "--manifest", "docs/AGENT_OS/tasks/example.json")
    first = run(*args)
    second = run(*args)
    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout
    assert "Integrity SHA-256" in first.stdout


def test_negative_cases():
    result = run("test")
    assert result.returncode == 0, result.stdout + result.stderr
