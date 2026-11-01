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

  it('la portada no publica cifras del banco ni de las rutas (ADR-98)', () => {
    const tsx = src('pages/LandingScreen.tsx');
    expect(tsx).not.toMatch(/CATALOG_(QUESTIONS|TRACKS)/);
    expect(tsx).not.toContain('heroStats');
    expect(src('lib/structuredData.ts')).not.toMatch(/CATALOG_(QUESTIONS|TRACKS)/);
    expect(css).not.toContain('heroStats');
    for (const lng of ['es', 'en']) {
      const l = comun(lng).landing;
      expect(l.badge).not.toMatch(/\{\{|\d/);
      const conPerks = Object.values(l).filter((v): v is { perks: string[] } => Array.isArray((v as { perks?: unknown })?.perks));
      expect(conPerks.length).toBeGreaterThanOrEqual(3);
      for (const plan of conPerks) {
        for (const perk of plan.perks) expect(perk).not.toMatch(/\{\{(tracks|questions)\}\}/);
      }
    }
  });
});
