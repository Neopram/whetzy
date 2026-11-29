# Whetzy continuity — BKT calibration eligibility and migration graph (2026-11-29)

**PR:** #489 — OPEN / DRAFT  
**Branch:** `feat/whetzy-clean-transform-2026-11-28`  
**Scope:** read-only inspection plus two narrowly scoped BKT evaluator/test changes.  
**Production/master:** untouched.

## BKT evidence selection correction

The response snapshot writer in `backend/app/services/quiz.py` records `calibration_eligible`. The offline evaluator previously validated frozen parameters and outcomes but did not enforce that eligibility marker. That could allow assisted or non-practice observations into the calibration metrics.

The evaluator now requires both:
- `source == "practice"`
- `calibration_eligible is True`

It continues to require snapshot version 1, non-unknown response, exact persisted outcome and pre-answer state, supported BKT version, complete frozen parameter set, and valid per-item guess override. Legacy, assisted, non-practice, malformed, or inconsistent rows are excluded. This is intentionally conservative: fewer valid observations are preferable to biased metrics.

The `bkt_prediction()` docstring was also corrected; it no longer claims the DB evaluator lacks snapshots or is approximate.

Tests added/extended in `backend/tests/unit/test_offline_eval.py`:
- eligible practice snapshot with frozen params and per-item guess override;
- missing params;
- outcome mismatch;
- state mismatch;
- invalid guess override;
- legacy snapshot;
- assisted/ineligible snapshot;
- non-practice source.

Commits:
- `9ffe7386dabcfff7d54da25cc17809fd89b74d0c` — evaluator eligibility gate and docstring.
- `937b7f347abb647b891f2cc4ecd7571aca5706cd` — regression cases.

**Validation status:** tests written, not executed. No local checkout/test runner was available in this GitHub-only workflow. Do not mark as PASS.

## Alembic graph inspection

Read all 13 migration files in the latest migration segment and verified the explicit parent links form one linear continuation from `20261116_skill_bkt_params`:

`20261128_shared_controls`
→ `20261128_glossary_skill_id`
→ `20261129_cert_price_numeric`
→ `20261129_credit_ledger_lot_idx`
→ `20261129_cert_purchase_revoked`
→ `20261130_exam_question_snapshots`
→ `20261130_session_delivery_snapshots`
→ `20261130_engine_transition_snapshots`
→ `20261130_test_out_engine_ledger`
→ `20261130_bkt_parameter_provenance`
→ `20261130_learning_assistance_events`
→ `20261130_admin_action_log_context`
→ `20261130_job_claim_token`

No branchpoint or missing parent was found in this inspected segment. This is a static parent-link inspection only; it is not an Alembic runtime upgrade/downgrade/re-upgrade, nor proof that earlier migrations contain no divergent head.

## CI / release guard

The current CI workflow declares GitHub-hosted `ubuntu-latest` runners and has a PostgreSQL 16 fresh-upgrade plus downgrade/re-upgrade step. The most recent observed run for the previous HEAD had four failed jobs with no step data; logs were unavailable. The new commits need their own run with actual steps/logs before any validation claim.

No retry of the same no-step run was issued. No migration was applied to any live database. No production deploy, PR merge, master update, or feature-flag change was performed.

## Acceptance still required

1. A workflow run tied to the final PR HEAD with actual backend/frontend/Android/E2E steps and logs.
2. Execute the full backend suite, Ruff and mypy.
3. Execute frontend Vitest, TypeScript, lint, build and E2E.
4. Execute PostgreSQL upgrade/downgrade/re-upgrade on an ephemeral database.
5. Exercise SQLite migration compatibility explicitly if SQLite remains a supported deployment/test backend.
6. Verify multi-worker PostgreSQL claim/heartbeat/lease-expiry behavior and side-effect reconciliation.
7. Validate RGPD export/purge and full product journeys.

The PR remains OPEN / DRAFT. Merge and production release are not authorized by this checkpoint.


## Workflow result for the recorded HEAD

GitHub created run `46292544710` for the exact final commit `24f25b55666b298713d5fcfd3b41b6797df50fe9` (event: `pull_request`, workflow: `.github/workflows/ci.yml`).

All four jobs were created and completed in approximately 1–2 seconds:
- backend — `runner_id=0`, empty steps;
- frontend — `runner_id=0`, empty steps;
- E2E — `runner_id=0`, empty steps;
- Android — `runner_id=0`, empty steps.

The GitHub Jobs API confirms `steps=[]` and no runner name for every job. All four job-log downloads return `BlobNotFound`. Therefore the workflow failed before a runner executed a step. No checkout, dependency installation, test, lint, typecheck, build, migration, or E2E command ran.

This is an infrastructure/account/workflow-dispatch blocker, not evidence of a source-level test failure. Do not retry the same run without a changed runner/account condition. The repository Owner must inspect Actions availability/billing/usage and any organization/repository runner restrictions in GitHub Settings. If the account is unable to provide GitHub-hosted runners, configure a controlled ephemeral runner with least privilege and no production secrets.

Run: https://github.com/Neopram/whetzy/actions/runs/46292544710


## Calibration metric input validation — 2026-11-29

A second defensive gap was found in the same offline-evaluation module: ECE and the reliability table accepted a caller-supplied bucket count without validating it. Zero caused division/index errors; negative and non-integer values failed inconsistently. Added a shared guard requiring a positive integer (explicitly rejecting booleans) before bucket allocation. Added parametrized regression coverage for zero, negative, fractional and boolean values against both ECE and reliability-table APIs.

Changed:
- `backend/app/ml/offline_eval.py` — `_check_bins()`, called by `ece()` and `reliability_table()`.
- `backend/tests/unit/test_offline_eval.py` — invalid-bin regression cases.

Validation status: tests remain **not executed** because the repository's latest Actions jobs were not allocated a runner. This is a source change plus test coverage, not a PASS claim.


## Revisión adicional — métricas offline y criterios de evaluación (2026-11-29)

La revisión estática posterior detectó que la corrección anterior del número de tramos no se había aplicado en ambas salidas: `ece()` validaba `bins` `, pero `reliability_table()` no lo hacía. Esto dejaba viva la regresión ya escrita para `0`, `-1`, `1.5` y `True`.

Correcciones incorporadas en la rama:
- `_check_bins(bins)` se ejecuta también antes de asignar los tramos de `reliability_table()` (commit `e8facc5934f012365ec6e3c88c73c41071f9a50a`).
- La validación común rechaza probabilidades booleanas o no numéricas, así como NaN/infinito/fuera de [0, 1].
- Los resultados observados deben ser booleanos reales. `evaluate()` valida los pares antes de calcular Brier, evitando métricas derivadas de datos mal tipados.
- El evaluador BKT offline rechaza `snapshot_version=True`; en Python ese valor compara igual a 1 y podía superar la comprobación anterior.
- Se añadieron pruebas para esas entradas inválidas y la versión booleana del snapshot.

Commits:
- `1629322d86767b546414158ab20b1a8ea59bf525` — validación estricta de métricas y versión de snapshot.
- `93eedd4cb78b2ee0b5984e60a9b7fe3ac3936172` — regresiones de entradas malformadas.

### Validación CI del HEAD de código

Run `46293804903`, SHA `93eedd4cb78b2ee0b5984e60a9b7fe3ac3936172`: backend, frontend, E2E y Android terminaron en failure en 1–2 segundos; los cuatro informan `runner_id=0`, `runner_name=""` y `steps=[]`. No hubo checkout, instalación ni ejecución de estas pruebas. No se clasifica como fallo funcional ni como PASS.

**Estado:** corrección y pruebas incorporadas, ejecución pendiente. PR #489 sigue OPEN/DRAFT; master y producción intactos. Se mantiene el bloqueo externo de Actions. No se autoriza merge ni release.


## Segunda frontera de elegibilidad — evaluación offline BKT (2026-11-29)

La relectura del evaluador histórico encontró que el collector de calibración ya corroboraba la procedencia de asistencia, pero `app/ml/offline_eval.py` confiaba solamente en `calibration_eligible=True`. El writer calcula esa marca a partir de tres flags server-side, por lo que la evaluación offline ahora vuelve a comprobar la evidencia en lugar de tratar el booleano como una autorización suficiente.

Correcciones incorporadas:
- `_bkt_pair_from_snapshot()` exige el conjunto exacto `hints_used`, `tutor_used`, `solution_seen`, con todos los valores explícitamente `False`.
- Exige `question.id` del snapshot igual a `Response.question_id` persistido y un `skill_id` textual no vacío.
- `bkt_pairs_from_db()` selecciona únicamente sesiones con `StudySession.assistance_audit_version == 1`; las sesiones legacy sin telemetría de asistencia quedan fuera.
- El orden de validación rechaza evidencias inconsistentes antes de calcular AUC/ECE/Brier.

Pruebas añadidas/extendidas en `backend/tests/unit/test_offline_eval.py`:
- falta el objeto `assistance_context`;
- `tutor_used=True` con `calibration_eligible=True` inconsistente;
- identidad de pregunta congelada distinta de la respuesta persistida;
- integración DB que mezcla una sesión auditada válida, una sesión legacy y una sesión con asistencia; solo la primera debe entrar en la muestra.

Commits:
- `84a0b71e8186c28ae11c82a5eaedf430c44cb5e1` — corroboración de asistencia, versión de auditoría e identidad de pregunta.
- `c062ef0569e5eb7a1294a1871b644d63db78af77` — cobertura de regresión unitaria y DB.

### Ejecución pendiente
Run `46294551460`, para SHA `c062ef0569e5eb7a1294a1871b644d63db78af77`: backend, frontend, E2E y Android terminaron con `runner_id=0`, `runner_name=""` y `steps=[]` en los cuatro jobs. Ningún comando ni prueba llegó a ejecutarse. No se clasifica como fallo funcional ni como PASS.

**Estado:** corrección y pruebas incorporadas, ejecución pendiente. PR #489 sigue OPEN/DRAFT; master y producción intactos.
