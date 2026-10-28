/**
 * 52.6a (ADR-82, ADR-60): el anillo enseña cuentas, nunca el modelo. Cada
 * `<RingGauge …>` de la app se lee entero (puede ocupar varias líneas) y no
 * puede llevar nada que venga del modelo: `p_known`, `mastery`, una
 * probabilidad, una habilidad estimada. Lo que sí: respuestas, aciertos,
 * dominios con evidencia o pesos oficiales.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = join(__dirname, '..');
const DEL_MODELO = /p_known|mastery|probabilit|\bability|expected_p|predict|reliability|calibrat/i;

function tsx(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const full = join(dir, n);
    if (statSync(full).isDirectory()) return n === 'test' ? [] : tsx(full);
    return n.endsWith('.tsx') && !n.includes('.test.') ? [full] : [];
  });
}

/** Cada apertura `<RingGauge …>` hasta su `>` o `/>`, contando llaves. */
function usos(src: string): string[] {
  const out: string[] = [];
  let i = src.indexOf('<RingGauge');
  while (i >= 0) {
    let depth = 0;
    let j = i;
    for (; j < src.length; j++) {
      const c = src[j];
      if (c === '{') depth++;
      else if (c === '}') depth--;
      else if (c === '>' && depth === 0) break;
    }
    out.push(src.slice(i, j + 1));
    i = src.indexOf('<RingGauge', j);
  }
  return out;
}

describe('52.6a: RingGauge solo con cuentas', () => {
  const todos = tsx(SRC).flatMap((f) => usos(readFileSync(f, 'utf8')).map((u) => ({ f: relative(SRC, f), u })));

  it('existe al menos un uso (si no, esta guarda no vigila nada)', () => {
    expect(todos.length).toBeGreaterThan(0);
  });

  it('ningún uso recibe algo del modelo', () => {
    expect(todos.filter(({ u }) => DEL_MODELO.test(u)).map(({ f, u }) => `${f}: ${u}`)).toEqual([]);
  });

  it('cada uso dice en palabras lo que cuenta (label)', () => {
    expect(todos.filter(({ u }) => !/\blabel=/.test(u)).map(({ f }) => f)).toEqual([]);
  });
});
