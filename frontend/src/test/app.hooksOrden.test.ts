/**
 * `App` corta el render con `return` según la sesión (`unauthed`, `checking`,
 * onboarding). Un hook debajo de esos `return` se llama en un render y no en el
 * anterior: React aborta con «Rendered more hooks than during the previous
 * render» y la pantalla queda en blanco para todo el que inicia sesión. Pasó en
 * 16.8 y otra vez en 47.2 (el `fxLevel` de bd069ad, cazado por el e2e antes del
 * push). Los tests de componente no montan `App` a través del login, así que
 * esta guarda lo mira en el código.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = readFileSync(join(__dirname, '../App.tsx'), 'utf8');

function appBody(): string {
  const start = SRC.indexOf('\nfunction App()');
  expect(start, 'function App() en App.tsx').toBeGreaterThan(-1);
  const end = SRC.indexOf('\n}\n', start);
  return SRC.slice(start, end);
}

describe('App: ningún hook debajo de los return por sesión', () => {
  it('después del primer `if (authState …` no se llama a ningún use*()', () => {
    const body = appBody();
    // Solo los `if` del nivel de App (dos espacios): dentro de un efecto también hay `if (authState`.
    const cut = body.search(/\n {2}if \(authState\b/);
    expect(cut, 'el primer return por authState').toBeGreaterThan(-1);
    const after = body.slice(cut);
    // También con argumento de tipo: `useAppStore<number>(` (el verificador §7 de 47.2 lo coló).
    const hooks = after.match(/\buse[A-Z]\w*\s*(?:<[^>()]*>)?\(/g) ?? [];
    expect(hooks).toEqual([]);
  });
});
