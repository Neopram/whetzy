/**
 * App Store 1.2: el cliente de `/moderation/*`. Desbloquear responde 204 sin
 * cuerpo, y `request()` hacía siempre `res.json()`: el desbloqueo salía bien en
 * el servidor y la pantalla decía que había fallado.
 */
import { afterEach, describe, expect, it, vi } from 'vitest';
import { moderation } from '../services/api';

afterEach(() => vi.unstubAllGlobals());

function stub(status: number, body?: unknown) {
  const fetchMock = vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), {
    status, headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
  }));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('moderation', () => {
  it('desbloquear con un 204 sin cuerpo se resuelve, no se rechaza', async () => {
    const f = stub(204);
    await expect(moderation.unblock('u-1')).resolves.toBeUndefined();
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toMatch(/\/moderation\/block\/u-1$/);
    expect(init.method).toBe('DELETE');
  });

  it('reportar manda id, motivo y dónde se vio', async () => {
    const f = stub(201, { id: 'r1', reported_id: 'u-2', reason: 'spam', context: 'league', created_at: '2026-10-26T10:00:00Z' });
    await moderation.report('u-2', 'spam', 'league');
    const [url, init] = f.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toMatch(/\/moderation\/report$/);
    expect(JSON.parse(String(init.body))).toEqual({ reported_user_id: 'u-2', reason: 'spam', context: 'league' });
  });

  it('bloquear y listar los bloqueados', async () => {
    const f = stub(201, { user_id: 'u-3', username: 'beto', display_name: 'Beto', blocked_at: '2026-10-26T10:00:00Z' });
    await moderation.block('u-3');
    expect(JSON.parse(String((f.mock.calls[0] as unknown as [string, RequestInit])[1].body))).toEqual({ user_id: 'u-3' });

    stub(200, [{ user_id: 'u-3', username: 'beto', display_name: 'Beto', blocked_at: '2026-10-26T10:00:00Z' }]);
    expect((await moderation.blocked())[0].username).toBe('beto');
  });
});
