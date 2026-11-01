/**
 * 47.3 (ADR-72 #3): los ajustes se abren desde un engranaje de la barra
 * superior, a cualquier ancho (el prototipo de Qwen los escondía en móvil).
 * Tema (sistema/oscuro/claro), idioma, dial de efectos 0–4, sonido y
 * vibración. Escape o un clic fuera lo cierran y el foco vuelve al engranaje.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { SettingsPopover } from '../components/layout/SettingsPopover';
import { useAppStore } from '../stores/useAppStore';
import * as fx from '../lib/feedbackFx';

afterEach(() => { cleanup(); localStorage.clear(); });
beforeEach(async () => {
  await i18n.changeLanguage('es');
  useAppStore.setState({ fxLevel: 3, soundEnabled: true, hapticEnabled: true, language: 'es' });
});

const open = () => fireEvent.click(screen.getByRole('button', { name: 'Ajustes' }));

describe('SettingsPopover', () => {
  it('cerrado por defecto; el engranaje dice si está abierto', () => {
    render(<SettingsPopover />);
    const gear = screen.getByRole('button', { name: 'Ajustes' });
    expect(gear).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByRole('group', { name: 'Tema' })).toBeNull();
    open();
    expect(gear).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('group', { name: 'Tema' })).toBeInTheDocument();
  });

  it('tema: tres opciones y la elegida marcada; cambiarla pinta el tema', () => {
    render(<SettingsPopover />);
    open();
    const group = screen.getByRole('group', { name: 'Tema' });
    for (const n of ['Sistema', 'Oscuro', 'Claro']) expect(group).toContainElement(screen.getByRole('button', { name: n }));
    fireEvent.click(screen.getByRole('button', { name: 'Claro' }));
    expect(screen.getByRole('button', { name: 'Claro' })).toHaveAttribute('aria-pressed', 'true');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
  });

  it('efectos: cinco niveles; elegir uno lo guarda', () => {
    render(<SettingsPopover />);
    open();
    const group = screen.getByRole('group', { name: 'Efectos' });
    expect(group.querySelectorAll('button')).toHaveLength(5);
    fireEvent.click(screen.getByRole('button', { name: '0 · Nada' }));
    expect(useAppStore.getState().fxLevel).toBe(0);
    expect(screen.getByRole('button', { name: '0 · Nada' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('sonido: interruptor que se oye al encenderlo', () => {
    const preview = vi.spyOn(fx, 'preview').mockReturnValue(true);
    useAppStore.setState({ soundEnabled: false });
    render(<SettingsPopover />);
    open();
    const sw = screen.getByRole('switch', { name: 'Sonidos' });
    expect(sw).toHaveAttribute('aria-checked', 'false');
    fireEvent.click(sw);
    expect(useAppStore.getState().soundEnabled).toBe(true);
    expect(preview).toHaveBeenCalledWith('sound');
    preview.mockRestore();
  });

  it('idioma: cambia a inglés', () => {
    render(<SettingsPopover />);
    open();
    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(useAppStore.getState().language).toBe('en');
  });

  it('idioma: marca el de la cuenta, que es el que manda en i18n (App.tsx), no el valor por defecto del store', () => {
    // Al entrar en otro dispositivo, hydrateFromApi pone user.language = 'en' y la
    // app se ve en inglés, pero `language` del store seguía en 'es' y el panel
    // marcaba ES (captura de 47.8, 2026-10-25).
    useAppStore.setState((s) => ({ language: 'es', user: { ...s.user, language: 'en' } }));
    render(<SettingsPopover />);
    open();
    expect(screen.getByRole('button', { name: 'EN' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: 'ES' })).toHaveAttribute('aria-pressed', 'false');
  });

  it('un clic fuera lo cierra; un clic dentro no (verificador §7 de 47.3)', () => {
    render(<><SettingsPopover /><p>fuera</p></>);
    open();
    fireEvent.pointerDown(screen.getByRole('group', { name: 'Tema' }));
    expect(screen.getByRole('group', { name: 'Tema' })).toBeInTheDocument();
    fireEvent.pointerDown(screen.getByText('fuera'));
    expect(screen.queryByRole('group', { name: 'Tema' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Ajustes' })).toHaveAttribute('aria-expanded', 'false');
  });

  it('cerrar sesión está en Ajustes, con la misma acción y el mismo texto que Perfil (auditoría del 31-10)', () => {
    // Antes solo existía en Perfil: desde cualquier otra pantalla no había forma de salir.
    const signOut = vi.fn();
    useAppStore.setState({ signOut });
    render(<SettingsPopover />);
    expect(screen.queryByRole('button', { name: 'Cerrar sesión' })).toBeNull();
    open();
    fireEvent.click(screen.getByRole('button', { name: 'Cerrar sesión' }));
    expect(signOut).toHaveBeenCalledTimes(1);
  });

  it('Escape cierra y devuelve el foco al engranaje', () => {
    render(<SettingsPopover />);
    open();
    fireEvent.keyDown(document, { key: 'Escape' });
    const gear = screen.getByRole('button', { name: 'Ajustes' });
    expect(gear).toHaveAttribute('aria-expanded', 'false');
    expect(document.activeElement).toBe(gear);
  });
});
