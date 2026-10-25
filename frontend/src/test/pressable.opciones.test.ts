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

describe('opciones en relieve (47.5)', () => {
  it.each(MODULES)('%s: .option compone pressable y tiñe el canto por estado', (file) => {
    const css = src(file);
    expect(optionBlock(css)).toMatch(/composes: pressable from '[^']*Pressable\.module\.css'/);
    expect(css).toMatch(/\.option\.\w+ \{ --pressable-edge: color-mix\(/);
  });

  it('onboarding (CSS global): la misma regla, copiada', () => {
    const css = src('styles/onboarding.css');
    expect(optionBlock(css)).toMatch(/box-shadow: 0 var\(--le-depth\) 0 var\(--pressable-edge/);
    expect(css).toMatch(/\.option:active:not\(:disabled\) \{[\s\S]*?--le-depth-pressed/);
  });
});
