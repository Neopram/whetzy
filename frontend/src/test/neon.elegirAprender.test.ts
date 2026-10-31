/**
 * 53.5 (ADR-86, láminas 1 y 2): elegir y aprender en neón. Fija lo que esta
 * oleada decide y no vigila otra guarda:
 * - catálogo de rutas: los filtros, los campos y las pestañas del detalle son
 *   píldoras con la elegida en cian; cada ruta, una tarjeta neón con su flecha;
 * - camino: el detalle de la habilidad es la tarjeta destacada de la lámina 3;
 * - lección: el rótulo en píldora, el código con números de línea que no se
 *   copian y la salida en su tarjeta verde.
 * El camino en lista y el buscador los vigilan `progressMap.skills` y
 * `tracksScreen.buscador`.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=:()]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('53.5: rutas', () => {
  const t = css('pages/TracksScreen.module.css');

  it('el filtro elegido y la pestaña abierta son la píldora cian', () => {
    for (const sel of ['.filterActive', '.viewBtnActive']) {
      expect(regla(t, sel), sel).toContain('background: var(--le-cta-bg);');
      expect(regla(t, sel), sel).toContain('color: var(--le-text-inverse);');
    }
    expect(regla(t, '.viewBtn')).toContain('border-radius: var(--le-radius-full);');
  });

  it('cada ruta y «¿Ya sabes algo de esto?» llevan la línea neón y su halo', () => {
    for (const sel of ['.trackItem', '.placement']) {
      expect(regla(t, sel), sel).toContain('border: 1px solid var(--le-neon-line);');
      expect(regla(t, sel), sel).toContain('var(--le-neon-glow)');
    }
    expect(src('pages/TracksScreen.tsx')).toMatch(/className=\{styles\.trackChev\} aria-hidden="true">›</);
  });
});

describe('53.5: camino', () => {
  it('el detalle de la habilidad es la tarjeta destacada', () => {
    const r = regla(css('components/tracks/ProgressMap.module.css'), '.detail');
    expect(r).toContain('border: 1px solid var(--le-neon-line-strong);');
    expect(r).toContain('var(--le-neon-glow-strong)');
  });
});

describe('53.5: lección', () => {
  const l = css('pages/LessonScreen.module.css');

  it('el rótulo es una píldora con la línea neón', () => {
    const r = regla(l, '.eyebrow');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toContain('border-radius: var(--le-radius-full);');
  });

  it('números de línea por CSS, que no se seleccionan ni se copian', () => {
    expect(regla(l, '.code')).toContain('counter-reset: line;');
    const r = regla(l, '.line::before');
    expect(r).toContain('content: counter(line);');
    expect(r).toContain('user-select: none;');
  });

  it('la salida, en su tarjeta verde con el borde entero', () => {
    const r = regla(l, '.output');
    expect(r).toContain('border: 1px solid var(--le-green);');
    expect(r).toContain('background: var(--le-green-light);');
  });
});
