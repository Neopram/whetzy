/**
 * 47.2/47.6 (verificador §7 de 47.6): `useReducedMotion` de framer solo mira el
 * aparato; el dial de efectos a 0 o 1 no paraba los escalonados (opacidad) ni
 * nada de lo que lee ese hook. `useStillMotion` junta las dos cosas y es el
 * único que se usa: ningún fichero importa ya el de framer.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useStillMotion } from '../lib/useStillMotion';
import { useAppStore } from '../stores/useAppStore';
import { DEFAULT_FX_LEVEL, type FxLevel } from '../lib/fxLevel';

const SRC = join(__dirname, '..');
const files = (dir: string): string[] => readdirSync(dir).flatMap((n) => {
  const p = join(dir, n);
  if (statSync(p).isDirectory()) return n === 'test' ? [] : files(p);
  return /\.(ts|tsx)$/.test(n) ? [p] : [];
});

afterEach(() => useAppStore.setState({ fxLevel: DEFAULT_FX_LEVEL }));

describe('useStillMotion', () => {
  it.each([[0, true], [1, true], [2, false], [3, false], [4, false]] as [FxLevel, boolean][])(
    'efectos %i → quieto = %s (aparato sin «reducir movimiento»)', (level, still) => {
      useAppStore.setState({ fxLevel: level });
      expect(renderHook(() => useStillMotion()).result.current).toBe(still);
    });

  it('nadie usa el hook de framer directamente', () => {
    const offenders = files(SRC)
      .filter((f) => !f.endsWith(join('lib', 'useStillMotion.ts')))
      .filter((f) => /\buseReducedMotion\b/.test(readFileSync(f, 'utf8')));
    expect(offenders.map((f) => f.slice(SRC.length + 1))).toEqual([]);
  });
});
