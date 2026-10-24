/**
 * 34.3 (foco visible, WCAG 2.4.7): `global.css` pinta `:focus-visible` con un
 * contorno de 3 px. Una regla de foco que lo quita (`outline: none` / `0`) tiene
 * que poner otra señal en la misma regla, o en una regla de un hijo del mismo
 * selector (`.nodeGroup:focus-visible .nodeCircle { filter: … }`). Sin eso, quien
 * navega con teclado no ve dónde está. El 2026-10-24 las 11 que hay cumplen;
 * esta guarda es para que no aparezca la duodécima.
 */
import { describe, expect, it } from 'vitest';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

const SRC = join(__dirname, '..');
const SIGNAL = /(border(-[a-z]+)?-color|border\s*:|box-shadow|filter|text-decoration|background(-color)?)\s*:/;

function cssFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) return name === 'test' ? [] : cssFiles(p);
    return name.endsWith('.css') ? [p] : [];
  });
}

/** Reglas sin anidar: `selector { cuerpo }`, sin comentarios. */
function rules(css: string): { selector: string; body: string }[] {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, '');
  return [...clean.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map((m) => ({ selector: m[1].trim(), body: m[2] }));
}

export function sinSenal(css: string): string[] {
  const all = rules(css);
  const out: string[] = [];
  for (const r of all) {
    if (!/:focus/.test(r.selector) || !/outline\s*:\s*(none|0)\b/.test(r.body)) continue;
    if (SIGNAL.test(r.body)) continue;
    const bases = r.selector.split(',').map((s) => s.trim());
    const hijo = all.some((o) => o !== r && bases.some((b) => o.selector.split(',').some((s) => s.trim().startsWith(`${b} `))) && SIGNAL.test(o.body));
    if (!hijo) out.push(r.selector);
  }
  return out;
}

describe('ninguna regla de foco quita el contorno sin poner otra señal', () => {
  for (const file of cssFiles(SRC)) {
    const css = readFileSync(file, 'utf8');
    if (!/outline\s*:\s*(none|0)/.test(css)) continue;
    it(file.slice(SRC.length + 1), () => {
      expect(sinSenal(css)).toEqual([]);
    });
  }

  it('la guarda distingue: sin señal falla, con señal en la regla o en un hijo pasa', () => {
    expect(sinSenal('.a:focus-visible { outline: none; }')).toEqual(['.a:focus-visible']);
    expect(sinSenal('.a:focus-visible { outline: none; border-color: red; }')).toEqual([]);
    expect(sinSenal('.a:focus-visible { outline: none; }\n.a:focus-visible .b { filter: drop-shadow(0 0 2px red); }')).toEqual([]);
  });
});
