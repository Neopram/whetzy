# WAOS Hierarchical Campaign Planner v1

## Purpose

This layer converts a bounded campaign graph into a deterministic execution plan. It is a planning and validation component only: it does not dispatch agents, execute prompts, invoke connectors, mutate application code, merge, or deploy.

## Model

Each node has a unique ID, an existing specialist prompt-script ID, an optional parent, explicit dependencies, an objective, and an individual resource budget. Parent relationships express mission decomposition; dependencies express execution ordering. These are separate graphs and are validated separately.

The planner uses stable Kahn topological sorting with lexicographic tie-breaking. The resulting order is reproducible for identical input. A SHA-256 digest fingerprints the canonical plan.

## Safety and resource governance

- Exact 40-character lowercase base SHA.
- Explicit maximum node count and hierarchy depth.
- Aggregate token, time, and tool-call ceilings; each node has its own budget.
- Parent and dependency cycle detection; unknown references and duplicate IDs rejected.
- Hard-denied actions must remain listed: merge, deploy, production migration, secret read, credential export, permission escalation, billing change.
- Output always states `execution_authorized: false`. A plan is not execution approval.
- No implicit expansion of permissions, paths, tools, or budget.

The graph can be extended by adding nodes, but no dimension is operationally unbounded: the configured hard ceilings remain authoritative. Increase ceilings only through a separately reviewed change with corresponding load and adversarial tests.

## Validation

Run:

```bash
python scripts/waos_hierarchy.py
python -m pytest tests/test_waos_hierarchy.py -q
```

The example campaign is a seven-node tree/DAG: baseline, architecture map, forensic audit, security review, test matrix, independent review, and release-readiness. The sample pins the exact predecessor commit used to create this feature branch (`cf4037836242a85c45a61b5729965693d70e1823`).

## Non-goals

This release does not provide a worker, concurrency engine, autonomous agent dispatch, external connector execution, retry orchestration, or approval UI. Those require a separate execution service, signed authorization, durable checkpoints, idempotency, cancellation, audit events, and human approval gates.
