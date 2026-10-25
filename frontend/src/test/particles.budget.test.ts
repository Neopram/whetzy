/**
 * 47.2 (plan §6.0, ADR-68): el lienzo de partículas cumple el presupuesto de
 * movimiento por construcción. Una ráfaga (momentos de nivel 2 y 3) dura como
 * mucho lo de un hito; el confeti (nivel 4) no pasa de una ceremonia. Y solo se
 * pinta con el dial de efectos en 3 o 4: con 0–2, o con «reducir movimiento»,
 * nada.
 */
import { describe, expect, it } from 'vitest';
import { DUR } from '../lib/motion';
import { BURST_MS, CONFETTI_MS, particlesFor } from '../lib/particles';

describe('presupuesto del lienzo', () => {
  it('ráfaga ≤ hito; confeti ≤ ceremonia', () => {
    expect(BURST_MS).toBeLessThanOrEqual(DUR.milestone * 1000);
    expect(CONFETTI_MS).toBeLessThanOrEqual(DUR.ceremony * 1000);
  });

  it('qué se pinta según nivel del momento y dial', () => {
    expect(particlesFor(2, 3)).toBe('burst');
    expect(particlesFor(3, 3)).toBe('burst');
    expect(particlesFor(4, 3)).toBe('burst');
    expect(particlesFor(4, 4)).toBe('confetti');
    expect(particlesFor(1, 4)).toBe(null);
    expect(particlesFor(2, 2)).toBe(null);
    expect(particlesFor(4, 1)).toBe(null);
  });
});
