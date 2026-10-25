// 47.2 (ADR-72 #3): el dial de efectos 0–4. Es la intensidad visual; el sonido
// y la vibración tienen sus propios interruptores (ADR-67 D3).
//   0  nada se mueve
//   1  solo cambios de color
//   2  pulsos y entradas
//   3  además, partículas en los momentos (nivel 2–4 de feedbackFx)
//   4  además, confeti en las ceremonias (nivel 4)

export type FxLevel = 0 | 1 | 2 | 3 | 4;

export const DEFAULT_FX_LEVEL: FxLevel = 3;

export function clampFxLevel(n: number): FxLevel {
  if (!Number.isFinite(n)) return DEFAULT_FX_LEVEL;
  return Math.max(0, Math.min(4, Math.round(n))) as FxLevel;
}

/** Con «reducir movimiento» del sistema, el dial nunca pasa de 1. */
export function effectiveFxLevel(level: FxLevel, reducedMotion: boolean): FxLevel {
  return reducedMotion ? (Math.min(level, 1) as FxLevel) : level;
}

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined'
    && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/** El CSS apaga lo marcado con `data-fx` según `<html data-fx>` (global.css). */
export function applyFxLevel(level: FxLevel): void {
  if (typeof document === 'undefined') return;
  document.documentElement.dataset.fx = String(level);
}
