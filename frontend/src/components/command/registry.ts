import type { IconV2Name } from '../common/AppIcon';
import type { Tab } from '../admin/AdminTabs';

/**
 * Registro de espacios de trabajo del Command Center (docs/Whetzy_Command_Center_Design_Spec.html §3, §10).
 *
 * Es una lista estática y revisable en el PR, no un sistema de plugins: añadir un
 * módulo es añadir una fila aquí y su cuerpo en `DeskWindow`; el shell no cambia.
 * Cada espacio agrupa las pestañas que ya existían (su contenido no se reescribe)
 * y un espacio sin pestañas es una promesa, no una función: se ve en el lanzador
 * como «en construcción» y no se puede abrir.
 */

export type WorkspaceId = 'overview' | 'business' | 'content' | 'security' | 'users' | 'contentStudio' | 'academic';

export interface Workspace {
  id: WorkspaceId;
  icon: IconV2Name;
  /** Pestañas que contiene; vacío = todavía no existe. */
  tabs: Tab[];
  status: 'live' | 'planned';
}

export const WORKSPACES: Workspace[] = [
  { id: 'overview', icon: 'tablero', tabs: ['summary', 'growth'], status: 'live' },
  { id: 'business', icon: 'crecimiento', tabs: ['revenue', 'economy'], status: 'live' },
  { id: 'content', icon: 'base_conocimiento', tabs: ['content'], status: 'live' },
  { id: 'security', icon: 'servidor_rayo', tabs: ['ops', 'security'], status: 'live' },
  { id: 'users', icon: 'auditoria', tabs: ['users', 'reports', 'gdpr', 'log'], status: 'live' },
  { id: 'contentStudio', icon: 'docs_codigo', tabs: ['studio'], status: 'live' },
  { id: 'academic', icon: 'aprendizaje_medalla', tabs: ['academic'], status: 'live' },
];

const BY_ID = new Map(WORKSPACES.map((w) => [w.id, w]));

export function workspaceOf(id: string | null | undefined): Workspace | undefined {
  return id ? BY_ID.get(id as WorkspaceId) : undefined;
}

/** Solo se abre lo que existe. */
export function isOpenable(id: string | null | undefined): id is WorkspaceId {
  return workspaceOf(id)?.status === 'live';
}

/** El espacio que contiene una pestaña (la paleta y los enlaces profundos antiguos la usan). */
export function workspaceForTab(tab: Tab): Workspace | undefined {
  return WORKSPACES.find((w) => w.tabs.includes(tab));
}
