/**
 * El backend envía Web Push (`push_service.send_to_user`: `{title, body, tag, ...data}`) y el cliente se suscribe
 * (`usePushNotifications`), pero `public/sw.js` solo tenía `install`, `activate` y `fetch`: sin `push` y sin
 * `notificationclick` el navegador recibía el mensaje y NO mostraba nada (hallazgo S-9, 2026-11-06).
 *
 * El service worker se ejecuta aquí sobre un `self` simulado que captura los listeners.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeEach, describe, expect, it, vi } from 'vitest';

type Listener = (event: unknown) => void;
const SW_SOURCE = readFileSync(join(__dirname, '../../public/sw.js'), 'utf-8');

function loadSw() {
  const listeners = new Map<string, Listener>();
  const shown: Array<{ title: string; options: Record<string, unknown> }> = [];
  const focus = vi.fn();
  const openWindow = vi.fn();
  let windows: Array<{ focus: () => void }> = [];
  const self = {
    addEventListener: (type: string, fn: Listener) => listeners.set(type, fn),
    skipWaiting: () => undefined,
    clients: {
      claim: () => Promise.resolve(),
      matchAll: () => Promise.resolve(windows),
      openWindow,
    },
    registration: {
      showNotification: (title: string, options: Record<string, unknown>) => {
        shown.push({ title, options });
        return Promise.resolve();
      },
    },
    location: { origin: 'https://whetzy.com' },
  };
  const caches = { open: () => Promise.resolve({ addAll: () => Promise.resolve() }), keys: () => Promise.resolve([]) };
  new Function('self', 'caches', SW_SOURCE)(self, caches);
  return {
    listeners,
    shown,
    focus,
    openWindow,
    setWindows: (w: Array<{ focus: () => void }>) => (windows = w),
  };
}

async function fire(listeners: Map<string, Listener>, type: string, event: Record<string, unknown>) {
  let pending: Promise<unknown> = Promise.resolve();
  listeners.get(type)?.({ ...event, waitUntil: (p: Promise<unknown>) => (pending = p) });
  await pending;
}

describe('public/sw.js — Web Push (S-9)', () => {
  let sw: ReturnType<typeof loadSw>;
  beforeEach(() => {
    sw = loadSw();
  });

  it('registra los manejadores push y notificationclick', () => {
    expect(sw.listeners.has('push')).toBe(true);
    expect(sw.listeners.has('notificationclick')).toBe(true);
  });

  it('muestra la notificación con el título, el cuerpo y la etiqueta que manda el servidor', async () => {
    const data = { title: '🔥 ¡No pierdas tu racha!', body: 'Llevas 4 días seguidos', tag: 'streak-reminder' };
    await fire(sw.listeners, 'push', { data: { json: () => data } });
    expect(sw.shown).toHaveLength(1);
    expect(sw.shown[0].title).toBe(data.title);
    expect(sw.shown[0].options).toMatchObject({ body: data.body, tag: 'streak-reminder' });
  });

  it('un push vacío o con JSON roto sigue mostrando algo (nunca una notificación muda del navegador)', async () => {
    await fire(sw.listeners, 'push', { data: null });
    await fire(sw.listeners, 'push', {
      data: {
        json: () => {
          throw new Error('JSON roto');
        },
      },
    });
    expect(sw.shown).toHaveLength(2);
    expect(sw.shown.every((n) => n.title === 'Whetzy')).toBe(true);
  });

  it('al pulsar con la app abierta enfoca esa ventana; sin ventana abre la app', async () => {
    const win = { focus: sw.focus };
    sw.setWindows([win]);
    await fire(sw.listeners, 'notificationclick', { notification: { close: vi.fn(), data: { url: '/' } } });
    expect(sw.focus).toHaveBeenCalledTimes(1);
    expect(sw.openWindow).not.toHaveBeenCalled();

    sw.setWindows([]);
    await fire(sw.listeners, 'notificationclick', { notification: { close: vi.fn(), data: { url: '/' } } });
    expect(sw.openWindow).toHaveBeenCalledWith('/');
  });

  it('solo abre rutas de la propia app: una URL externa o con esquema ajeno cae a «/»', async () => {
    sw.setWindows([]);
    for (const url of ['https://evil.example/x', '//evil.example', 'javascript:alert(1)']) {
      sw.openWindow.mockClear();
      await fire(sw.listeners, 'push', { data: { json: () => ({ title: 't', body: 'b', url }) } });
      const shownUrl = (sw.shown[sw.shown.length - 1].options.data as { url: string }).url;
      expect(shownUrl).toBe('/');
      await fire(sw.listeners, 'notificationclick', { notification: { close: vi.fn(), data: { url } } });
      expect(sw.openWindow).toHaveBeenCalledWith('/');
    }
  });
});
