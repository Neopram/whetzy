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
const routeLatency = new Trend('whetzy_pool_route_latency', true);
const routeFailures = new Rate('whetzy_pool_route_failures');

export const options = {
  scenarios: {
    pool_pressure: {
      executor: 'ramping-vus',
      startVUs: 1,
      stages: [
        { duration: '30s', target: 40 },
        { duration: '2m', target: 40 },
        { duration: '30s', target: 0 },
      ],
      gracefulRampDown: '30s',
    },
    recovery_probe: {
      executor: 'constant-vus',
      vus: 1,
      duration: '1m',
      startTime: '3m',
      exec: 'recovery',
    },
  },
  // Read-only workload. No queue, payment, tutor or learning mutations.
  // The result records pool-pressure and post-pressure recovery; it does not
  // claim that 40 VUs saturate every deployment's configured pool.
};

export function setup() {
  assertSafeTarget();
  return { baseUrl: BASE_URL };
}

function probe(data, path, tag, phase) {
  const response = http.get(`${data.baseUrl}${path}`, {
    timeout: TIMEOUT,
    tags: { phase, endpoint: tag },
  });
  routeLatency.add(response.timings.duration, { endpoint: tag });
  routeFailures.add(response.status !== 200, { endpoint: tag });
  check(response, { [`${tag} remains available`]: (r) => r.status === 200 });
}

export default function (data) {
  group('DB pool pressure — read only', () => {
    probe(data, '/health/ready', 'health_ready', 'pressure');
    probe(data, '/api/v1/content/tracks', 'content_tracks', 'pressure');
  });
  sleep(0.05);
}

export function recovery(data) {
  group('post-pressure recovery — read only', () => {
    probe(data, '/health/ready', 'health_ready_recovery', 'recovery');
    probe(data, '/api/v1/content/tracks', 'content_tracks_recovery', 'recovery');
  });
  sleep(1);
}

export function handleSummary(data) {
  const metrics = data.metrics;
  const duration = metrics.http_req_duration && metrics.http_req_duration.values || {};
  const failures = metrics.whetzy_pool_route_failures && metrics.whetzy_pool_route_failures.values || {};
  return {
    stdout: JSON.stringify({
      workload: '40 VUs for 2m after 30s ramp; 1-VU recovery probe after pressure',
      readOnly: true,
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
