// 47.2 (ADR-72, plan §6.0): partículas en un solo <canvas>, sin nodos DOM que
// muevan la maqueta. Las duraciones salen del presupuesto de movimiento: una
// ráfaga dura lo de un hito y el confeti cabe en una ceremonia.
import { DUR } from './motion';
import type { FxTier } from './feedbackFx';
import type { FxLevel } from './fxLevel';

export const BURST_MS = DUR.milestone * 1000;
export const CONFETTI_MS = DUR.close * 1000;

export type ParticleKind = 'burst' | 'confetti';

/** Qué se pinta para un momento de nivel `tier` con el dial en `level`. */
export function particlesFor(tier: FxTier, level: FxLevel): ParticleKind | null {
  if (tier < 2 || level < 3) return null;
  return tier === 4 && level === 4 ? 'confetti' : 'burst';
}

export interface Particle {
  x: number; y: number; vx: number; vy: number;
  born: number; life: number; color: string; size: number;
}

/** Sin azar (ADR-68): la misma ráfaga sale siempre igual. */
export function spawn(kind: ParticleKind, origin: { x: number; y: number }, width: number,
  colors: string[], now: number, dpr: number): Particle[] {
  const n = kind === 'confetti' ? 80 : 24;
  return Array.from({ length: n }, (_, i) => {
    const c = colors[i % colors.length];
    if (kind === 'confetti') {
      return { x: (i / n) * width, y: -12 * dpr, vx: Math.sin(i) * 1.4 * dpr, vy: (2 + (i % 7)) * dpr,
        born: now, life: CONFETTI_MS, color: c, size: 7 * dpr };
    }
    const a = (i / n) * Math.PI * 2;
    const sp = 3.5 * dpr * (0.6 + (i % 5) / 6);
    return { x: origin.x * dpr, y: origin.y * dpr, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp,
      born: now, life: BURST_MS, color: c, size: 4 * dpr };
  });
}
