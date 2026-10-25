/**
 * 47.1 (ADR-72 #1): tres niveles de énfasis en el botón común.
 * - primary, success y danger: sólidos con relieve que se hunde al pulsar;
 * - secondary: «quieto», fondo elevado con el relieve del borde;
 * - ghost y text: planos.
 * El relieve sale de `--le-depth` / `--le-depth-pressed`. El botón ya no lleva
 * `whileTap` de framer: hundirse y encogerse a la vez era un gesto doble.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { Button } from '../components/common/Button';

afterEach(cleanup);

const css = readFileSync(join(__dirname, '../components/common/Button.module.css'), 'utf8');
const tsx = readFileSync(join(__dirname, '../components/common/Button.tsx'), 'utf8');

/** Cuerpo de la primera regla cuyo selector es exactamente `sel`. */
function rule(sel: string): string {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const m = css.match(new RegExp(`(?:^|\\n)\\s*${esc}\\s*\\{([^}]*)\\}`));
  return m ? m[1] : '';
}

describe('Button con relieve (47.1)', () => {
  it.each(['primary', 'success', 'danger', 'secondary'])('%s tiene relieve y se hunde al pulsar', (v) => {
    expect(rule(`.${v}`), v).toMatch(/var\(--le-depth\)/);
    expect(rule(`.${v}:active:not(:disabled)`), `${v}:active`).toMatch(/var\(--le-depth-pressed\)/);
  });

  it.each(['ghost', 'text'])('%s sigue plano', (v) => {
    expect(rule(`.${v}`), v).not.toMatch(/--le-depth/);
  });

  it('desactivado no se hunde', () => {
    expect(rule('.btn:disabled')).toMatch(/translate:\s*none/);
  });

  it('no usa framer: es un <button> de verdad, sin whileTap', () => {
    expect(tsx).not.toMatch(/framer-motion/);
    expect(tsx).not.toMatch(/whileTap/);
    render(<Button>Seguir</Button>);
    expect(screen.getByRole('button', { name: 'Seguir' }).tagName).toBe('BUTTON');
  });
});
