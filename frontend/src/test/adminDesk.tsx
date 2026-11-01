import { fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { AdminScreen } from '../pages/AdminScreen';
import type { Tab } from '../components/admin/AdminTabs';
import { workspaceForTab } from '../components/command/registry';

const cardOf = (id: string) => document.querySelector<HTMLButtonElement>(`button[aria-describedby="cc-ws-${id}-desc"]`);

/**
 * Los tests del panel del dueño pasan por el escritorio como lo hace una persona:
 * si el módulo ya tiene ventana, se vuelve a ella desde el dock; si no, se vuelve
 * a «Módulos» y se abre su tarjeta. Luego, si el espacio tiene varias pestañas,
 * se elige la que toca.
 */
export function openAdminTab(tab: Tab): void {
  const ws = workspaceForTab(tab);
  if (!ws) throw new Error(`la pestaña ${tab} no está en ningún espacio`);
  const name = i18n.t(`command.ws.${ws.id}.title`);
  const dock = within(screen.getByRole('navigation', { name: i18n.t('command.dock.label') }));

  let entry = cardOf(ws.id) ?? dock.queryByRole('button', { name });
  if (!entry) {
    fireEvent.click(dock.getByRole('button', { name: i18n.t('command.dock.home') }));
    entry = cardOf(ws.id);
  }
  fireEvent.click(entry!);
  if (ws.tabs.length > 1) {
    fireEvent.click(screen.getByRole('tab', { name: i18n.t(`producto:adminPanel.tabs.${tab}`) }));
  }
}

/** Monta el Command Center con `first` ya abierto (por defecto «Resumen», lo que era la pestaña inicial). */
export function renderAdmin(first: Tab = 'summary') {
  // El escritorio recuerda sus ventanas entre recargas (sessionStorage): un test no debe heredar las del anterior.
  window.sessionStorage.clear();
  const view = render(<AdminScreen />);
  openAdminTab(first);
  return view;
}
