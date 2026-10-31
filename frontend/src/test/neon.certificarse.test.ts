/**
 * 53.8 (ADR-86, lámina 3): certificarse en neón. Fija lo que esta oleada
 * decide y no vigila otra guarda:
 * - examen en curso: la barra del reloj se pega bajo la barra superior (con
 *   `top: 0` quedaba debajo, el mismo fallo que el quiz en 53.6), con el reloj
 *   de estados; opción con la línea neón y la letra en un círculo; la elegida,
 *   cian con halo; la cuadrícula, con la línea neón;
 * - confirmar la entrega: tarjeta destacada con el icono de entregar;
 * - intro y resultado: el certificador y cada dominio en tarjetas neón; la
 *   barra del dominio en cian;
 * - Preparación, Hoy por dominios y el resumen de Checkout, con la línea neón.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=:()>,]/g, (m) => `\\${m}`)}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('53.8: examen en curso', () => {
  const e = css('components/exam/ExamSitting.module.css');
  const tsx = src('components/exam/ExamSitting.tsx');

  // 53.18 (lámina 03): la barra del examen es la única (`data-own-bar`) y va arriba.
  it('la barra del reloj, arriba y en cristal, con el icono del reloj', () => {
    const r = regla(e, '.bar');
    expect(r).toContain('top: env(safe-area-inset-top, 0px);');
    expect(r).toContain('backdrop-filter: var(--le-glass-filter);');
    expect(tsx).toMatch(/<StateIcon name="reloj"/);
  });

  it('opción neón con la letra en un círculo; la elegida, cian con halo', () => {
    expect(regla(e, '.option')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(e, '.letter')).toContain('border-radius: var(--le-radius-full);');
    expect(regla(e, '.optionSelected')).toContain('var(--le-neon-glow-strong)');
    expect(regla(e, '.cell')).toContain('border: 1px solid var(--le-neon-line);');
  });

  it('confirmar la entrega: tarjeta destacada con el icono de entregar', () => {
    expect(regla(e, '.confirm')).toContain('var(--le-neon-glow-strong)');
    expect(tsx).toMatch(/<StateIcon name="entregado"/);
  });
});

describe('53.8: intro, resultado, preparación, Hoy y checkout', () => {
  it('certificador y dominios en tarjetas neón; la barra, cian', () => {
    const m = css('pages/MockExamScreen.module.css');
    // 53.18 (lámina 03): cada examen es una `.examCard` neón; la fuerte, la del simulacro.
    expect(regla(m, '.examCard')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(m, ".examCard[data-focus='brand']")).toContain('border-color: var(--le-neon-line-strong);');
    expect(regla(m, '.domain')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(m, '.barFill')).toContain('background: var(--le-brand);');
  });

  it('Preparación, Hoy por dominios y el resumen de Checkout, con la línea neón', () => {
    expect(regla(css('pages/ReadinessScreen.module.css'), '.domain')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(css('components/home/GroupSummary.module.css'), '.row')).toContain('border: 1px solid var(--le-neon-line);');
    // 53.18 (lenguaje neón): el resumen de Checkout es la pieza de foco, con la línea fuerte.
    expect(regla(css('pages/CheckoutScreen.module.css'), '.summary')).toContain('border: 1px solid var(--le-neon-line-strong);');
  });

  it('la chapa «listo» de Preparación sobre s2: sobre s3 daba 4,38:1 en claro (axe)', () => {
    expect(regla(css('pages/ReadinessScreen.module.css'), '.badgeReady')).toContain('background: var(--le-s2);');
  });
});
