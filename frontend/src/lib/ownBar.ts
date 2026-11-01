import { useEffect } from 'react';

/**
 * 53.18 (lámina 02, decisión del dueño): una pantalla con barra propia (el quiz con
 * pregunta, la lección) la pinta ella y la de la app se oculta. La marca es
 * `data-own-bar` en `<html>`: la leen `TopBar.module.css` (que se oculta) y
 * `global.css` (que quita el hueco de la barra). Al desmontarse, se quita.
 */
function useRootFlag(flag: 'ownBar', active: boolean) {
  useEffect(() => {
    if (!active) return;
    const root = document.documentElement;
    root.dataset[flag] = '';
    return () => { delete root.dataset[flag]; };
  }, [flag, active]);
}

export function useOwnBar(active: boolean) {
  useRootFlag('ownBar', active);
}
