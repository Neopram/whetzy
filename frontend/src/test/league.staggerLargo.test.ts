/**
 * 47.6: las filas de la Liga entraban con 0,055 s fijos entre una y otra. Una
 * liga no tiene tope de miembros (todos los de un nivel y una semana), así que
 * con 260 la última aparecía a los 14,4 s: el nivel 2 de cc0d1de esperó 15 s a
 * que acabaran (capturas-47, axe de la Liga) y no acabaron. Las listas largas
 * recortan el total con `staggerFor` (Stagger.tsx), como el catálogo.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { staggerFor } from '../components/common/Stagger';
import { DUR } from '../lib/motion';

describe('Liga: escalonado acotado aunque la liga sea enorme', () => {
  it('staggerFor recorta el total a DUR.response', () => {
    for (const n of [3, 30, 260, 1000]) expect(staggerFor(n) * n).toBeLessThanOrEqual(DUR.response + 1e-9);
  });

  it('las filas de la Liga usan staggerFor con su número de filas', () => {
    const src = readFileSync(join(__dirname, '..', 'pages/LeagueScreen.tsx'), 'utf8');
    expect(src).toMatch(/staggerChildren: staggerFor\(rest\.length\)/);
  });
});
