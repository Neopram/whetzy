import { beforeEach, describe, expect, it } from 'vitest';

import {
  clearAdminIdempotencyKey,
  getAdminIdempotencyKey,
} from '../services/api';

describe('Owner mutation idempotency key persistence', () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it('reuses one UUIDv4 for the same action and resource after a reload boundary', () => {
    const first = getAdminIdempotencyKey('resolve_report', 'synthetic-report-1');

    // A second call models a freshly mounted component after page reload:
    // only tab-scoped sessionStorage survives, not the component ref.
    const afterReload = getAdminIdempotencyKey('resolve_report', 'synthetic-report-1');

    expect(first).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,
    );
    expect(afterReload).toBe(first);
  });

  it('isolates keys by action and target without storing command payloads', () => {
    const reportKey = getAdminIdempotencyKey('resolve_report', 'synthetic-report-1');
    const deletionKey = getAdminIdempotencyKey('cancel_deletion', 'synthetic-user-1');
    const storedNames = Array.from({ length: sessionStorage.length }, (_, i) =>
      sessionStorage.key(i) ?? '',
    );

    expect(deletionKey).not.toBe(reportKey);
    expect(storedNames).toContain(
      'whetzy:admin-action-key:v1:resolve_report:synthetic-report-1',
    );
    expect(storedNames).toContain(
      'whetzy:admin-action-key:v1:cancel_deletion:synthetic-user-1',
    );
    expect(storedNames.join('\n')).not.toContain('reason');
    expect(storedNames.join('\n')).not.toContain('email');
  });

  it('removes only the completed action key', () => {
    const completed = getAdminIdempotencyKey('resolve_report', 'synthetic-report-1');
    const pending = getAdminIdempotencyKey('resolve_report', 'synthetic-report-2');

    clearAdminIdempotencyKey('resolve_report', 'synthetic-report-1');

    const nextCompleted = getAdminIdempotencyKey('resolve_report', 'synthetic-report-1');
    const stillPending = getAdminIdempotencyKey('resolve_report', 'synthetic-report-2');
    expect(nextCompleted).not.toBe(completed);
    expect(stillPending).toBe(pending);
  });
});
