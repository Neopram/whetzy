/**
 * Pulido de la landing pedido por el dueño (2026-11-01). Fija lo que ninguna otra
 * guarda vigila:
 * - el titular es «No estudies a ciegas. Descubre si estás preparado.» / «Don't study
 *   blindly. Find out if you're ready.» (la segunda frase es la que se resalta, 53.3);
 * - el hero lleva UNA sola pieza de arte, no dos dispersas;
 * - la bandera de idioma activa se ilumina (halo) y no lleva cuadro propio.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const comun = (lng: string) => JSON.parse(src(`i18n/${lng}/common.json`));
const css = src('pages/LandingScreen.module.css').replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (sel: string) =>
  css.match(new RegExp(`\\n${sel.replace(/[.[\]'=]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('landing: titular, arte único y bandera iluminada', () => {
  it('el titular, en los dos idiomas', () => {
    expect(comun('es').landing.heroTitle).toBe('No estudies a ciegas. Descubre si estás preparado.');
    expect(comun('en').landing.heroTitle).toBe("Don't study blindly. Find out if you're ready.");
  });

  it('el hero lleva una sola pieza de arte', () => {
    const tsx = src('pages/LandingScreen.tsx');
    const bloque = tsx.match(/className=\{styles\.heroArt\}[^>]*>([\s\S]*?)<\/div>/)?.[1] ?? '';
    expect((bloque.match(/<DecorPiece/g) ?? []).length).toBe(1);
    expect(css).not.toContain('heroArtCloud');
  });

  it('la bandera activa se ilumina y no lleva cuadro propio', () => {
    expect(regla('.langBtn.active')).not.toMatch(/box-shadow|background:\s*var\(--le-s3\)/);
    expect(regla('.langBtn.active svg')).toMatch(/drop-shadow/);
    expect(regla('.langBtn svg')).toMatch(/opacity:\s*0\.5/);
  });
});
