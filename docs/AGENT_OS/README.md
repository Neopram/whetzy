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
