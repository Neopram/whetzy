/**
 * El estado del escritorio del Command Center, sin montar nada: abrir, minimizar,
 * maximizar y cerrar ventanas; el foco que se hereda; lo que se recuerda entre
 * recargas (y lo que NO: ids de personas, cambios sin guardar); el enlace profundo.
 */
import { describe, expect, it, vi } from 'vitest';
import {
  EMPTY_DESK,
  deskReducer,
  formatDeepLink,
  initialDesk,
  parseDeepLink,
  restoreDesk,
  serializeDesk,
  type DeskAction,
  type DeskState,
} from '../components/command/deskState';
import { describeEnv, shortcutLabel } from '../components/command/env';
import { isOpenable, workspaceForTab } from '../components/command/registry';
import { normalize } from '../components/command/CommandPalette';

const run = (actions: DeskAction[], from: DeskState = EMPTY_DESK) => actions.reduce(deskReducer, from);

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

describe('registro de espacios', () => {
  it('solo se abre lo que existe: un módulo en construcción es una promesa', () => {
    expect(isOpenable('overview')).toBe(true);
    expect(isOpenable('futuro')).toBe(false);
    expect(isOpenable('futuro')).toBe(false);
    expect(isOpenable('nada')).toBe(false);
    expect(isOpenable(null)).toBe(false);
  });

  it('cada pestaña vive en un solo espacio', () => {
    expect(workspaceForTab('log')?.id).toBe('users');
    expect(workspaceForTab('growth')?.id).toBe('overview');
    expect(workspaceForTab('content')?.id).toBe('content');
  });
});

describe('ventanas', () => {
  it('abrir añade la ventana, le da el foco y empieza en su primera pestaña', () => {
    const s = run([{ type: 'open', id: 'users' }]);
    expect(s.windows).toHaveLength(1);
    expect(s.active).toBe('users');
    expect(s.windows[0]).toMatchObject({ mode: 'normal', tab: 'users', range: 30, segment: 'all' });
  });

  it('abrir una que ya existe no la duplica: la enfoca, la restaura y puede cambiarle la pestaña', () => {
    const s = run([
      { type: 'open', id: 'users' },
      { type: 'minimize', id: 'users' },
      { type: 'open', id: 'users', tab: 'log' },
    ]);
    expect(s.windows).toHaveLength(1);
    expect(s.windows[0]).toMatchObject({ mode: 'normal', tab: 'log' });
    expect(s.active).toBe('users');
  });

  it('lo que no existe (o está en construcción) no se abre', () => {
    expect(run([{ type: 'open', id: 'futuro' }])).toBe(EMPTY_DESK);
  });

  it('una pestaña de otro espacio se ignora al abrir y al cambiar', () => {
    const s = run([{ type: 'open', id: 'overview', tab: 'log' }, { type: 'setTab', id: 'overview', tab: 'ops' }]);
    expect(s.windows[0].tab).toBe('summary');
  });

  it('minimizar pasa el foco a la última ventana visible, y a nadie si no hay más', () => {
    const two = run([{ type: 'open', id: 'overview' }, { type: 'open', id: 'business' }]);
    const a = deskReducer(two, { type: 'minimize', id: 'business' });
    expect(a.active).toBe('overview');
    expect(a.windows.find((w) => w.id === 'business')?.mode).toBe('minimized');
    expect(deskReducer(a, { type: 'minimize', id: 'overview' }).active).toBeNull();
  });

  it('enfocar una minimizada la restaura; maximizar alterna y enfoca', () => {
    const s = run([{ type: 'open', id: 'overview' }, { type: 'open', id: 'business' }, { type: 'minimize', id: 'overview' }]);
    const f = deskReducer(s, { type: 'focus', id: 'overview' });
    expect(f.active).toBe('overview');
    expect(f.windows.find((w) => w.id === 'overview')?.mode).toBe('normal');
    const m = deskReducer(f, { type: 'toggleMaximize', id: 'business' });
    expect(m.active).toBe('business');
    expect(m.windows.find((w) => w.id === 'business')?.mode).toBe('maximized');
    expect(deskReducer(m, { type: 'toggleMaximize', id: 'business' }).windows.find((w) => w.id === 'business')?.mode).toBe('normal');
  });

  it('cerrar quita la ventana y sus cambios sin guardar, y hereda el foco', () => {
    const s = run([
      { type: 'open', id: 'overview' },
      { type: 'open', id: 'business' },
      { type: 'setDirty', id: 'business', dirty: true },
      { type: 'close', id: 'business' },
    ]);
    expect(s.windows.map((w) => w.id)).toEqual(['overview']);
    expect(s.active).toBe('overview');
    expect(s.dirty).toEqual({});
  });

  it('cerrar una que no es la activa no mueve el foco', () => {
    const s = run([{ type: 'open', id: 'overview' }, { type: 'open', id: 'business' }, { type: 'close', id: 'overview' }]);
    expect(s.active).toBe('business');
  });

  it('cada ventana guarda sus propios filtros', () => {
    const s = run([
      { type: 'open', id: 'overview' },
      { type: 'open', id: 'business' },
      { type: 'setRange', id: 'business', range: 7 },
      { type: 'setSegment', id: 'business', segment: 'en' },
    ]);
    expect(s.windows.find((w) => w.id === 'overview')).toMatchObject({ range: 30, segment: 'all' });
    expect(s.windows.find((w) => w.id === 'business')).toMatchObject({ range: 7, segment: 'en' });
  });

  it('«Ver ficha» abre Usuarios con la persona; al cambiar de pestaña se suelta', () => {
    const s = run([{ type: 'open', id: 'users', tab: 'reports' }, { type: 'open', id: 'users', tab: 'users', userToOpen: 'u-1' }]);
    expect(s.windows[0]).toMatchObject({ tab: 'users', userToOpen: 'u-1' });
    expect(deskReducer(s, { type: 'setTab', id: 'users', tab: 'log' }).windows[0].userToOpen).toBeNull();
  });

  it('avisar de cambios sin guardar dos veces seguidas no cambia el estado (evita repintar en bucle)', () => {
    const s = run([{ type: 'open', id: 'users' }, { type: 'setDirty', id: 'users', dirty: true }]);
    expect(deskReducer(s, { type: 'setDirty', id: 'users', dirty: true })).toBe(s);
    expect(deskReducer(EMPTY_DESK, { type: 'setDirty', id: 'users', dirty: false })).toBe(EMPTY_DESK);
  });
});

describe('recuerdo entre recargas', () => {
  const desk = run([
    { type: 'open', id: 'overview', tab: 'growth' },
    { type: 'open', id: 'users', tab: 'users', userToOpen: 'u-secreto' },
    { type: 'setRange', id: 'overview', range: 90 },
    { type: 'setDirty', id: 'users', dirty: true },
  ]);

  it('guarda qué hay abierto y dónde, pero nunca ids de personas ni cambios sin guardar', () => {
    const raw = serializeDesk(desk);
    expect(raw).not.toContain('u-secreto');
    expect(raw).not.toContain('dirty');
    const back = restoreDesk(raw);
    expect(back.windows.map((w) => [w.id, w.tab, w.range])).toEqual([['overview', 'growth', 90], ['users', 'users', 30]]);
    expect(back.windows.every((w) => w.userToOpen === null)).toBe(true);
    expect(back.active).toBe('users');
    expect(back.dirty).toEqual({});
  });

  it('lo guardado puede estar roto o ser de otra versión: solo entra lo que el registro de hoy reconoce', () => {
    expect(restoreDesk(null)).toBe(EMPTY_DESK);
    expect(restoreDesk('no es json')).toBe(EMPTY_DESK);
    expect(restoreDesk('{"windows":3}')).toBe(EMPTY_DESK);
    const s = restoreDesk(JSON.stringify({
      windows: [
        { id: 'futuro', tab: 'x' },
        { id: 'borrado' },
        { id: 'overview', tab: 'log', range: 5, segment: 'fr', mode: 'volando' },
        { id: 'overview' },
        null,
      ],
      active: 'overview',
    }));
    expect(s.windows).toHaveLength(1);
    expect(s.windows[0]).toMatchObject({ id: 'overview', tab: 'summary', range: 30, segment: 'all', mode: 'normal' });
  });

  it('una ventana minimizada nunca vuelve con el foco', () => {
    const raw = JSON.stringify({ windows: [{ id: 'overview', mode: 'minimized' }], active: 'overview' });
    const s = restoreDesk(raw);
    expect(s.windows[0].mode).toBe('minimized');
    expect(s.active).toBeNull();
  });
});

describe('enlace profundo', () => {
  it('?w=users&t=log abre ese espacio en esa pestaña', () => {
    expect(parseDeepLink('?w=users&t=log')).toEqual({ id: 'users', tab: 'log' });
    expect(parseDeepLink('?w=users')).toEqual({ id: 'users', tab: undefined });
  });

  it('lo que no existe se ignora: espacio desconocido, en construcción o pestaña de otro espacio', () => {
    expect(parseDeepLink('')).toBeNull();
    expect(parseDeepLink('?w=nada')).toBeNull();
    expect(parseDeepLink('?w=futuro')).toBeNull();
    expect(parseDeepLink('?w=overview&t=log')).toEqual({ id: 'overview', tab: undefined });
  });

  it('la URL refleja la ventana activa, con pestaña solo si el espacio tiene varias', () => {
    expect(formatDeepLink(EMPTY_DESK)).toBe('');
    expect(formatDeepLink(run([{ type: 'open', id: 'users', tab: 'log' }]))).toBe('?w=users&t=log');
    expect(formatDeepLink(run([{ type: 'open', id: 'content' }]))).toBe('?w=content');
    expect(formatDeepLink(run([{ type: 'open', id: 'content' }, { type: 'home' }]))).toBe('');
  });

  it('un enlace manda sobre lo recordado, sin perder las otras ventanas', () => {
    const stored = serializeDesk(run([{ type: 'open', id: 'overview' }]));
    const s = initialDesk('?w=users&t=gdpr', stored);
    expect(s.windows.map((w) => w.id)).toEqual(['overview', 'users']);
    expect(s.active).toBe('users');
    expect(s.windows[1].tab).toBe('gdpr');
  });
});

describe('entorno y atajo', () => {
  it('el entorno sale del host y de nada más', () => {
    expect(describeEnv('whetzy.com')).toBe('prod');
    expect(describeEnv('WWW.Whetzy.com')).toBe('prod');
    expect(describeEnv('claude-wonderful-pasteur-1uq.whetzy.pages.dev')).toBe('preview');
    expect(describeEnv('localhost')).toBe('local');
    expect(describeEnv('127.0.0.1')).toBe('local');
    expect(describeEnv('api.whetzy.com')).toBe('unknown');
    expect(describeEnv('whetzy.com.evil.test')).toBe('unknown');
  });

  it('⌘K en Apple, Ctrl K en el resto', () => {
    expect(shortcutLabel('MacIntel')).toBe('⌘K');
    expect(shortcutLabel('iPhone')).toBe('⌘K');
    expect(shortcutLabel('Win32')).toBe('Ctrl K');
  });

  it('la búsqueda ignora tildes y mayúsculas', () => {
    expect(normalize('Seguridad y OPERACIÓN')).toBe('seguridad y operacion');
  });
});
