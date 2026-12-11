# QA-19 load-test contracts (authoring only)

These k6 scripts are deliberately **not executed** during deferred construction.
They are measurement harnesses, not a claim that the current deployment meets a
latency or throughput SLA.

## Safety gate

Both scripts refuse to start unless all of the following are true:

- `BASE_URL` is explicit.
- `WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY`.
- `WHETZY_LOAD_TEST_ENV=local-disposable` with localhost/127.0.0.1, or
  `WHETZY_LOAD_TEST_ENV=isolated-staging` plus an exact
  `WHETZY_LOAD_TEST_ALLOWED_HOST` match.
- Production/provider hostnames (`*.whetzy.com`, `*.railway.app`,
  `*.render.com`) are rejected.

Never point these scripts at production or a shared database. The isolated
staging target must be approved and disposable before a final run.

## API latency workload

`api_latency.js` uses 10 VUs (1-minute ramp, 3-minute hold, 1-minute ramp-down)
against read-only endpoints: liveness, readiness, public tracks and one glossary
track. It records route-tagged duration, error rate and global p50/p95/p99.
No threshold is asserted until the Owner approves a workload-specific SLA.

## Database pool pressure and recovery

`db_pool_saturation.js` ramps to 40 VUs, holds for two minutes, then runs a
one-VU recovery probe after the pressure phase. It only calls readiness and
public track reads. It does not create jobs, payments, tutor calls, learning
sessions or other side effects. The 40-VU schedule is a declared pressure
workload, not proof that every configured pool is saturated.

Lost-job and duplicate-side-effect invariants remain in QA-04 transactional
integration coverage; this k6 read-only workload does not claim to test them.

## Invocation (examples only; do not run during deferred phase)

```sh
WHETZY_LOAD_TEST_ENV=local-disposable \
WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY \
BASE_URL=http://127.0.0.1:8000 \
k6 run backend/tests/load/api_latency.js

WHETZY_LOAD_TEST_ENV=local-disposable \
WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY \
BASE_URL=http://127.0.0.1:8000 \
k6 run backend/tests/load/db_pool_saturation.js

# In a separate local terminal, start the fake provider first:
python backend/tests/load/fake_openai_server.py

WHETZY_LOAD_TEST_ENV=local-disposable \
WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY \
WHETZY_TUTOR_PROVIDER=local-fake \
WHETZY_TUTOR_TEST_TOKEN='<disposable-plus-token>' \
WHETZY_TUTOR_TEST_QUESTION_ID='<synthetic-question-id>' \
BASE_URL=http://127.0.0.1:8000 \
k6 run backend/tests/load/tutor_budget.js
```

Record the exact commit SHA, disposable DB state, runtime, CPU/memory limits,
configured `DATABASE_POOL_SIZE`/`DATABASE_MAX_OVERFLOW`, k6 version and
workload parameters with any final evidence bundle.

## Tutor latency and usage (local fake provider only)

`tutor_budget.js` is intentionally stricter than the other workloads: it accepts
only localhost/127.0.0.1, a disposable Plus-user bearer token and a synthetic
non-reserved question ID. It sends five calls (below the default daily limit of
20) and refuses staging/production targets.

For a no-cost provider fixture, start `fake_openai_server.py` on loopback and
configure the local backend with `GROQ_API_KEY=qa-local-fake`,
`GROQ_BASE_URL=http://127.0.0.1:8001/v1` and
`GROQ_MODEL=whetzy-qa-fake`. The fake returns fixed synthetic usage
(128 prompt + 32 completion tokens); it does not persist prompts or call a
third party. Set `WHETZY_TUTOR_PROVIDER=local-fake` as an explicit operator
acknowledgement before running the script.

Afterward, use `tutor_budget_report.sql` against the disposable PostgreSQL DB with exact
run timestamps and UTC day (the percentile query is PostgreSQL-specific). `llm_calls` deliberately contains no user ID or
prompt; `tutor_usage` contains per-user totals. The checked-in
`backend/data/llm_prices.json` has no verified price entries, so cost remains
NULL and must not be presented as zero or estimated. QA-19-003 stays open until
a verified price source and an Owner-approved per-operation cost/latency budget
exist. No provider or k6 script has been executed.
