/**
 * 47.5 (ADR-72): las opciones de respuesta van en relieve en las cinco hojas
 * que las tienen (Quiz, Duelo, examen, prueba de nivel y onboarding) y su canto
 * toma el color del estado. Si una vuelve a ser plana, el lenguaje deja de ser
 * uno solo.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (p: string) => readFileSync(join(__dirname, '..', p), 'utf8');
const optionBlock = (css: string) => css.match(/\n\.option \{\n([\s\S]*?)\n\}/)?.[1] ?? '';

const MODULES = [
  'pages/QuizScreen.module.css',
  'pages/DuelScreen.module.css',
  'pages/PlacementScreen.module.css',
  'components/exam/ExamSitting.module.css',
];

/**
 * Los colores del canto que cada hoja debe tener. El verificador §7 de 47.5 cazó
 * que el Duelo solo teñía la seleccionada: la buena quedaba sin canto verde y la
 * fallada no tenía estado; la guarda aceptaba cualquier regla. El examen no
 * corrige durante la sesión (se corrige al entregar), así que solo hay azul.
 */
const EDGES: Record<string, string[]> = {
  'pages/QuizScreen.module.css': ['blue', 'green', 'red'],
  'pages/DuelScreen.module.css': ['blue', 'green', 'red'],
  'pages/PlacementScreen.module.css': ['green', 'red'],
  'components/exam/ExamSitting.module.css': ['blue'],
};

describe('opciones en relieve (47.5)', () => {
  it.each(MODULES)('%s: .option compone pressable y tiñe el canto por estado', (file) => {
    const css = src(file);
    expect(optionBlock(css)).toMatch(/composes: pressable from '[^']*Pressable\.module\.css'/);
    const edges = [...css.matchAll(/\.option\.\w+ \{ --pressable-edge: color-mix\(in srgb, var\(--le-(\w+)\) 55%/g)].map((m) => m[1]);
    expect(edges.sort()).toEqual([...EDGES[file]].sort());
  });

  it('Duelo: tras contestar, la fallada lleva su clase de error', () => {
    const tsx = src('pages/DuelScreen.tsx');
    expect(tsx).toMatch(/styles\.optionWrong/);
    expect(src('pages/DuelScreen.module.css')).toMatch(/\n\.optionWrong \{[^}]*--le-red/);
  });

  it('onboarding (CSS global): la misma regla, copiada', () => {
    const css = src('styles/onboarding.css');
    expect(optionBlock(css)).toMatch(/box-shadow: 0 var\(--le-depth\) 0 var\(--pressable-edge/);
    expect(css).toMatch(/\.option:active:not\(:disabled\) \{[\s\S]*?--le-depth-pressed/);
  });
});
