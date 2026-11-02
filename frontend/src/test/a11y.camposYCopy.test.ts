/**
 * Auditoría 2026-11 (H8–H10). Guardas de fuente: sin renderizar QuizScreen entero.
 *  - H9: ningún <input> de QuizScreen sin nombre accesible (`aria-label` o `id` con su <label>).
 *  - H10: el buscador del glosario no apaga el anillo de foco global.
 *  - H8: el plan Gratis no promete «sin límite»: los cupos Free dependen de un flag (FREE_DAILY_QUOTA_ENABLED).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';

const SRC = join(__dirname, '..');
const read = (p: string) => readFileSync(join(SRC, p), 'utf-8');

describe('H9: campos con nombre accesible', () => {
  it('cada <input> de QuizScreen lleva aria-label o id con su <label>', () => {
    const src = read('pages/QuizScreen.tsx');
    const inputs = [...src.matchAll(/<input\b[\s\S]*?\/>/g)].map((m) => m[0]);
    expect(inputs.length).toBeGreaterThan(0);
    const sinNombre = inputs.filter((i) => !/aria-label=|aria-labelledby=/.test(i) && !/\bid=/.test(i));
    expect(sinNombre).toEqual([]);
  });
});

describe('H10: foco visible en el buscador de términos', () => {
  it('.search no usa outline: none', () => {
    const css = read('pages/TracksScreen.module.css');
    const reglas = [...css.matchAll(/\.search:focus[^{]*\{[^}]*\}/g)].map((m) => m[0]);
    expect(reglas.length).toBeGreaterThan(0);
    expect(reglas.filter((r) => /outline:\s*(none|0)\b/.test(r))).toEqual([]);
  });
});

describe('H8: el plan Gratis no promete «sin límite»', () => {
  it.each([['es', es], ['en', en]] as const)('%s', (_l, json) => {
    const free = JSON.stringify(json);
    const m = free.match(/"planFree":\{[\s\S]*?"perks":\[([\s\S]*?)\]/);
    expect(m).not.toBeNull();
    expect(m![1]).not.toMatch(/sin l[ií]mite|unlimited|ilimitad|no limit/i);
  });
});
