/**
 * 52.3.0 (ADR-82): el marco común de la app en la dirección 52.0. La barra
 * superior es la única pieza de cristal (y pasa por los tokens, que llevan su
 * puerta); la barra inferior es sólida; ni ellas ni Card llevan borde.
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
  it('la barra superior es de cristal por los tokens, sin borde', () => {
    const r = regla(css('layout/TopBar.module.css'), '.topbar');
    expect(r).toContain('background: var(--le-glass-bg);');
    expect(r).toContain('backdrop-filter: var(--le-glass-filter);');
    expect(r).not.toMatch(/border(-bottom)?:/);
  });

  it('la barra inferior es sólida (s1), sin borde ni cristal', () => {
    const r = regla(css('layout/BottomNav.module.css'), '.nav');
    expect(r).toContain('background: var(--le-s1);');
    expect(r).not.toMatch(/border(-top)?:|backdrop-filter|glass/);
  });

  it('Card tiene el aspecto de Surface: s1, sin borde, con el brillo superior', () => {
    const r = regla(css('common/Card.module.css'), '.card');
    expect(r).toContain('background: var(--le-s1);');
    expect(r).toContain('border: 0;');
    expect(r).toContain('box-shadow: var(--le-shadow-inset);');
  });
});
