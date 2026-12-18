/**
 * Revisión de UI del 2026-10-23, back-office: el botón «Reintentar» del error
 * era `onRetry={() => {}}` (no hacía nada) y el MRR se pedía siempre para
 * `month=2026-09`, así que desde octubre enseñaba un mes viejo.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, screen } from '@testing-library/react';
import i18n from '../i18n';
import { openAdminTab, renderAdmin } from './adminDesk';
import adminBodies from './fixtures/adminBodies.json';

const BODIES = adminBodies.bodies as Record<string, unknown>;

let urls: string[] = [];
let failNext = 0;

beforeEach(async () => {
  await i18n.changeLanguage('es');
  urls = [];
  failNext = 0;
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date('2026-10-23T08:00:00Z'));
  vi.stubGlobal('fetch', vi.fn((input: RequestInfo | URL) => {
    urls.push(String(input));
    // El estado del servicio (barra superior del Command Center) no es la pestaña: el fallo
    // que se prueba es el de sus datos, así que esa petición no gasta el turno.
    if (failNext > 0 && !String(input).includes('/admin/ops/health')) {
      failNext -= 1;
      return Promise.resolve(new Response('{}', { status: 500 }));
    }
    const url = String(input);
    const path = url.slice(url.indexOf('/admin/')).split('?')[0];
    const body = BODIES[path] ?? {};
    return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }));
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.useRealTimers(); });

describe('Back-office: reintentar y mes del MRR', () => {
  it('«Reintentar» vuelve a pedir los datos de la pestaña', async () => {
    failNext = 1;
    renderAdmin();
    const retry = await screen.findByRole('button', { name: i18n.t('common.retry') });
    // 47.9: la pestaña de entrada es Resumen (KPI y embudo).
    const before = urls.filter((u) => u.includes('/admin/kpi/dashboard')).length;
    fireEvent.click(retry);
    await vi.waitFor(() => expect(urls.filter((u) => u.includes('/admin/kpi/dashboard')).length).toBe(before + 1));
  });

  it('el MRR no fija un mes: lo pone el servidor (el bug era `month=2026-09` fijo)', async () => {
    // 47.9: en /revenue/mrr el mes solo etiqueta; sin él, el backend pone el mes
    // UTC en curso (admin.py, get_revenue_mrr). Así el cliente no puede quedarse viejo.
    renderAdmin();
    openAdminTab('revenue');
    await vi.waitFor(() => expect(urls.some((u) => u.includes('/admin/revenue/mrr'))).toBe(true));
    const mrr = urls.find((u) => u.includes('/admin/revenue/mrr')) ?? '';
    expect(mrr).not.toContain('month=');
  });
});
