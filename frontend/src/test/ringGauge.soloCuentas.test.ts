/**
 * 52.6a (ADR-82, ADR-60): el anillo enseña cuentas, nunca el modelo. Cada
 * `<RingGauge …>` de la app se lee entero (puede ocupar varias líneas) y no
 * puede llevar nada que venga del modelo: `p_known`, `mastery`, una
 * probabilidad, una habilidad estimada. Lo que sí: respuestas, aciertos,
 * dominios con evidencia o pesos oficiales.
 *
 * Es un AVISO, no una prueba (cuatro §7 de 52.2, 2026-10-29): ve el nombre del
 * modelo y la aritmética de porcentaje dentro del anillo y en las `const`/`let`
 * de una línea del mismo fichero. NO ve un valor que llega por props, de otro
 * fichero, de una `function` o de un inicializador de varias líneas. Que la app
 * cumpla ADR-60 lo confirma la revisión; esta guarda caza el descuido barato.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = join(__dirname, '..');
const DEL_MODELO = /p_?known|mastery|probabilit|\bability|expected_p|predict|reliability|calibrat/i;

function tsx(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const full = join(dir, n);
    if (statSync(full).isDirectory()) return n === 'test' ? [] : tsx(full);
    return n.endsWith('.tsx') && !n.includes('.test.') ? [full] : [];
  });
}

// §7 de 52.2: además del modelo por su nombre, ni un porcentaje: el anillo
// cuenta enteros, y `* 100` o `%` es la forma de colar `p_known` con un alias.
const PORCENTAJE = /\*\s*(100\b|1e2\b)|\|\s*0\b|%|toFixed|Math\.(round|floor|ceil|trunc)/;

/** Cada `<RingGauge …>` entero: la apertura (contando llaves) y, si no se
 *  cierra sola, sus hijos hasta `</RingGauge>`, que son el centro del anillo:
 *  la cifra que se ve. El §7 de 52.2 la coló leyendo solo la apertura. */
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
    if (src[j - 1] !== '/') {
      const cierre = src.indexOf('</RingGauge>', j);
      j = cierre >= 0 ? cierre + '</RingGauge>'.length - 1 : src.length - 1;
    }
    out.push(src.slice(i, j + 1));
    i = src.indexOf('<RingGauge', j);
  }
  return out;
}

/** Tercer §7 de 52.2: el valor se calculaba en una constante fuera del
 *  elemento. Cada identificador que el anillo usa se sustituye por el
 *  inicializador de su `const`/`let` en el mismo fichero (un nivel). Lo que
 *  NO hace esta guarda: seguir un valor que llega por props o de otro fichero;
 *  para eso está la revisión, no una regex. */
function conConstantes(u: string, src: string): string {
  const ids = new Set(u.match(/\b[A-Za-z_]\w*\b/g) ?? []);
  const inits = [...src.matchAll(/\b(?:const|let)\s+([A-Za-z_]\w*)\s*=\s*([^;\n]+)/g)]
    .filter((m) => ids.has(m[1]))
    .map((m) => m[2]);
  return [u, ...inits].join('\n');
}

describe('52.6a: RingGauge solo con cuentas', () => {
  const ficheros = tsx(SRC).map((f) => ({ f: relative(SRC, f), src: readFileSync(f, 'utf8') }));
  const todos = ficheros.flatMap(({ f, src }) => usos(src).map((u) => ({ f, u: conConstantes(u, src) })));

  it('RingGauge solo se nombra como etiqueta JSX o en su import (si no, la guarda no lo vería)', () => {
    // `const R = RingGauge`, `createElement(RingGauge, …)`, `<C.RingGauge …>`.
    const raros = ficheros.filter(({ f }) => !f.endsWith('RingGauge.tsx')).flatMap(({ f, src }) =>
      src.split('\n')
        .map((l) => l.replace(/(["'`])(?:(?!\1).)*\1/g, '""'))
        .filter((l) => /\bRingGauge\b/.test(l) && !/^\s*import\b/.test(l) && !/^\s*(\*|\/\/)/.test(l))
        .filter((l) => l.replace(/<\/?RingGauge\b/g, '').match(/\bRingGauge\b/))
        .map((l) => `${f}: ${l.trim()}`),
    );
    expect(raros).toEqual([]);
  });

  it('nadie importa RingGauge con otro nombre (la guarda no lo vería)', () => {
    expect(ficheros.filter(({ src }) => /\bRingGauge\s+as\b/.test(src)).map(({ f }) => f)).toEqual([]);
  });

  it('existe al menos un uso (si no, esta guarda no vigila nada)', () => {
    expect(todos.length).toBeGreaterThan(0);
  });

  it('ningún uso recibe algo del modelo', () => {
    expect(todos.filter(({ u }) => DEL_MODELO.test(u)).map(({ f, u }) => `${f}: ${u}`)).toEqual([]);
  });

  it('ningún uso enseña un porcentaje, ni en el valor ni en el centro', () => {
    expect(todos.filter(({ u }) => PORCENTAJE.test(u)).map(({ f, u }) => `${f}: ${u}`)).toEqual([]);
  });

  it('la lectura incluye el centro del anillo (§7 de 52.2)', () => {
    const [u] = usos('<RingGauge value={3} max={7} label="x">{Math.round(skill.p_known * 100)}%</RingGauge>');
    expect(DEL_MODELO.test(u)).toBe(true);
    expect(PORCENTAJE.test(u)).toBe(true);
    const [alias] = usos('<RingGauge value={Math.round(pk * 100)} max={100} label="x" />');
    expect(PORCENTAJE.test(alias)).toBe(true);
    // Tercer §7: la cifra calculada fuera del elemento, y `*1e2|0`.
    const fuera = 'const pct = skill.p_known*100|0;\n<RingGauge value={pct} max={100} label="x">{pct}</RingGauge>';
    expect(DEL_MODELO.test(conConstantes(usos(fuera)[0], fuera))).toBe(true);
    expect(PORCENTAJE.test('<RingGauge value={s.k*1e2|0} max={100} label="x" />')).toBe(true);
  });

  it('cada uso dice en palabras lo que cuenta (label)', () => {
    expect(todos.filter(({ u }) => !/\blabel=/.test(u)).map(({ f }) => f)).toEqual([]);
  });
});
