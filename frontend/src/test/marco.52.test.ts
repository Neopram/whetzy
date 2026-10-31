/**
 * 52.3.0 (ADR-82): el marco común de la app. 53.1 (ADR-86 #3 sustituye a ADR-82 #4):
 * con el acabado neón, las dos barras son de cristal por los tokens (que llevan su
 * puerta) y llevan la línea neón; Card lleva la línea neón y su halo, también por
 * tokens. Nada de colores ni halos escritos a mano aquí.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const css = (f: string) =>
  readFileSync(join(__dirname, '../components', f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) => {
  const m = c.match(new RegExp(`(^|\\n)${sel.replace('.', '\\.')}\\s*{([^}]*)}`));
  if (!m) throw new Error(`no está ${sel}`);
  return m[2];
};

describe('52.3.0: el marco común', () => {
  it('la barra superior es de cristal por los tokens, con la línea neón debajo', () => {
    const r = regla(css('layout/TopBar.module.css'), '.topbar');
    expect(r).toContain('background: var(--le-glass-bg);');
    expect(r).toContain('backdrop-filter: var(--le-glass-filter);');
    expect(r).toContain('border-bottom: 1px solid var(--le-neon-line);');
  });

  it('la barra inferior flota: cristal por los tokens, línea neón y su halo', () => {
    const r = regla(css('layout/BottomNav.module.css'), '.nav');
    expect(r).toContain('background: var(--le-glass-bg);');
    expect(r).toContain('backdrop-filter: var(--le-glass-filter);');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toMatch(/box-shadow:[^;]*var\(--le-neon-glow\)/);
    expect(r).toContain('border-radius: var(--le-radius-xl);');
  });

  it('la pestaña activa es la píldora cian con su halo', () => {
    const r = regla(css('layout/BottomNav.module.css'), '.item.active');
    expect(r).toContain('background: var(--le-cta-bg);');
    expect(r).toContain('color: var(--le-text-inverse);');
    expect(r).toContain('box-shadow: var(--le-cta-glow);');
  });

  it('Card lleva la línea neón, el brillo superior y el halo, todo por tokens', () => {
    const r = regla(css('common/Card.module.css'), '.card');
    expect(r).toContain('background: var(--le-card-bg);');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toContain('box-shadow: var(--le-shadow-inset), var(--le-neon-glow);');
  });
});
