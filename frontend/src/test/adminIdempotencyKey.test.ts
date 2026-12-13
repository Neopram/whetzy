import { beforeEach, describe, expect, it, vi } from 'vitest';

import {
  clearAdminIdempotencyKey,
  getAdminIdempotencyKey,
} from '../services/api';

describe('Owner mutation idempotency key persistence', () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it('reuses one UUIDv4 for the same action, target and command across reloads', async () => {
    const command = { reason: 'synthetic resolution reason' };
    const first = await getAdminIdempotencyKey('resolve_report', 'synthetic-report-1', command);

    // A second call models a freshly mounted component after page reload:
    // only tab-scoped sessionStorage survives, not the component ref.
    const afterReload = await getAdminIdempotencyKey('resolve_report', 'synthetic-report-1', command);

    expect(first).toMatch(
      /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i,
    );
    expect(afterReload).toBe(first);
  });

  it('isolates changed commands without storing their plaintext payload', async () => {
    const first = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-1',
      { reason: 'original synthetic reason' },
    );
    const changed = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-1',
      { reason: 'changed synthetic reason' },
    );
    const storedNames = Array.from({ length: sessionStorage.length }, (_, i) =>
      sessionStorage.key(i) ?? '',
    );
    const storedValues = storedNames.map((name) => sessionStorage.getItem(name) ?? '');

    expect(changed).not.toBe(first);
    expect(storedNames).toHaveLength(2);
    expect(storedNames.join('\n')).not.toContain('original synthetic reason');
    expect(storedNames.join('\n')).not.toContain('changed synthetic reason');
    expect(storedValues.join('\n')).not.toContain('original synthetic reason');
    expect(storedValues.join('\n')).not.toContain('changed synthetic reason');
  });

  it('isolates keys by action and target', async () => {
    const reportKey = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-1',
      { reason: 'synthetic' },
    );
    const deletionKey = await getAdminIdempotencyKey(
      'cancel_deletion',
      'synthetic-user-1',
      { reason: 'synthetic' },
    );

    expect(deletionKey).not.toBe(reportKey);
    expect(sessionStorage.length).toBe(2);
    expect(Array.from({ length: sessionStorage.length }, (_, i) => sessionStorage.key(i))).toEqual(
      expect.arrayContaining([
        expect.stringContaining(':resolve_report:synthetic-report-1:'),
        expect.stringContaining(':cancel_deletion:synthetic-user-1:'),
      ]),
    );
  });

  it('removes only the completed command key', async () => {
    const completedCommand = { reason: 'completed synthetic action' };
    const pendingCommand = { reason: 'pending synthetic action' };
    const completed = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-1',
      completedCommand,
    );
    const pending = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-2',
      pendingCommand,
    );

    await clearAdminIdempotencyKey('resolve_report', 'synthetic-report-1', completedCommand);

    const nextCompleted = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-1',
      completedCommand,
    );
    const stillPending = await getAdminIdempotencyKey(
      'resolve_report',
      'synthetic-report-2',
      pendingCommand,
    );
    expect(nextCompleted).not.toBe(completed);
    expect(stillPending).toBe(pending);
  });

  it('fails closed when the key cannot be persisted in this tab', async () => {
    const store = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new DOMException('storage disabled', 'SecurityError');
    });
    try {
      await expect(
        getAdminIdempotencyKey('resolve_report', 'synthetic-report-3', { reason: 'synthetic' }),
      ).rejects.toThrow('owner_action_key_storage_unavailable');
    } finally {
      store.mockRestore();
    }
  });
});
