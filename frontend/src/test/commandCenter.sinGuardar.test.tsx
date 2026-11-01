/**
 * Cambios sin guardar en una ventana (spec §4: «Cerrar solicita confirmación solo
 * si hay cambios sin guardar»). Ninguna ventana actual edita nada, así que aquí el
 * cuerpo de la ventana se sustituye por uno que marca `useWindowDirty`: es lo que
 * hará el editor del Content Studio.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { AdminScreen } from '../pages/AdminScreen';

vi.mock('../components/admin/AdminTabs', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../components/admin/AdminTabs')>();
  const { createElement, useState } = await import('react');
  const { useWindowDirty } = await import('../components/command/deskContext');
  const Editor = () => {
    const [dirty, setDirty] = useState(false);
    useWindowDirty(dirty);
    return createElement('button', { type: 'button', onClick: () => setDirty((d) => !d) }, 'tocar el borrador');
  };
  return { ...actual, WorkspaceBody: Editor };
});

const title = (id: string) => i18n.t(`command.ws.${id}.title`);
const card = (id: string) => document.querySelector<HTMLButtonElement>(`button[aria-describedby="cc-ws-${id}-desc"]`)!;
const closeBtn = () => screen.getByRole('button', { name: i18n.t('command.window.close', { name: title('content') }) });

beforeEach(async () => {
  await i18n.changeLanguage('es');
  window.sessionStorage.clear();
  vi.stubGlobal('fetch', vi.fn(async () => new Response('{}', { status: 404, headers: { 'Content-Type': 'application/json' } })));
  render(<AdminScreen />);
  fireEvent.click(card('content'));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
});

describe('cambios sin guardar', () => {
  it('el punto sale en la ventana y en el dock, y se va al volver a estar limpia', () => {
    const dock = () => within(screen.getByRole('navigation', { name: i18n.t('command.dock.label') }));
    expect(dock().queryByRole('img', { name: i18n.t('command.window.dirty') })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    expect(dock().getByRole('img', { name: i18n.t('command.window.dirty') })).toBeInTheDocument();
    expect(screen.getAllByRole('img', { name: i18n.t('command.window.dirty') })).toHaveLength(2);
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    expect(screen.queryAllByRole('img', { name: i18n.t('command.window.dirty') })).toHaveLength(0);
  });

  it('cerrarla pide confirmar; «Seguir editando» la conserva', async () => {
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    fireEvent.click(closeBtn());
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent(i18n.t('command.confirm.body', { name: title('content') }));
    fireEvent.click(within(dialog).getByRole('button', { name: i18n.t('command.confirm.keep') }));
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    expect(screen.getByRole('region', { name: title('content') })).toBeVisible();
  });

  it('«Cerrar sin guardar» la cierra y la suelta del dock', async () => {
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    fireEvent.click(closeBtn());
    fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: i18n.t('command.confirm.discard') }));
    await waitFor(() => expect([...document.querySelectorAll('section h2')].some((h) => h.textContent === title('content'))).toBe(false));
    expect(screen.queryByRole('img', { name: i18n.t('command.window.dirty') })).toBeNull();
  });

  it('cerrar la pestaña del navegador avisa solo si hay algo sin guardar', () => {
    const closeTab = () => {
      const e = new Event('beforeunload', { cancelable: true });
      window.dispatchEvent(e);
      return e.defaultPrevented;
    };
    expect(closeTab()).toBe(false);
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    expect(closeTab()).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: 'tocar el borrador' }));
    expect(closeTab()).toBe(false);
  });
});
