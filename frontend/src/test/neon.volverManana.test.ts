/**
 * 53.7 (ADR-86, maestra «Practicar» y lámina 1 «Hoy · misiones del día»):
 * volver mañana en neón. Fija lo que esta oleada decide y no vigila otra guarda:
 * - Practicar: cada modo, una tarjeta neón con el icono en su baldosa; la
 *   adaptativa (diana, como la maestra), con la línea y el halo fuertes.
 *   53.18 (lámina 00, ADR-88): el icono pasa del círculo a la baldosa de
 *   esquinas redondeadas que dibuja la lámina;
 * - misiones: fila neón con un icono por tipo en su círculo; la completada,
 *   en verde con el acierto; la barra, en cian;
 * - Hoy: la racha y las misiones, baldosas neón; la llama en su círculo.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (f: string) => readFileSync(join(__dirname, '..', f), 'utf8');
const css = (f: string) => src(f).replace(/\/\*[\s\S]*?\*\//g, '');
const regla = (c: string, sel: string) =>
  c.match(new RegExp(`\\n${sel.replace(/[.[\]'=:()>,]/g, (m) => `\\${m}`).replace(/\n/g, '\\n')}\\s*\\{([^}]*)\\}`))?.[1] ?? '';

describe('53.7: Practicar', () => {
  const p = css('pages/PracticeScreen.module.css');

  it('cada modo es una tarjeta neón; la adaptativa, con línea y halo fuertes', () => {
    expect(regla(p, '.mode')).toContain('border: 1px solid var(--le-neon-line);');
    const a = regla(p, ".mode[data-mode='adaptive']");
    expect(a).toContain('border-color: var(--le-neon-line-strong);');
    expect(a).toContain('var(--le-neon-glow-strong)');
  });

  it('el icono, en su baldosa (53.18, lámina 00); la adaptativa lleva la diana', () => {
    expect(regla(p, '.icon')).toContain('border-radius: var(--le-radius-card);');
    expect(src('pages/PracticeScreen.tsx')).toMatch(/id: 'adaptive',[\s\S]{0,80}icon: 'diana'/);
  });
});

describe('53.7: misiones', () => {
  const m = css('components/home/MissionList.module.css');
  const tsx = src('components/home/MissionList.tsx');

  it('fila neón; la completada, en verde', () => {
    expect(regla(m, '.mission')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(m, '.mission[data-done]')).toContain('border-color: var(--le-green);');
    expect(regla(m, '.icon')).toContain('border-radius: var(--le-radius-full);');
  });

  it('un icono por tipo; la completada, el acierto; la barra, cian', () => {
    expect(tsx).toMatch(/perfect_combo: 'rayo'/);
    expect(tsx).toMatch(/<StateIcon name="acierto"/);
    expect(tsx).toMatch(/m\.completed \? 'var\(--le-green\)' : 'var\(--le-brand\)'/);
  });
});

describe('53.7: Hoy', () => {
  it('racha y misiones, baldosas neón; la llama en su círculo', () => {
    const h = css('pages/HomeScreen.module.css');
    expect(regla(h, '.strip > .streakLine,\n.strip > .missionsToggle')).toContain('border: 1px solid var(--le-neon-line);');
    expect(regla(h, '.flame')).toContain('border-radius: var(--le-radius-full);');
  });
});
