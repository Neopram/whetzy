/**
 * El Command Center montado de verdad: lanzador, ventanas que conservan su
 * estado, dock, paleta Ctrl+K, enlace profundo, recuerdo entre recargas, y los
 * dos 403 (no es el dueño / falta la 2FA). La API es el fixture compartido del
 * contrato (`adminBodies.json`), como en `adminScreen.paneles47`.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { AdminScreen } from '../pages/AdminScreen';
import { DESK_STORAGE_KEY } from '../components/command/deskState';
import { WORKSPACES } from '../components/command/registry';
import adminBodies from './fixtures/adminBodies.json';

// Ya no queda ningún módulo «en construcción» en el registro real. El mecanismo (tarjeta
// deshabilitada, no se abre, no sale en la paleta ni en un enlace profundo) se sigue vigilando
// con un módulo planeado ficticio que solo existe en este fichero de tests.
vi.mock('../components/command/registry', async (importOriginal) => {
  const real = await importOriginal<typeof import('../components/command/registry')>();
  const planned = { id: 'futuro', icon: 'tablero', tabs: [], status: 'planned' } as never as (typeof real.WORKSPACES)[number];
  const all = [...real.WORKSPACES, planned];
  const by = new Map<string, (typeof all)[number]>(all.map((w) => [w.id, w]));
  return {
    ...real,
    WORKSPACES: all,
    workspaceOf: (id: string | null | undefined) => (id ? by.get(id) : undefined),
    isOpenable: (id: string | null | undefined) => (id ? by.get(id)?.status === 'live' : false),
    workspaceForTab: (tab: string) => all.find((w) => (w.tabs as string[]).includes(tab)),
  };
});

const BODIES: Record<string, unknown> = adminBodies.bodies;
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

function stubApi(override?: (path: string) => Response | undefined) {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    const path = url.slice(url.indexOf('/admin/')).split('?')[0].replace(/^\/admin\/users\/[0-9a-f-]{36}$/, '/admin/users/{user_id}');
    const forced = override?.(path);
    if (forced) return forced;
    const body = BODIES[path];
    return json(body ?? {}, body ? 200 : 404);
  }));
}

const title = (id: string) => i18n.t(`command.ws.${id}.title`);
const card = (id: string) => document.querySelector<HTMLButtonElement>(`button[aria-describedby="cc-ws-${id}-desc"]`)!;
// Por su encabezado y no por el rol: jsdom no calcula el nombre de una región con `hidden`,
// y las ventanas ocultas (minimizadas o detrás de otra) son justo las que hay que inspeccionar.
const win = (id: string) => {
  const heading = [...document.querySelectorAll('section h2')].find((h) => h.textContent === title(id));
  if (!heading) throw new Error(`no hay ventana «${title(id)}»`);
  return heading.closest('section') as HTMLElement;
};
const dockItem = (id: string) => within(screen.getByRole('navigation', { name: i18n.t('command.dock.label') })).getByRole('button', { name: title(id) });

beforeEach(async () => {
  await i18n.changeLanguage('es');
  window.sessionStorage.clear();
  window.history.replaceState(null, '', '/');
  stubApi();
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  window.history.replaceState(null, '', '/');
});

describe('lanzador', () => {
  it('muestra los módulos registrados; lo que no existe sale «en construcción» y no se abre', () => {
    render(<AdminScreen />);
    expect(screen.getByRole('heading', { level: 1, name: 'Whetzy Command Center' })).toBeInTheDocument();
    for (const ws of WORKSPACES) {
      const c = card(ws.id);
      expect(c).toHaveTextContent(title(ws.id));
      expect(c.disabled).toBe(ws.status === 'planned');
      if (ws.status === 'planned') expect(c).toHaveTextContent(i18n.t('command.launcher.planned'));
    }
    expect(WORKSPACES.filter((w) => w.status === 'live')).toHaveLength(7);
    expect(WORKSPACES.filter((w) => w.status === 'planned').map((w) => w.id)).toEqual(['futuro']);
  });

  it('no abre nada hasta que se pide: ninguna petición de datos salvo el estado del servicio', async () => {
    render(<AdminScreen />);
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    const urls = vi.mocked(fetch).mock.calls.map((c) => String(c[0]));
    expect(urls.every((u) => u.includes('/admin/ops/health'))).toBe(true);
  });
});

describe('ventanas', () => {
  it('abrir un módulo lo pinta en una ventana con su dock; el lanzador deja paso', async () => {
    render(<AdminScreen />);
    fireEvent.click(card('overview'));
    expect(win('overview')).toBeVisible();
    expect(await screen.findByTestId(`kpi-${i18n.t('producto:adminPanel.kpi.registered')}`)).toHaveTextContent('120');
    expect(dockItem('overview')).toHaveAttribute('aria-current', 'page');
    expect(document.querySelector('#cc-launcher-title')).toBeNull();
  });

  it('minimizar y volver conserva la pestaña y los filtros (la ventana sigue montada)', async () => {
    render(<AdminScreen />);
    fireEvent.click(card('business'));
    fireEvent.click(await screen.findByRole('tab', { name: i18n.t('producto:adminPanel.tabs.economy') }));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('producto:adminPanel.filters.days', { count: 7 }) }));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.window.minimize', { name: title('business') }) }));
    // Sin ventanas visibles vuelve el lanzador, y la tarjeta dice que sigue abierta.
    expect(card('business')).toHaveTextContent(i18n.t('command.launcher.open'));
    expect(win('business')).not.toBeVisible();
    fireEvent.click(dockItem('business'));
    expect(win('business')).toBeVisible();
    expect(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.economy') })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('button', { name: i18n.t('producto:adminPanel.filters.days', { count: 7 }) })).toHaveAttribute('aria-pressed', 'true');
  });

  it('varias ventanas a la vez: cambiar de una a otra no pierde la primera', async () => {
    render(<AdminScreen />);
    fireEvent.click(card('overview'));
    await screen.findAllByTestId(/^kpi-/);
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.dock.home') }));
    fireEvent.click(card('security'));
    expect(win('security')).toBeVisible();
    expect(win('overview')).not.toBeVisible();
    fireEvent.click(dockItem('overview'));
    expect(win('overview')).toBeVisible();
    expect(win('security')).not.toBeVisible();
    expect(screen.getAllByTestId(/^kpi-/).length).toBeGreaterThan(0);
  });

  it('maximizar alterna con restaurar y lo dice a los lectores de pantalla', () => {
    render(<AdminScreen />);
    fireEvent.click(card('content'));
    const max = screen.getByRole('button', { name: i18n.t('command.window.maximize', { name: title('content') }) });
    expect(max).toHaveAttribute('aria-pressed', 'false');
    fireEvent.click(max);
    expect(win('content')).toHaveAttribute('data-mode', 'maximized');
    const restore = screen.getByRole('button', { name: i18n.t('command.window.restore', { name: title('content') }) });
    expect(restore).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(restore);
    expect(win('content')).toHaveAttribute('data-mode', 'normal');
  });

  it('cerrar sin cambios sin guardar cierra al momento y la ventana desaparece del dock', () => {
    render(<AdminScreen />);
    fireEvent.click(card('content'));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.window.close', { name: title('content') }) }));
    expect([...document.querySelectorAll('section h2')].some((h) => h.textContent === title('content'))).toBe(false);
    expect(within(screen.getByRole('navigation', { name: i18n.t('command.dock.label') })).queryByRole('button', { name: title('content') })).toBeNull();
  });

  it('«Ver ficha» desde Reportes abre Usuarios en la pestaña de la ficha', async () => {
    render(<AdminScreen />);
    fireEvent.click(card('users'));
    fireEvent.click(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.reports') }));
    fireEvent.click(await screen.findByRole('button', { name: new RegExp(i18n.t('producto:adminPanel.reports.openUserText')) }));
    expect(await screen.findByRole('article')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.users') })).toHaveAttribute('aria-selected', 'true');
  });
});

describe('paleta de comandos', () => {
  it('Ctrl+K la abre, filtra sin tildes, Intro abre el módulo y Esc la cierra', async () => {
    render(<AdminScreen />);
    fireEvent.keyDown(window, { key: 'k', ctrlKey: true });
    const input = await screen.findByRole('combobox', { name: i18n.t('command.palette.label') });
    await waitFor(() => expect(input).toHaveFocus());
    fireEvent.change(input, { target: { value: 'operacion' } });
    const options = screen.getAllByRole('option');
    expect(options[0]).toHaveTextContent(title('security'));
    fireEvent.keyDown(input, { key: 'Enter' });
    expect(win('security')).toBeVisible();
    await waitFor(() => expect(screen.queryByRole('combobox')).toBeNull());
  });

  it('⌘K también; las flechas mueven la selección y se puede abrir una sección concreta', async () => {
    render(<AdminScreen />);
    fireEvent.keyDown(window, { key: 'K', metaKey: true });
    const input = await screen.findByRole('combobox');
    fireEvent.change(input, { target: { value: 'registro' } });
    const log = screen.getAllByRole('option').find((o) => o.textContent?.includes('›'))!;
    expect(log).toHaveTextContent(i18n.t('producto:adminPanel.tabs.log'));
    fireEvent.keyDown(input, { key: 'ArrowDown' });
    fireEvent.keyDown(input, { key: 'ArrowUp' });
    fireEvent.click(log);
    expect(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.log') })).toHaveAttribute('aria-selected', 'true');
  });

  it('sin coincidencias lo dice, y los módulos en construcción no aparecen', async () => {
    render(<AdminScreen />);
    fireEvent.keyDown(window, { key: 'k', ctrlKey: true });
    const input = await screen.findByRole('combobox');
    fireEvent.change(input, { target: { value: 'futuro' } });
    expect(screen.queryAllByRole('option')).toHaveLength(0);
    expect(screen.getByRole('status')).toHaveTextContent(i18n.t('command.palette.empty'));
  });

  it('Ctrl+K sin «k» (otro atajo) no la abre', () => {
    render(<AdminScreen />);
    fireEvent.keyDown(window, { key: 'j', ctrlKey: true });
    expect(screen.queryByRole('combobox')).toBeNull();
  });
});

describe('enlace profundo y recuerdo', () => {
  it('/admin?w=users&t=log abre Usuarios en el Registro', async () => {
    window.history.replaceState(null, '', '/admin?w=users&t=log');
    render(<AdminScreen />);
    expect(win('users')).toBeVisible();
    expect(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.log') })).toHaveAttribute('aria-selected', 'true');
    expect(await screen.findByText(i18n.t('admin.log.actions.view'))).toBeInTheDocument();
  });

  it('en /admin la URL sigue a la ventana activa; en la app (otra ruta) no se toca', () => {
    window.history.replaceState(null, '', '/admin');
    const { unmount } = render(<AdminScreen />);
    fireEvent.click(card('users'));
    expect(window.location.search).toBe('?w=users&t=users');
    fireEvent.click(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.gdpr') }));
    expect(window.location.search).toBe('?w=users&t=gdpr');
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.dock.home') }));
    expect(window.location.search).toBe('');
    unmount();
    cleanup();

    window.history.replaceState(null, '', '/perfil-simulado');
    render(<AdminScreen />);
    fireEvent.click(card('content'));
    expect(window.location.pathname + window.location.search).toBe('/perfil-simulado');
  });

  it('recargar recupera las ventanas y sus pestañas, y no guarda nada de personas', () => {
    const first = render(<AdminScreen />);
    fireEvent.click(card('users'));
    fireEvent.click(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.log') }));
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.dock.home') }));
    fireEvent.click(card('content'));
    first.unmount();
    cleanup();

    const saved = window.sessionStorage.getItem(DESK_STORAGE_KEY)!;
    expect(saved).not.toMatch(/@|userToOpen/);

    render(<AdminScreen />);
    expect(win('content')).toBeVisible();
    expect(win('users')).not.toBeVisible();
    fireEvent.click(dockItem('users'));
    expect(screen.getByRole('tab', { name: i18n.t('producto:adminPanel.tabs.log') })).toHaveAttribute('aria-selected', 'true');
  });

  it('sin almacenamiento (modo privado) arranca vacío en vez de romperse', () => {
    const spy = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => { throw new Error('bloqueado'); });
    const set = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('bloqueado'); });
    render(<AdminScreen />);
    fireEvent.click(card('content'));
    expect(win('content')).toBeVisible();
    spy.mockRestore();
    set.mockRestore();
  });
});

describe('permisos', () => {
  it('un 403 de «no eres el dueño» deja solo el mensaje y el enlace de vuelta', async () => {
    stubApi(() => json({ detail: 'Owner access required' }, 403));
    render(<AdminScreen />);
    expect(await screen.findByText(i18n.t('admin.errors.forbidden'))).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: i18n.t('command.dock.home') })).toBeNull();
    expect(screen.getByRole('link', { name: i18n.t('admin.errors.backHome') })).toHaveAttribute('href', '/');
  });

  it('un 403 «2fa_required» se explica una vez, arriba, y el escritorio sigue abierto', async () => {
    stubApi(() => json({ detail: '2fa_required' }, 403));
    render(<AdminScreen />);
    expect(await screen.findByRole('alert')).toHaveTextContent(i18n.t('admin.users.errors.twoFactor'));
    expect(screen.queryByText(i18n.t('admin.errors.forbidden'))).toBeNull();
    expect(card('overview')).toBeInTheDocument();
  });

  it('el estado del servicio sale de /admin/ops/health, no de una cifra inventada', async () => {
    render(<AdminScreen />);
    expect(await screen.findByText(i18n.t('command.health.ok'))).toBeInTheDocument();
    cleanup();
    stubApi((path) => (path === '/admin/ops/health' ? json({ status: 'unhealthy', database: 'error', timestamp: 'x' }) : undefined));
    render(<AdminScreen />);
    expect(await screen.findByText(i18n.t('command.health.bad'))).toBeInTheDocument();
  });

  it('el entorno se rotula por el host', () => {
    render(<AdminScreen />);
    expect(screen.getByText(i18n.t('command.env.label', { env: i18n.t('command.env.local') }))).toBeInTheDocument();
  });
});
