/**
 * 47.3 (ADR-72): el tema tiene una tercera elección, «Sistema», que sigue al
 * modo del aparato. Es opt-in: sin nada elegido sigue siendo oscuro (0.6,
 * `theme.test.ts`). Lo guardado es la preferencia («system»); lo pintado, el
 * tema que resulta.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { getStoredTheme, getThemePreference, setThemePreference } from '../theme';

function systemPrefers(light: boolean) {
  vi.stubGlobal('matchMedia', (q: string) => ({
    matches: q.includes('light') ? light : !light,
    media: q, addEventListener: () => {}, removeEventListener: () => {},
  }));
}

beforeEach(() => {
  localStorage.clear();
  document.documentElement.removeAttribute('data-theme');
});
afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe('tema «Sistema» (47.3)', () => {
  it('sin nada guardado, la preferencia es oscuro', () => {
    expect(getThemePreference()).toBe('dark');
  });

  it('«system» guarda la preferencia y pinta el tema del aparato', () => {
    systemPrefers(true);
    setThemePreference('system');
    expect(localStorage.getItem('whetzy_theme')).toBe('system');
    expect(getThemePreference()).toBe('system');
    expect(getStoredTheme()).toBe('light');
    expect(document.documentElement.getAttribute('data-theme')).toBe('light');
  });

  it('con el aparato en oscuro, «system» pinta oscuro', () => {
    systemPrefers(false);
    setThemePreference('system');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });

  it('elegir claro u oscuro a mano deja de seguir al aparato', () => {
    systemPrefers(true);
    setThemePreference('dark');
    expect(getThemePreference()).toBe('dark');
    expect(document.documentElement.getAttribute('data-theme')).toBe('dark');
  });
});
