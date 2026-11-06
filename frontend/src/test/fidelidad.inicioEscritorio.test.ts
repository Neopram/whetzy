/**
 * 53.22 (panel 40 del dueño, 2026-10-31): Inicio a ancho de escritorio con la rejilla de tres
 * filas, distinto del móvil. Mismos datos y componentes; solo cambian la rejilla y que el progreso
 * por dominio venga abierto. Sin barra superior de escritorio (descartada por el dueño).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');

describe('53.22: Inicio de escritorio', () => {
  const home = css('pages/HomeScreen.module.css');
  const escritorio = home.slice(home.indexOf('@media (min-width: 64rem)'));

  it('la rejilla: «Tu preparación» y «Hoy toca» en la primera fila; estado y racha a todo el ancho', () => {
    expect(escritorio).toMatch(/\.screen \{[^}]*display: grid;[^}]*grid-template-columns: minmax\(0, 1\.5fr\) minmax\(0, 1fr\);/);
    expect(escritorio).toMatch(/\.state,\s*\.strip,[^{]*\{ grid-column: 1 \/ -1; \}/);
  });

  it('Inicio pide el ancho de escritorio; «Tu estado» abre por defecto a cualquier ancho (2026-11-02)', () => {
    const tsx = src('pages/HomeScreen.tsx');
    expect(tsx).toContain('const [stateOpen, setStateOpen] = useState(true);');
    expect(tsx).not.toContain("window.matchMedia('(min-width: 64rem)').matches");
    // El ancho es de Inicio, no del marco: tocar `.app-content` al entrar/salir causó CLS 0,23.
    expect(tsx).not.toContain('useWide');
    expect(css('styles/global.css')).not.toContain('data-wide');
    expect(escritorio).toMatch(/\.screen \{[^}]*width: min\(76rem, calc\(100vw - 4rem\)\);[^}]*margin-inline:/);
  });

  it('los dominios, en cuadrícula de tarjetas', () => {
    const g = css('components/home/GroupSummary.module.css');
    expect(g).toMatch(/@media \(min-width: 64rem\) \{\s*\.list \{ grid-template-columns: repeat\(auto-fit, minmax\(14rem, 1fr\)\); \}/);
  });

  it('no hay barra superior de escritorio', () => {
    expect(css('components/layout/TopBar.module.css')).not.toMatch(/min-width: 64rem/);
  });
});
