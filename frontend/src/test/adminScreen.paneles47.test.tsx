/**
 * 47.9: el panel del dueño pinta lo que el backend devuelve de verdad (formas
 * del contrato, backend/tests/fixtures/admin_contract.json) y no inventa nada:
 * «sin dato» donde el backend lo dice, p90 sin dato con menos de 10 alumnos,
 * y ninguna pestaña enseña `undefined` ni `NaN`.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { AdminScreen } from '../pages/AdminScreen';
import adminBodies from './fixtures/adminBodies.json';

const BODIES: Record<string, unknown> = adminBodies.bodies;

let posted: string[] = [];
let postedBodies: unknown[] = [];
beforeEach(async () => {
  posted = [];
  postedBodies = [];
  await i18n.changeLanguage('es');
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    // La ficha se pide por id; en el fixture está bajo `{user_id}`, como en el contrato.
    const path = url.slice(url.indexOf('/admin/')).split('?')[0].replace(/^\/admin\/users\/[0-9a-f-]{36}$/, '/admin/users/{user_id}');
    if (init?.method === 'POST') {
      posted.push(path);
      postedBodies.push(init.body ? JSON.parse(String(init.body)) : null);
      return new Response(JSON.stringify({ id: 'd1', status: 'cancelled' }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }
    const body = BODIES[path];
    return new Response(JSON.stringify(body ?? {}), { status: body ? 200 : 404, headers: { 'Content-Type': 'application/json' } });
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

const openTab = (name: string) => fireEvent.click(screen.getByRole('tab', { name: i18n.t(`producto:adminPanel.tabs.${name}`) }));

async function openUserDetail() {
  openTab('users');
  fireEvent.change(await screen.findByLabelText(i18n.t('admin.users.searchLabel')), { target: { value: 'test' } });
  fireEvent.click(screen.getByRole('button', { name: i18n.t('admin.users.search') }));
  fireEvent.click(await screen.findByRole('button', { name: /anabanana/ }));
  await screen.findByRole('article');
}


describe('Panel del dueño (47.9)', () => {
  it('Resumen: KPI con su siguiente objetivo, «sin dato» donde no hay, y el embudo', async () => {
    render(<AdminScreen />);
    const reg = await screen.findByTestId(`kpi-${i18n.t('producto:adminPanel.kpi.registered')}`);
    expect(reg).toHaveTextContent('120');
    expect(reg).toHaveTextContent('Siguiente objetivo: 500 (M3)');
    expect(screen.getByTestId(`kpi-${i18n.t('producto:adminPanel.kpi.retention_d30')}`)).toHaveTextContent('sin dato');
    expect(screen.getByRole('list', { name: 'Embudo de actividad' })).toHaveTextContent('40');
  });

  it('Crecimiento: p90 con menos de 10 alumnos es «sin dato», no «0 s»', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('growth');
    const p90 = (await screen.findByText(i18n.t('producto:adminPanel.growth.p90'))).parentElement!;
    expect(p90).toHaveTextContent('sin dato');
    expect(screen.getByText(i18n.t('producto:adminPanel.growth.p50')).parentElement).toHaveTextContent('95 s');
  });

  it('Contenido: cuenta las skills sin preguntas y ordena por las que menos tienen', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('content');
    expect(await screen.findByText('1 de 3 skills sin ninguna pregunta de práctica, en el idioma de la interfaz; sin filtro de segmento ni periodo.')).toBeInTheDocument();
    const rows = screen.getByRole('region', { name: 'Skills con menos preguntas' }).querySelectorAll('tbody tr');
    expect(rows[0]).toHaveTextContent('Dos');
  });

  it('Economía: la alerta de inflación se dice', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('economy');
    expect(await screen.findByText(i18n.t('producto:adminPanel.economy.inflation'))).toBeInTheDocument();
  });

  it('RGPD: cancelar una baja pide un motivo, lo envía y lo confirma (P0-A)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('gdpr');
    fireEvent.click(await screen.findByRole('button', { name: 'Cancelar baja' }));
    const confirm = await screen.findByRole('button', { name: 'Cancelar la baja' });
    expect(confirm).toBeDisabled(); // sin motivo no se envía nada
    expect(posted).toEqual([]);
    fireEvent.change(screen.getByLabelText('Motivo (queda en el registro)'), { target: { value: '  lo pidió por correo ' } });
    fireEvent.click(confirm);
    expect(await screen.findByRole('status')).toHaveTextContent('Baja cancelada.');
    expect(posted).toEqual(['/admin/gdpr/deletions/u-9/cancel']);
    expect(postedBodies).toEqual([{ reason: 'lo pidió por correo' }]);
  });

  it('Ingresos: la conversión llega como fracción y se pinta en % (0.05 → 5 %)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('revenue');
    expect((await screen.findByText(i18n.t('producto:adminPanel.revenue.conversionRate'))).parentElement).toHaveTextContent(/(?<![\d,.])5 %/); // «0,05 %» no vale
  });

  it('Economía: un indicador sin dato no sale «0 %» ni en verde (ronda 2 del verificador)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('economy');
    const fraud = (await screen.findByText(i18n.t('producto:adminPanel.economy.metrics.fraud_pct'))).closest('tr')!;
    expect(fraud).toHaveTextContent('sin dato');
    expect(fraud).not.toHaveTextContent('0 %');
    expect(fraud.querySelector('[data-tone="good"]')).toBeNull();
    // Los motivos de crédito se traducen, no salen crudos.
    expect(screen.getAllByText('Racha de 7 días').length).toBeGreaterThan(0);
    expect(screen.queryByText('streak_7')).toBeNull();
  });

  it('en inglés: nombres de skill, planes y estados en inglés, sin valores crudos', async () => {
    await i18n.changeLanguage('en');
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('growth');
    expect(await screen.findByText('Loops')).toBeInTheDocument();
    expect(screen.queryByText('Bucles')).toBeNull();
    openTab('ops');
    expect(await screen.findByText('Responding')).toBeInTheDocument();
    // Ronda 11: un plan nulo es el gratuito (ADR-41), no «sin plan».
    expect(within(screen.getByRole('region', { name: 'Who uses the tutor most' })).getByText('Free')).toBeInTheDocument();
    openTab('security');
    expect(await screen.findByText('Failed sign-in')).toBeInTheDocument();
    expect(screen.queryByText('login_failed')).toBeNull();
  });

  it('un 403 en un panel de 44.x (Registro) lleva a «solo para el dueño», no a un error', async () => {
    const ok = globalThis.fetch;
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      if (String(input).includes('/admin/action-log')) {
        return new Response(JSON.stringify({ detail: 'owner only' }), { status: 403, headers: { 'Content-Type': 'application/json' } });
      }
      return ok(input, init);
    }));
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('log');
    expect(await screen.findByText(i18n.t('admin.errors.forbidden'))).toBeInTheDocument();
  });

  it('Registro: una fila sin motivo (abrir la ficha) dice «—», no queda en blanco (ronda 5)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('log');
    const rows = await screen.findAllByRole('listitem');
    const view = rows.find((r) => r.textContent?.includes(i18n.t('admin.log.actions.view')))!;
    expect(view.lastElementChild).toHaveTextContent('—');
  });

  it('Operación: sin tarjeta de errores (no hay fuente en la base); la nota manda a Sentry (rondas 6 y 10)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('ops');
    expect(await screen.findByText(new RegExp(i18n.t('producto:adminPanel.ops.errorsNote')))).toBeInTheDocument();
    expect(screen.queryByText(/Errores \(/)).toBeNull();
  });

  it('regalar un plan: las opciones se llaman como se venden (plus = Pro, pro = Pro Max) (ronda 10)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    await openUserDetail();
    fireEvent.click(screen.getByRole('button', { name: i18n.t('admin.users.actions.grant_plan') }));
    const select = await screen.findByLabelText(i18n.t('admin.users.tier'));
    const options = [...select.querySelectorAll('option')].map((o) => [o.value, o.textContent]);
    expect(options).toEqual([['plus', 'Pro'], ['pro', 'Pro Max']]);
  });

  it('la ficha ofrece marcar la cuenta como interna y lo envía con su motivo (P0-D)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    await openUserDetail();
    expect(screen.queryByRole('button', { name: i18n.t('admin.users.actions.unmark_internal') })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: i18n.t('admin.users.actions.mark_internal') }));
    fireEvent.change(await screen.findByLabelText(i18n.t('admin.users.reason')), { target: { value: 'cuenta de pruebas' } });
    fireEvent.click(screen.getByRole('button', { name: i18n.t('admin.users.confirm') }));
    await waitFor(() => expect(posted.some((p) => p.endsWith('/actions/mark_internal'))).toBe(true));
  });

  it('al cambiar el periodo no se quedan las cifras del anterior mientras carga (ronda 6)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('growth');
    await screen.findByText(i18n.t('producto:adminPanel.growth.p50'));
    vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('producto:adminPanel.filters.days', { count: 7 }) }));
    expect(screen.queryByText(i18n.t('producto:adminPanel.growth.p50'))).toBeNull();
  });

  it('una fracción pequeña no se lee como «0»: un K de 0,0042 sale «0,0042» (ronda 7)', async () => {
    render(<AdminScreen />);
    expect(await screen.findByTestId(`kpi-${i18n.t('producto:adminPanel.kpi.k_factor')}`)).toHaveTextContent('0,0042');
  });

  it('cada pestaña enseña solo los filtros que usa (ronda 7)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    const has = (name: string) => screen.queryByRole('group', { name: i18n.t(`producto:adminPanel.filters.${name}`) }) !== null;
    expect([has('segment'), has('range')], 'summary').toEqual([true, false]);
    openTab('ops');
    expect([has('segment'), has('range')], 'ops').toEqual([false, true]);
    openTab('security');
    expect([has('segment'), has('range')], 'security').toEqual([false, false]);
    openTab('growth');
    expect([has('segment'), has('range')], 'growth').toEqual([true, true]);
    expect(await screen.findByText('Activos en 30 días')).toBeInTheDocument();
  });

  it('RGPD: sin tabla de exportaciones pendientes (la exportación es inmediata) (ronda 7)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('gdpr');
    expect(await screen.findByText(i18n.t('producto:adminPanel.gdpr.exportsNote'))).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: /Exportaciones/ })).toBeNull();
  });

  it('lo que no sigue los filtros lo dice: referidos, reportes recientes, accesos y bloqueos (ronda 8)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('economy');
    expect(await screen.findByText(i18n.t('producto:adminPanel.economy.referralsNote'))).toBeInTheDocument();
    openTab('content');
    expect(await screen.findByText(i18n.t('producto:adminPanel.content.recentNote'))).toBeInTheDocument();
    openTab('security');
    expect(await screen.findByText(i18n.t('producto:adminPanel.security.eventsNote'))).toBeInTheDocument();
    expect(screen.getByText(i18n.t('producto:adminPanel.security.lockoutsNote'))).toBeInTheDocument();
    openTab('revenue');
    expect(await screen.findByText(i18n.t('producto:adminPanel.revenue.churnNote'))).toBeInTheDocument();
  });

  // Ronda 11 del verificador §7.
  it('Economía: por motivo, cada movimiento con su signo (los grifos también entran) (ronda 11)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('economy');
    const list = await screen.findByRole('list', { name: i18n.t('producto:adminPanel.economy.byReason') });
    expect(list).toHaveTextContent(/Módulo terminado\s*\+900/);
    expect(list).toHaveTextContent(/−300/);
  });

  it('un plan nulo es el gratuito y se llama «Gratis», como se vende (ronda 11)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('ops');
    const table = await screen.findByRole('region', { name: i18n.t('producto:adminPanel.ops.tutorPerUser') });
    expect(table).toHaveTextContent('Gratis');
    expect(table).not.toHaveTextContent(/Sin plan|Free/);
  });

  it('Economía con un idioma elegido: la lista de referidos es la de ese idioma (seguimiento de 47.9)', async () => {
    // La ronda 11 lo tapó con una nota («la lista es de todos los idiomas»); ahora
    // la petición lleva el segmento y la nota sobra.
    const fetchMock = globalThis.fetch as unknown as ReturnType<typeof vi.fn>;
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('economy');
    await screen.findByText(i18n.t('producto:adminPanel.economy.referralsNote'));
    const seg = screen.getByRole('group', { name: i18n.t('producto:adminPanel.filters.segment') });
    fireEvent.click(within(seg).getByText(i18n.t('producto:adminPanel.filters.es')));
    await waitFor(() => expect(fetchMock.mock.calls.some(([u]) => String(u).includes('/admin/economy/referrals') && String(u).includes('segment=es'))).toBe(true));
    expect(screen.queryByText(/todos los idiomas/)).toBeNull();
  });

  it('Operación: el tutor por día pinta todo el periodo, con los días sin uso a cero (ronda 11)', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(new Date('2026-10-25T12:00:00Z'));
    try {
      render(<AdminScreen />);
      await screen.findAllByTestId(/^kpi-/);
      openTab('ops');
      const chart = await screen.findByRole('img', { name: /Explicaciones por día/ });
      expect(chart.getAttribute('aria-label')).toBe(i18n.t('producto:adminPanel.dayBars', {
        label: i18n.t('producto:adminPanel.ops.tutorPerDay'), total: 7, days: 30, active: 2,
      }));
      const bars = chart.querySelectorAll('rect');
      expect(bars).toHaveLength(30);
      expect(bars[bars.length - 1].querySelector('title')?.textContent).toBe('2026-10-25: 0');
      expect(bars[bars.length - 2].querySelector('title')?.textContent).toBe('2026-10-24: 5');
      expect(bars[bars.length - 6].querySelector('title')?.textContent).toBe('2026-10-20: 2');
    } finally {
      vi.useRealTimers();
    }
  });

  it('ninguna pestaña enseña undefined, NaN ni «Invalid Date» (Usuarios con la ficha abierta y Registro incluidos)', async () => {
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    for (const tab of ['summary', 'growth', 'revenue', 'economy', 'content', 'ops', 'security', 'gdpr', 'log']) {
      openTab(tab);
      await screen.findAllByRole('heading', { level: 2 });
      await new Promise((r) => setTimeout(r, 30));
      expect(document.body.textContent, tab).not.toMatch(/undefined|NaN|Invalid Date/);
    }
    await openUserDetail();
    expect(document.body.textContent, 'users').not.toMatch(/undefined|NaN|Invalid Date/);
  });

  it('Usuarios en inglés: plan, RGPD y eventos de acceso traducidos, no crudos (ronda 3 del verificador)', async () => {
    await i18n.changeLanguage('en');
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    await openUserDetail();
    const detail = screen.getByRole('article');
    // ADR-41: el código `plus` se vende como «Pro» y `pro` como «Pro Max» (ronda 10).
    expect(detail).toHaveTextContent('Pro · ');
    expect(detail).toHaveTextContent('Pro Max');
    expect(detail.textContent).not.toMatch(/Plus/);
    expect(detail).toHaveTextContent('Export');
    expect(detail).toHaveTextContent('Sign-in · OK');
    expect(detail.textContent).not.toMatch(/\bplus\b|login_success|\bexport\b|success/);
  });

  it('una fecha ilegible del backend sale «—» en Registro y en la ficha, nunca «Invalid Date»', async () => {
    const ok = globalThis.fetch;
    vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const res = await ok(input, init);
      const url = String(input);
      if (!url.includes('/admin/action-log') && !/\/admin\/users\/[0-9a-f-]{36}$/.test(url)) return res;
      const body = JSON.parse(JSON.stringify(await res.json()).replace(/"20\d\d-[^"]+Z"/g, '"no-es-una-fecha"'));
      return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }));
    render(<AdminScreen />);
    await screen.findAllByTestId(/^kpi-/);
    openTab('log');
    await screen.findAllByText(/dueno/);
    expect(document.body.textContent).not.toMatch(/Invalid Date/);
    await openUserDetail();
    expect(document.body.textContent).not.toMatch(/Invalid Date/);
  });
});
