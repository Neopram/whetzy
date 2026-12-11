-- Run only against the disposable QA database after the local fake-provider run.
-- Bind :started_at, :ended_at and :user_id from the exact test run.
-- llm_calls intentionally has no user_id or prompt text; tutor_usage is the per-user ledger.

SELECT
    provider,
    model,
    outcome,
    count(*) AS calls,
    percentile_cont(0.50) WITHIN GROUP (ORDER BY latency_ms) AS latency_p50_ms,
    percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS latency_p95_ms,
    percentile_cont(0.99) WITHIN GROUP (ORDER BY latency_ms) AS latency_p99_ms,
    sum(total_tokens) AS total_tokens,
    sum(cost_usd) AS known_cost_usd,
    count(cost_usd) AS calls_with_verified_price,
    count(*) - count(cost_usd) AS calls_without_verified_price
FROM llm_calls
WHERE purpose = 'tutor'
  AND created_at >= :started_at
  AND created_at < :ended_at
GROUP BY provider, model, outcome
ORDER BY provider, model, outcome;

SELECT user_id, day, explanations, tokens_used
FROM tutor_usage
WHERE user_id = :user_id
  AND day = CAST(:started_at AS date);
