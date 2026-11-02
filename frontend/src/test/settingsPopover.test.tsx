/**
 * 47.3 (ADR-72 #3): los ajustes se abren desde un engranaje de la barra
 * superior, a cualquier ancho (el prototipo de Qwen los escondía en móvil).
 * Tema (sistema/oscuro/claro), idioma, dial de efectos 0–4, sonido y
 * vibración. Escape o un clic fuera lo cierran y el foco vuelve al engranaje.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { SettingsPopover } from '../components/layout/SettingsPopover';
import { useAppStore } from '../stores/useAppStore';
import * as fx from '../lib/feedbackFx';
import { DEFAULT_FX_LEVEL } from '../lib/fxLevel';
import { DEFAULT_THEME_PREFERENCE } from '../theme';

afterEach(() => { cleanup(); localStorage.clear(); });
function mockReducedMotion(on: boolean) {
  window.matchMedia = ((q: string) => ({
    matches: on && q.includes('prefers-reduced-motion'),
    media: q, onchange: null,
    addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
}
const originalMatchMedia = window.matchMedia;
const originalVibrate = Object.getOwnPropertyDescriptor(navigator, 'vibrate');
function setVibrate(supported: boolean) {
  Object.defineProperty(navigator, 'vibrate', { value: supported ? () => true : undefined, configurable: true });
}

afterEach(() => {
  window.matchMedia = originalMatchMedia;
  if (originalVibrate) Object.defineProperty(navigator, 'vibrate', originalVibrate);
  else delete (navigator as unknown as Record<string, unknown>).vibrate;
});
beforeEach(async () => {
  await i18n.changeLanguage('es');
  setVibrate(true);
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

  it('cuatro secciones con título, en orden', () => {
    render(<SettingsPopover />);
    open();
    const titles = screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent);
    expect(titles).toEqual(['Apariencia', 'Experiencia visual', 'Sonido y vibración', 'Información']);
    expect(within(screen.getByRole('region', { name: 'Apariencia' })).getByRole('group', { name: 'Idioma' })).toBeInTheDocument();
    expect(within(screen.getByRole('region', { name: 'Experiencia visual' })).getByRole('group', { name: 'Efectos' })).toBeInTheDocument();
  });

  it('describe el nivel de efectos actual y cambia con él', () => {
    render(<SettingsPopover />);
    open();
    expect(screen.getByText(/Pulsos y chispas en los logros/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '0 · Nada' }));
    expect(screen.getByText('Nada se mueve.')).toBeInTheDocument();
  });

  it('sin «reducir movimiento» no hay aviso', () => {
    mockReducedMotion(false);
    render(<SettingsPopover />);
    open();
    expect(screen.queryByText(/pide menos movimiento/)).toBeNull();
  });

  it('con «reducir movimiento» avisa del tope en 1 y la descripción no promete más', () => {
    mockReducedMotion(true);
    render(<SettingsPopover />);
    open();
    expect(screen.getByText('Tu dispositivo pide menos movimiento: los efectos se limitan al nivel 1.')).toBeVisible();
    expect(screen.queryByText(/chispas/i)).toBeNull();
    expect(screen.getByText('Solo cambian los colores, sin movimiento.')).toBeInTheDocument();
  });

  it('la vibración se muestra solo si el aparato la soporta', () => {
    setVibrate(false);
    const { unmount } = render(<SettingsPopover />);
    open();
    expect(screen.getByRole('switch', { name: 'Sonidos' })).toBeInTheDocument();
    expect(screen.queryByRole('switch', { name: 'Vibración' })).toBeNull();
    unmount();
    setVibrate(true);
    render(<SettingsPopover />);
    open();
    expect(screen.getByRole('switch', { name: 'Vibración' })).toBeInTheDocument();
  });

  it('Información: solo enlaces a rutas reales y sin versión inventada', () => {
    render(<SettingsPopover />);
    open();
    const info = screen.getByRole('region', { name: 'Información' });
    const hrefs = within(info).getAllByRole('link').map((a) => a.getAttribute('href'));
    expect(hrefs).toEqual(['/landing#faq', '/privacy', '/terms']);
    expect(info.textContent).not.toMatch(/\bv?\d+\.\d+/);
  });

  it('Restaurar valores: pide confirmación en el panel y no cambia nada hasta confirmar', () => {
    const confirmSpy = vi.spyOn(window, 'confirm');
    useAppStore.setState({ fxLevel: 0, soundEnabled: false, hapticEnabled: false });
    render(<SettingsPopover />);
    open();
    fireEvent.click(screen.getByRole('button', { name: 'Claro' }));
    fireEvent.click(screen.getByRole('button', { name: 'Restaurar valores' }));
    expect(screen.getByRole('alertdialog')).toHaveTextContent('El idioma no cambia');
    expect(useAppStore.getState().fxLevel).toBe(0);
    fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
    expect(screen.queryByRole('alertdialog')).toBeNull();
    expect(useAppStore.getState().fxLevel).toBe(0);
    expect(confirmSpy).not.toHaveBeenCalled();
    confirmSpy.mockRestore();
  });

  it('Restaurar valores: confirmar vuelve a los valores por defecto reales, salvo el idioma', () => {
    useAppStore.setState((s) => ({ fxLevel: 0, soundEnabled: false, hapticEnabled: false, language: 'en', user: { ...s.user, language: 'en' } }));
    render(<SettingsPopover />);
    open();
    fireEvent.click(screen.getByRole('button', { name: 'Claro' }));
    fireEvent.click(screen.getByRole('button', { name: 'Restaurar valores' }));
    fireEvent.click(screen.getByRole('button', { name: 'Restaurar' }));
    const st = useAppStore.getState();
    expect(st.fxLevel).toBe(DEFAULT_FX_LEVEL);
    expect(st.soundEnabled).toBe(true);
    expect(st.hapticEnabled).toBe(true);
    expect(st.language).toBe('en');
    expect(document.documentElement.getAttribute('data-theme')).toBe(DEFAULT_THEME_PREFERENCE);
    expect(screen.getByRole('button', { name: 'Oscuro' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.queryByRole('alertdialog')).toBeNull();
  });
});
