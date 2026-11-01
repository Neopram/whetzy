import { createContext, useContext, useEffect } from 'react';
import type { Dispatch } from 'react';
import type { DeskAction } from './deskState';
import type { WorkspaceId } from './registry';

/** Lo que cualquier contenido de una ventana puede hacer con el escritorio. */
export interface DeskApi {
  dispatch: Dispatch<DeskAction>;
  /** Cierra pidiendo confirmación si la ventana tiene cambios sin guardar. */
  requestClose: (id: WorkspaceId) => void;
  openPalette: () => void;
}

export const DeskContext = createContext<DeskApi | null>(null);

export function useDesk(): DeskApi {
  const api = useContext(DeskContext);
  if (!api) throw new Error('useDesk fuera del Command Center');
  return api;
}

/** A qué ventana pertenece el contenido que se está pintando. */
export const WindowIdContext = createContext<WorkspaceId | null>(null);

/**
 * El contenido de una ventana avisa de que tiene cambios sin guardar. El dock
 * pinta el punto y cerrar la ventana (o la pestaña del navegador) pide confirmar.
 * Al desmontar se limpia: una ventana que ya no existe no puede estar sucia.
 */
export function useWindowDirty(dirty: boolean): void {
  const id = useContext(WindowIdContext);
  const api = useContext(DeskContext);
  useEffect(() => {
    if (!id || !api) return;
    api.dispatch({ type: 'setDirty', id, dirty });
    return () => api.dispatch({ type: 'setDirty', id, dirty: false });
  }, [id, api, dirty]);
}
