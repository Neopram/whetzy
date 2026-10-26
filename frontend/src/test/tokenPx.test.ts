/**
 * ADR-79: las APIs que piden px numéricos (Monaco) leen el tamaño del token,
 * no de un literal. `tokenPx` resuelve `rem` contra la fuente de la raíz.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { tokenPx } from '../lib/tokenPx';

const root = document.documentElement;

afterEach(() => {
  root.style.removeProperty('--le-fs-sm');
  root.style.removeProperty('font-size');
});

describe('tokenPx (ADR-79)', () => {
  it('convierte un token en rem a px con la raíz a 16 px', () => {
    root.style.setProperty('--le-fs-sm', '0.8125rem');
    root.style.setProperty('font-size', '16px');
    expect(tokenPx('--le-fs-sm')).toBe(13);
  });

  it('sigue la fuente de la raíz si el usuario la cambia', () => {
    root.style.setProperty('--le-fs-sm', '0.8125rem');
    root.style.setProperty('font-size', '20px');
    expect(tokenPx('--le-fs-sm')).toBe(16.25);
  });

  it('un token en px se devuelve tal cual', () => {
    root.style.setProperty('--le-fs-sm', '13px');
    expect(tokenPx('--le-fs-sm')).toBe(13);
  });

  it('sin el token definido falla en voz alta en vez de inventar un tamaño', () => {
    expect(() => tokenPx('--le-fs-sm')).toThrow(/--le-fs-sm/);
  });
});
