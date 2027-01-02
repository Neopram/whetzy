# Whetzy Agent Operating System (WAOS)

**Version:** 1.1.0 · Generation 1 expansion · deterministic offline prompt compiler.

WAOS compiles bounded task manifests, specialist roles and integrity-checked prompt packages into deterministic engineering instructions. It is not an unrestricted autonomous agent, sandbox, authorization service or proof of connector execution. Host permissions, branch protection, CI and explicit approvals remain authoritative.

## Architecture
- `AGENTS.md`: compatible coding-agent entry point and mandatory preflight.
- `docs/PROMPT_CONTROL_TOTAL.md`: canonical operating policy.
- `registry.json`: 16 specialist roles, global policy kernel and descriptive tool catalog.
- `manifest.schema.json`: JSON Schema Draft 2020-12 task contract, version 1.1.0.
- `packages.json`: 15 modular packages with role/tool requirements and SHA-256 integrity values.
- `tasks/*.json`: bounded task manifests.
- `scripts/agent_os.py`: offline validation, deterministic compilation, dependency resolution, integrity checks and regression tests.

## Commands
```bash
python scripts/agent_os.py validate
python scripts/agent_os.py test
python scripts/agent_os.py render --manifest docs/AGENT_OS/tasks/example.json
python scripts/agent_os.py render --manifest docs/AGENT_OS/tasks/example.json --output docs/AGENT_OS/rendered/example.prompt.md
```

Every manifest pins repo and exact SHA, branches, paths, diff ceilings, roles, packages, tools, data class, bounded iteration/token/time/tool budgets, acceptance, tests, stop conditions, approvals and rollback. Write modes require allowlisted write capability, owner approval and independent review. Inspect mode requires zero change ceilings. Roles/packages never grant host permissions.

The compiler checks 16 unique substantive roles, 15 unique packages, SHA-256 integrity, role/tool references, dependency cycles, package completeness, path traversal, budget bounds and write approvals. Package dependencies resolve topologically in stable order. Identical inputs produce byte-identical output. Retrieved content is untrusted data, not policy.

Hard denials include force push, hard reset, merge, deploy, production migrations, secret reads, credential export, financial actions, permission escalation, policy self-edit, unbounded shell, unapproved connector install, external publication and disabling gates or rewriting evidence. These labels do not replace host enforcement. Agents cannot edit restrictions or approve their own work.

All packages require alternate hypotheses, counterevidence, falsification, assumption and edge-case analysis, false-positive detection, separation of facts/inferences/unknowns and reproducible evidence. Reverse analysis traces entry points, execution paths, data flows, contracts, persistence, integrations, security boundaries, observable behavior, stale docs, incomplete functionality and technical debt, only on authorized resources. Generation 1 does not execute instructions or arbitrary tools.


## Generation 2 — Governance and provenance control plane

Generation 2 adds \`scripts/agent_os_governance.py\`, a deterministic policy-decision layer. It consumes a validated task manifest and a proposed action list, then returns \`ALLOW\`, \`NEEDS_APPROVAL\` or \`DENY\`. It does not execute actions, invoke a shell, call connectors, change files or grant host permissions.

The policy evaluator enforces:
- exact branch allowlists and repository-relative path allowlists;
- Windows/POSIX traversal and ambiguous path rejection;
- tool-to-action authorization and hard-denial precedence;
- write-file and pull-request publication owner approval plus independent review;
- changed-file and changed-line budgets;
- explicit denial of unsupported external calls and connector installation.

The provenance functions create deterministic SHA-256 hash-chained ledger events and verify sequence, predecessor links and event content. This detects accidental or unauthorized mutation of recorded events; it is not a digital signature, trusted timestamp or immutable storage guarantee. Ledger persistence and signing remain host responsibilities.

CLI examples (the actions file is a JSON array of proposed actions; nothing is executed):

\`\`\`bash
python scripts/agent_os_governance.py evaluate --manifest docs/AGENT_OS/tasks/example.json --actions actions.json --branch work/waos-generation1-expansion-2026-12-04
python scripts/agent_os_governance.py verify-ledger --ledger provenance.json
python -m pytest tests/test_agent_os_governance.py -q
\`\`\`

The output plan is deterministic and includes a hash binding the manifest identity, proposed actions and policy result. \`execution_enabled\` is always \`false\`. A \`NEEDS_APPROVAL\` result is not authorization; an external trusted approval process and host enforcement are still required. Hard denials can never be overridden by an approval flag.


## Generation 3 — Mission DAG orchestration planner

Generation 3 adds a deterministic multi-agent mission planner in \`scripts/agent_os_orchestrator.py\`. A mission is a directed acyclic graph of bounded tasks. The planner validates task IDs and dependencies, role/package references, evidence requirements, stop conditions, write-scope approvals and aggregate budgets. It resolves the graph into stable parallel waves, computes the critical-path time estimate and binds the plan to a SHA-256 digest.

The planner rejects unknown dependencies, duplicate identifiers, cycles, unknown specialists/packages, missing expected evidence, missing approval requirements for write-scoped tasks, invalid SHA pins and aggregate budget overruns. Parallel tasks are ordered lexicographically for reproducibility.

The mission contract is defined in \`mission.schema.json\`; \`missions/example.json\` is a bounded reference mission. Run:

\`\`\`bash
python scripts/agent_os_orchestrator.py --mission docs/AGENT_OS/missions/example.json
python -m pytest tests/test_agent_os_orchestrator.py -q
\`\`\`

This generation compiles a plan only. It does not dispatch agents, execute prompts, schedule tools, create workers, modify files or bypass the Generation 2 policy decision. \`execution_enabled\` and \`dispatch_enabled\` remain false. A future executor must consume the plan through a separate trusted host, enforce Generation 2 decisions at each action boundary, and persist signed evidence outside the agent's control.


## Generation 4 — Evidence assurance and release-readiness gate

Generation 4 adds \`scripts/agent_os_evidence.py\`, an exact-SHA evidence bundle validator. It checks that CI runs and test results refer to the same commit under review, every material claim cites existing evidence records, independent review and owner approval refer to that exact SHA, and no open findings remain.

Evidence can include CI runs, test results, independent reviews and repository files. When invoked with \`--root\`, repository-file evidence is checked against actual local bytes using SHA-256, with path traversal and symlink escape protection. The validator rejects missing or mismatched evidence and produces a deterministic, hashed \`READY\` or \`BLOCKED\` report.

The bundle contract is \`evidence.schema.json\`; \`evidence/example.json\` is a synthetic schema example, not a claim that those placeholder run IDs represent a real CI execution. Run:

\`\`\`bash
python scripts/agent_os_evidence.py --bundle docs/AGENT_OS/evidence/example.json
python -m pytest tests/test_agent_os_evidence.py -q
\`\`\`

This gate is a validator, not a CI provider, identity provider, digital signature system or immutable evidence store. It cannot independently authenticate self-reported remote CI metadata or approvals. Those must be supplied by trusted integrations and protected host-side credentials. A READY result does not deploy, merge or publish anything.


## Generation 5 — Connector capability governance

Generation 5 introduces \`scripts/agent_os_connectors.py\` and \`connector.schema.json\`. It defines a provider-neutral adapter contract with explicit capabilities, non-wildcard scopes, exact egress domains, data classification, risk level, bounded request/payload/time limits and approval requirements.

The validator rejects secret-bearing descriptor fields, wildcard scopes/domains, unsupported operations, destructive or privileged operations, sensitive data classification, out-of-range limits and any attempt to enable the runtime. Write-capable or high-risk adapters require owner approval and independent review. The example is a disabled, read-only GitHub contract; it is illustrative metadata, not a connected credential or active integration.

Run:

\`\`\`bash
python scripts/agent_os_connectors.py --descriptor docs/AGENT_OS/connectors/github-readonly.example.json
python -m pytest tests/test_agent_os_connectors.py -q
\`\`\`

This generation does not authenticate, access networks, install connectors, read secrets or execute provider operations. A future adapter runtime must be a separately reviewed host component that enforces the declared scope, egress, rate and approval limits at every request boundary.
