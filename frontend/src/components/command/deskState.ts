import type { AdminRange, AdminSegment } from '../../services/api';
import type { Tab } from '../admin/AdminTabs';
import { isOpenable, workspaceOf, type WorkspaceId } from './registry';

/**
 * Estado del escritorio del Command Center: qué ventanas hay abiertas, cuál
 * tiene el foco y cuáles tienen cambios sin guardar. Es un reductor puro:
 * lo prueba `deskState.test.ts` sin montar nada, y `CommandCenter` solo lo usa.
 */

export type WinMode = 'normal' | 'minimized' | 'maximized';

export interface Win {
  id: WorkspaceId;
  mode: WinMode;
  tab: Tab;
  range: AdminRange;
  segment: AdminSegment;
  /** «Ver ficha» desde Reportes. No se guarda: es un id de persona. */
  userToOpen: string | null;
}

export interface DeskState {
  /** En orden de apertura: es el orden del dock. */
  windows: Win[];
  /** La ventana con el foco; null = el lanzador. */
  active: WorkspaceId | null;
  /** Ventanas con cambios sin guardar (las pone el contenido, p. ej. el editor del Studio). */
  dirty: Partial<Record<WorkspaceId, true>>;
}

export type DeskAction =
  | { type: 'open'; id: WorkspaceId; tab?: Tab; userToOpen?: string }
  | { type: 'close'; id: WorkspaceId }
  | { type: 'minimize'; id: WorkspaceId }
  | { type: 'toggleMaximize'; id: WorkspaceId }
  | { type: 'focus'; id: WorkspaceId }
  | { type: 'home' }
  | { type: 'setTab'; id: WorkspaceId; tab: Tab }
  | { type: 'setRange'; id: WorkspaceId; range: AdminRange }
  | { type: 'setSegment'; id: WorkspaceId; segment: AdminSegment }
  | { type: 'setDirty'; id: WorkspaceId; dirty: boolean };

export const EMPTY_DESK: DeskState = { windows: [], active: null, dirty: {} };

const DEFAULT_RANGE: AdminRange = 30;
const DEFAULT_SEGMENT: AdminSegment = 'all';

function newWin(id: WorkspaceId, tab?: Tab): Win {
  const ws = workspaceOf(id);
  const first = ws?.tabs[0] as Tab;
  return {
    id,
    mode: 'normal',
    tab: tab && ws?.tabs.includes(tab) ? tab : first,
    range: DEFAULT_RANGE,
    segment: DEFAULT_SEGMENT,
    userToOpen: null,
  };
}

/** Quién recibe el foco cuando la ventana activa se cierra o se minimiza: la última abierta que se ve. */
function nextActive(windows: Win[], leaving: WorkspaceId): WorkspaceId | null {
  const visible = windows.filter((w) => w.id !== leaving && w.mode !== 'minimized');
  return visible.length ? visible[visible.length - 1].id : null;
}

function patch(state: DeskState, id: WorkspaceId, fn: (w: Win) => Win): DeskState {
  if (!state.windows.some((w) => w.id === id)) return state;
  return { ...state, windows: state.windows.map((w) => (w.id === id ? fn(w) : w)) };
}

export function deskReducer(state: DeskState, action: DeskAction): DeskState {
  switch (action.type) {
    case 'open': {
      if (!isOpenable(action.id)) return state;
      const exists = state.windows.some((w) => w.id === action.id);
      const windows = exists
        ? state.windows.map((w) => {
            if (w.id !== action.id) return w;
            const ws = workspaceOf(w.id);
            return {
              ...w,
              mode: w.mode === 'minimized' ? ('normal' as const) : w.mode,
              tab: action.tab && ws?.tabs.includes(action.tab) ? action.tab : w.tab,
              userToOpen: action.userToOpen ?? w.userToOpen,
            };
          })
        : [...state.windows, { ...newWin(action.id, action.tab), userToOpen: action.userToOpen ?? null }];
      return { ...state, windows, active: action.id };
    }
    case 'close': {
      if (!state.windows.some((w) => w.id === action.id)) return state;
      const windows = state.windows.filter((w) => w.id !== action.id);
      const { [action.id]: _gone, ...dirty } = state.dirty;
      return {
        windows,
        dirty,
        active: state.active === action.id ? nextActive(state.windows, action.id) : state.active,
      };
    }
    case 'minimize': {
      const next = patch(state, action.id, (w) => ({ ...w, mode: 'minimized' }));
      return next === state
        ? state
        : { ...next, active: state.active === action.id ? nextActive(state.windows, action.id) : state.active };
    }
    case 'toggleMaximize': {
      const next = patch(state, action.id, (w) => ({ ...w, mode: w.mode === 'maximized' ? 'normal' : 'maximized' }));
      return next === state ? state : { ...next, active: action.id };
    }
    case 'focus': {
      const next = patch(state, action.id, (w) => (w.mode === 'minimized' ? { ...w, mode: 'normal' } : w));
      return next === state ? state : { ...next, active: action.id };
    }
    case 'home':
      return { ...state, active: null };
    case 'setTab':
      return patch(state, action.id, (w) =>
        workspaceOf(w.id)?.tabs.includes(action.tab) ? { ...w, tab: action.tab, userToOpen: action.tab === 'users' ? w.userToOpen : null } : w,
      );
    case 'setRange':
      return patch(state, action.id, (w) => ({ ...w, range: action.range }));
    case 'setSegment':
      return patch(state, action.id, (w) => ({ ...w, segment: action.segment }));
    case 'setDirty': {
      if (!state.windows.some((w) => w.id === action.id)) return state;
      // Sin cambio, el mismo estado: un efecto que repite el aviso no debe volver a pintar.
      if (Boolean(state.dirty[action.id]) === action.dirty) return state;
      const dirty = { ...state.dirty };
      if (action.dirty) dirty[action.id] = true;
      else delete dirty[action.id];
      return { ...state, dirty };
    }
  }
}

// ── Enlace profundo (`/admin?w=users&t=log`) y recuerdo entre recargas ─────────

export const DESK_STORAGE_KEY = 'whetzy_cc_desk_v1';
const RANGES: AdminRange[] = [7, 30, 90];
const SEGMENTS: AdminSegment[] = ['all', 'es', 'en'];

interface Saved {
  windows: { id: string; mode?: string; tab?: string; range?: number; segment?: string }[];
  active: string | null;
}

/** Lo que se recuerda: qué hay abierto y dónde, nunca datos de personas ni cambios sin guardar. */
export function serializeDesk(state: DeskState): string {
  const saved: Saved = {
    windows: state.windows.map((w) => ({ id: w.id, mode: w.mode, tab: w.tab, range: w.range, segment: w.segment })),
    active: state.active,
  };
  return JSON.stringify(saved);
}

/** Lo guardado puede estar viejo o manipulado: solo entra lo que el registro de hoy reconoce. */
export function restoreDesk(raw: string | null): DeskState {
  if (!raw) return EMPTY_DESK;
  let saved: Saved;
  try {
    saved = JSON.parse(raw) as Saved;
  } catch {
    return EMPTY_DESK;
  }
  if (!saved || !Array.isArray(saved.windows)) return EMPTY_DESK;
  const seen = new Set<string>();
  const windows: Win[] = [];
  for (const s of saved.windows) {
    if (!s || typeof s.id !== 'string' || seen.has(s.id) || !isOpenable(s.id)) continue;
    seen.add(s.id);
    const ws = workspaceOf(s.id);
    const base = newWin(s.id as WorkspaceId, s.tab as Tab);
    windows.push({
      ...base,
      mode: s.mode === 'minimized' || s.mode === 'maximized' ? s.mode : 'normal',
      tab: ws?.tabs.includes(s.tab as Tab) ? (s.tab as Tab) : base.tab,
      range: RANGES.includes(s.range as AdminRange) ? (s.range as AdminRange) : DEFAULT_RANGE,
      segment: SEGMENTS.includes(s.segment as AdminSegment) ? (s.segment as AdminSegment) : DEFAULT_SEGMENT,
    });
  }
  const active = windows.find((w) => w.id === saved.active && w.mode !== 'minimized')?.id ?? null;
  return { windows, active, dirty: {} };
}

/** `?w=users&t=log` → abrir ese espacio en esa pestaña; lo que no existe se ignora. */
export function parseDeepLink(search: string): { id: WorkspaceId; tab?: Tab } | null {
  const q = new URLSearchParams(search);
  const id = q.get('w');
  if (!isOpenable(id)) return null;
  const tab = q.get('t') as Tab | null;
  return { id, tab: tab && workspaceOf(id)?.tabs.includes(tab) ? tab : undefined };
}

export function formatDeepLink(state: DeskState): string {
  const win = state.windows.find((w) => w.id === state.active);
  if (!win) return '';
  const q = new URLSearchParams({ w: win.id });
  if (workspaceOf(win.id)!.tabs.length > 1) q.set('t', win.tab);
  return `?${q.toString()}`;
}

/** El arranque: un enlace profundo manda sobre lo recordado. */
export function initialDesk(search: string, stored: string | null): DeskState {
  const restored = restoreDesk(stored);
  const link = parseDeepLink(search);
  return link ? deskReducer(restored, { type: 'open', id: link.id, tab: link.tab }) : restored;
}
