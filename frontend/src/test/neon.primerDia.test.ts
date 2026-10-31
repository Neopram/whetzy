/**
 * 53.4 (ADR-86): el primer día en neón. Fija lo que esta oleada decide y no
 * vigila otra guarda:
 * - el onboarding va en una tarjeta con la línea neón (sus baldosas son de
 *   QuestionCard, que vigila `components.questionCard`);
 * - la prueba de nivel: la tarjeta de la pregunta y las opciones con la línea
 *   neón, y la letra en un círculo con ella, como el quiz de la lámina maestra;
 * - Hoy lleva la pieza 3D junto al título y el calendario en «Hoy toca».
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('53.4: onboarding', () => {
  it('la tarjeta lleva la línea neón y su halo', () => {
    const r = regla(css('pages/OnboardingScreen.module.css'), '.card');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toContain('var(--le-neon-glow)');
  });

  it('cada paso es una QuestionCard y ya no hay hoja global', () => {
    const tsx = src('pages/OnboardingScreen.tsx');
    expect(tsx.match(/<QuestionCard\b/g)?.length).toBe(5);
    expect(tsx).not.toMatch(/import '\.\.\/styles\//);
  });
});

describe('53.4: prueba de nivel', () => {
  const p = css('pages/PlacementScreen.module.css');

  it('la pregunta va en la tarjeta neón', () => {
    const r = regla(p, '.questionCard');
    expect(r).toContain('border: 1px solid var(--le-neon-line);');
    expect(r).toContain('background: var(--le-card-bg);');
  });

  it('las opciones llevan la línea neón y la letra en su círculo', () => {
    expect(regla(p, '.option')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(p, '.optLetter')).toContain('border: 1px solid var(--le-neon-line);');
  });
});

describe('53.4: Hoy', () => {
  it('la pieza 3D junto al título y el calendario en «Hoy toca»', () => {
    const tsx = src('pages/HomeScreen.tsx');
    expect(tsx).toMatch(/<DecorPiece name="bloque_cubos"[^>]*className=\{styles\.decor\}/);
    expect(tsx).toMatch(/className=\{styles\.nextLabel\}><StateIcon name="calendario"/);
    // 53.18 (lámina 00): la pieza va superpuesta a la derecha (absoluta), no en su propia columna.
    expect(regla(css('pages/HomeScreen.module.css'), '.head > .decor')).toContain('position: absolute;');
  });
});
