import http from 'k6/http';
import { check, group, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const BASE_URL = (__ENV.BASE_URL || '').replace(/\/$/, '');
const LOAD_ENV = __ENV.WHETZY_LOAD_TEST_ENV || '';
const LOAD_ACK = __ENV.WHETZY_LOAD_TEST_ACK === 'DISPOSABLE_ONLY';
const ALLOWED_HOST = __ENV.WHETZY_LOAD_TEST_ALLOWED_HOST || '';

function assertSafeTarget() {
  const match = BASE_URL.match(/^https?:\/\/([^/:]+)(?::\d+)?$/);
  if (!match || !LOAD_ACK) {
    throw new Error('Refusing load test: set BASE_URL and WHETZY_LOAD_TEST_ACK=DISPOSABLE_ONLY');
  }
  const host = match[1].toLowerCase();
  if (host.endsWith('whetzy.com') || host.endsWith('railway.app') || host.endsWith('render.com')) {
    throw new Error('Refusing load test against a production/provider hostname');
  }
  if (LOAD_ENV === 'local-disposable') {
    if (host !== 'localhost' && host !== '127.0.0.1') {
      throw new Error('local-disposable requires localhost or 127.0.0.1');
    }
    return;
  }
  if (LOAD_ENV === 'isolated-staging' && ALLOWED_HOST && host === ALLOWED_HOST.toLowerCase()) return;
  throw new Error('Set WHETZY_LOAD_TEST_ENV=local-disposable or isolated-staging with an exact allowed host');
}

const TIMEOUT = '10s';
const routeLatency = new Trend('whetzy_route_latency', true);
const routeFailures = new Rate('whetzy_route_failures');

export const options = {
  scenarios: {
    api_latency: {
      executor: 'ramping-vus',
      startVUs: 1,
      stages: [
        { duration: '1m', target: 10 },
        { duration: '3m', target: 10 },
        { duration: '1m', target: 0 },
      ],
      gracefulRampDown: '30s',
    },
  },
  // No invented SLA thresholds: this run records p50/p95/p99 for an explicit
  // workload so the Owner can approve budgets from measured isolated results.
};

export function setup() {
  assertSafeTarget();
  return { baseUrl: BASE_URL, startedAt: new Date().toISOString() };
}

function get(data, path, tag) {
  const response = http.get(`${data.baseUrl}${path}`, {
    timeout: TIMEOUT,
    tags: { endpoint: tag },
  });
  routeLatency.add(response.timings.duration, { endpoint: tag });
  routeFailures.add(response.status !== 200, { endpoint: tag });
  check(response, {
    [`${tag} returns 200`]: (r) => r.status === 200,
  });
}

export default function (data) {
  group('read-only public API', () => {
    get(data, '/health/live', 'health_live');
    get(data, '/health/ready', 'health_ready');
    get(data, '/api/v1/content/tracks', 'content_tracks');
    get(data, '/api/v1/glossary/track01', 'glossary_track01');
  });
  sleep(0.2);
}

export function handleSummary(data) {
  const metrics = data.metrics;
  const duration = metrics.http_req_duration && metrics.http_req_duration.values || {};
  const failures = metrics.whetzy_route_failures && metrics.whetzy_route_failures.values || {};
  return {
    stdout: JSON.stringify({
      workload: '10 VUs; 1m ramp + 3m hold + 1m ramp-down; read-only public routes',
      durationMs: data.state.testRunDurationMs,
      httpReqDurationMs: {
        p50: duration.med ?? null,
        p95: duration['p(95)'] ?? null,
        p99: duration['p(99)'] ?? null,
      },
      routeFailureRate: failures.rate ?? null,
      metrics: Object.keys(metrics),
    }, null, 2) + '\n',
  };
}
