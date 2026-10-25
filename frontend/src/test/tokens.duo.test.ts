/**
 * 47.1 (ADR-72 #1): vuelve el relieve. Los botones y superficies que se pueden
 * pulsar tienen una sombra inferior dura que se hunde al pulsar; la profundidad,
 * el color de la mezcla y la duración salen de tokens, no de cada hoja. La
 * mezcla cambia con el tema (negro en oscuro, tinta en claro), así que tiene que
 * estar en los dos bloques. Los `--le-shadow-btn*` de la v2, que valían `none`,
 * se retiran: no queda ningún uso.
 */
import { describe, expect, it } from 'vitest';
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';

const SRC = join(__dirname, '..');
const tokens = readFileSync(join(SRC, 'styles/design-tokens.css'), 'utf8');
// La regla, no la mención del comentario de cabecera.
const lightAt = tokens.search(/^:root\[data-theme="light"\]\s*\{/m);
const dark = tokens.slice(0, lightAt);
const light = tokens.slice(lightAt);

const defined = (block: string, name: string) => new RegExp(`${name}\\s*:`).test(block);

function cssFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    if (statSync(p).isDirectory()) return cssFiles(p);
    return p.endsWith('.css') ? [p] : [];
  });
}

describe('tokens del relieve (47.1)', () => {
  it('profundidad, duración, radio de tarjeta y bandas están en el tema base', () => {
    for (const name of [
      '--le-depth', '--le-depth-pressed', '--le-transition-press', '--le-radius-card',
      '--le-shadow-mix',
      '--le-band-strong', '--le-band-developing', '--le-band-insufficient',
      '--le-band-strong-tint', '--le-band-developing-tint', '--le-band-insufficient-tint',
    ]) expect(defined(dark, name), name).toBe(true);
  });

  it('la mezcla de la sombra cambia con el tema claro', () => {
    expect(defined(light, '--le-shadow-mix')).toBe(true);
  });

  it('ya no queda ningún --le-shadow-btn en la app', () => {
    const users = cssFiles(SRC).filter((f) => readFileSync(f, 'utf8').includes('--le-shadow-btn'));
    expect(users).toEqual([]);
  });
});
