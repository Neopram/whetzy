/**
 * 47.7 (ADR-72): el resto de pantallas con el mismo canto en relieve.
 * - Marketplace: cada tarjeta de curso lleva canto (no se pulsa entera: quieta).
 * - Auth: la pestaña activa lleva canto, sin transform (touchTargets midió mal
 *   un tamaño a mitad de transform el 2026-10-21).
 * Checkout no cambia: su elección ya «sube» (46.15 E, checkout.eleccion).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const css = (p: string) => readFileSync(join(__dirname, '..', p), 'utf8');
const rule = (src: string, sel: string) =>
  src.match(new RegExp(`\\n${sel.replace('.', '\\.')} \\{\\n([\\s\\S]*?)\\n\\}`))?.[1] ?? '';

describe('relieve en el resto (47.7)', () => {
  it('Marketplace: la tarjeta lleva canto con --le-depth', () => {
    expect(rule(css('pages/MarketplaceScreen.module.css'), '.mktCard')).toMatch(/box-shadow: 0 var\(--le-depth\) 0 /);
  });

  it('Auth: la pestaña activa lleva canto y ningún transform', () => {
    const active = rule(css('pages/AuthScreen.module.css'), '.tabActive');
    expect(active).toMatch(/box-shadow: 0 var\(--le-depth-pressed\) 0 /);
    expect(active).not.toMatch(/transform|translate/);
  });
});
