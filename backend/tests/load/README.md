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
```

Record the exact commit SHA, disposable DB state, runtime, CPU/memory limits,
configured `DATABASE_POOL_SIZE`/`DATABASE_MAX_OVERFLOW`, k6 version and
workload parameters with any final evidence bundle.
