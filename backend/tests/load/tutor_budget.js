import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || '').replace(/\/$/, '');
const TOKEN = __ENV.WHETZY_TUTOR_TEST_TOKEN || '';
const QUESTION_ID = __ENV.WHETZY_TUTOR_TEST_QUESTION_ID || '';
const ACK = __ENV.WHETZY_LOAD_TEST_ACK === 'DISPOSABLE_ONLY';
const ENV = __ENV.WHETZY_LOAD_TEST_ENV || '';
const PROVIDER = __ENV.WHETZY_TUTOR_PROVIDER || '';

const latency = new Trend('whetzy_tutor_latency', true);
const failures = new Rate('whetzy_tutor_failures');

export const options = {
  scenarios: {
    tutor_budget: {
      executor: 'shared-iterations',
      vus: 2,
      iterations: 5,
      maxDuration: '90s',
    },
  },
  // Five calls stay below the default Plus daily explanation cap of 20.
  // No cost/SLA threshold is invented; SQL telemetry is the cost source.
};

export function setup() {
  const match = BASE_URL.match(/^http:\/\/([^/:]+)(?::\d+)?$/);
  if (!match || !['localhost', '127.0.0.1'].includes(match[1])) {
    throw new Error('Tutor load is local-disposable only; BASE_URL must be localhost/127.0.0.1 over HTTP');
  }
  if (!ACK || ENV !== 'local-disposable' || PROVIDER !== 'local-fake') {
    throw new Error('Require DISPOSABLE_ONLY + local-disposable + WHETZY_TUTOR_PROVIDER=local-fake');
  }
  if (!TOKEN || !QUESTION_ID) {
    throw new Error('Require a disposable Plus-user token and a synthetic, non-reserved question ID');
  }
  return { baseUrl: BASE_URL };
}

export default function (data) {
  const response = http.post(
    `${data.baseUrl}/api/v1/tutor/explain`,
    JSON.stringify({ question_id: QUESTION_ID, mode: 'why' }),
    {
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${TOKEN}`,
      },
      timeout: '20s',
      tags: { endpoint: 'tutor_explain', provider: 'local_fake' },
    },
  );
  latency.add(response.timings.duration);
  failures.add(response.status !== 200);
  check(response, {
    'tutor returns 200': (r) => r.status === 200,
    'response identifies provider': (r) => {
      try { return JSON.parse(r.body).provider === 'groq'; } catch (_) { return false; }
    },
  });
  sleep(0.1);
}

export function handleSummary(data) {
  const duration = data.metrics.http_req_duration && data.metrics.http_req_duration.values || {};
  const errorRate = data.metrics.whetzy_tutor_failures && data.metrics.whetzy_tutor_failures.values || {};
  return {
    stdout: JSON.stringify({
      workload: '5 synthetic tutor calls; 2 VUs; local fake OpenAI-compatible provider',
      latencyMs: {
        p50: duration.med ?? null,
        p95: duration['p(95)'] ?? null,
        p99: duration['p(99)'] ?? null,
      },
      failureRate: errorRate.rate ?? null,
      costSource: 'llm_calls SQL telemetry; no price is invented when llm_prices.json has no verified entry',
    }, null, 2) + '\n',
  };
}
