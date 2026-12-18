"""Static integrity checks for the complete Alembic revision graph.

This test deliberately parses migration metadata instead of importing migration
modules, so it has no database, environment-variable, or migration side effects.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

VERSIONS = Path(__file__).resolve().parents[1] / "alembic" / "versions"


def _literal_assignment(tree: ast.Module, name: str) -> Any:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == name
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"migration is missing literal {name!r}")


def _revision_graph() -> tuple[dict[str, tuple[str, ...]], dict[str, Path]]:
    graph: dict[str, tuple[str, ...]] = {}
    files: dict[str, Path] = {}
    for path in sorted(VERSIONS.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        revision = _literal_assignment(tree, "revision")
        down_revision = _literal_assignment(tree, "down_revision")
        assert isinstance(revision, str) and revision, f"{path.name}: invalid revision"
        assert revision not in graph, f"duplicate Alembic revision {revision!r}"
        if down_revision is None:
            parents: tuple[str, ...] = ()
        elif isinstance(down_revision, str):
            parents = (down_revision,)
        elif isinstance(down_revision, (tuple, list)) and all(
            isinstance(value, str) and value for value in down_revision
        ):
            parents = tuple(down_revision)
        else:
            raise AssertionError(f"{path.name}: invalid down_revision {down_revision!r}")
        graph[revision] = parents
        files[revision] = path

    assert graph, "no Alembic revisions found"
    for revision, parents in graph.items():
        for parent in parents:
            assert parent in graph, (
                f"{files[revision].name}: missing parent revision {parent!r}"
            )

    referenced = {parent for parents in graph.values() for parent in parents}
    heads = set(graph) - referenced
    assert len(heads) == 1, (
        f"Alembic graph must have exactly one head; found {sorted(heads)!r}"
    )

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(revision: str) -> None:
        if revision in visiting:
            raise AssertionError(f"Alembic revision cycle includes {revision!r}")
        if revision in visited:
            return
        visiting.add(revision)
        for parent in graph[revision]:
            visit(parent)
        visiting.remove(revision)
        visited.add(revision)

    for revision in graph:
        visit(revision)
    return graph, files


def test_all_migrations_form_one_complete_acyclic_revision_chain() -> None:
    graph, _ = _revision_graph()
    assert len(graph) >= 1


def test_adaptive_evidence_migrations_extend_the_canonical_head_in_order() -> None:
    graph, _ = _revision_graph()
    # These are Alembic revision IDs, not migration filenames. Keep the
    # shortened IDs exactly as declared by each migration module.
    assert graph["20261130_session_delivery_snap"] == (
        "20261130_exam_question_snapshots",
    )
    assert graph["20261130_engine_transition"] == (
        "20261130_session_delivery_snap",
    )
    assert graph["20261130_test_out_engine_ledger"] == (
        "20261130_engine_transition",
    )
    assert graph["20261130_bkt_param_prov"] == (
        "20261130_test_out_engine_ledger",
    )
    assert graph["20261130_learning_events"] == (
        "20261130_bkt_param_prov",
    )
    assert graph["20261130_admin_action_ctx"] == (
        "20261130_learning_events",
    )
    assert graph["20261130_job_claim_token"] == (
        "20261130_admin_action_ctx",
    )
    assert graph["20261130_provider_event_log"] == (
        "20261130_job_claim_token",
    )
    assert graph["20261130_admin_failure_audit"] == (
        "20261130_provider_event_log",
    )


def test_alembic_script_directory_matches_the_static_revision_graph() -> None:
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    # Resolve the migration directory relative to this test file, not pytest's
    # current working directory. CI uses backend/ today, but local invocations
    # from the repository root must discover the exact same revision graph.
    config.set_main_option("script_location", str(backend_root / "alembic"))
    scripts = ScriptDirectory.from_config(config)
    graph, _ = _revision_graph()
    expected_heads = set(graph) - {
        parent for parents in graph.values() for parent in parents
    }
    loaded_revisions = {revision.revision for revision in scripts.walk_revisions()}

    assert set(scripts.get_heads()) == expected_heads
    assert loaded_revisions == set(graph)
    assert scripts.get_current_head() == "20261130_admin_failure_audit"
