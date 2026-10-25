import { useEffect, useRef } from 'react';
import { onFx } from '../../lib/feedbackFx';
import { effectiveFxLevel, prefersReducedMotion } from '../../lib/fxLevel';
import { particlesFor, spawn, type Particle } from '../../lib/particles';
import { useAppStore } from '../../stores/useAppStore';
import styles from './FxCanvas.module.css';

const COLOR_TOKENS = ['--le-brand', '--le-green', '--le-gold', '--le-purple'];

/** 47.2 (ADR-72): un único lienzo encima de todo, sin eventos de puntero, que
 *  pinta ráfagas (momentos de nivel 2–3) y confeti (nivel 4) según el dial de
 *  efectos. Cada momento conserva su texto en la pantalla que lo provoca; esto
 *  solo lo acompaña. */
export function FxCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext?.('2d');
    if (!canvas || !ctx) return;
    let parts: Particle[] = [];
    let raf = 0;
    const dpr = () => window.devicePixelRatio || 1;
    const size = () => { canvas.width = window.innerWidth * dpr(); canvas.height = window.innerHeight * dpr(); };
    size();
    window.addEventListener('resize', size);

    const step = (now: number) => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      parts = parts.filter((p) => now - p.born < p.life);
      for (const p of parts) {
        p.x += p.vx; p.y += p.vy; p.vy += 0.12 * dpr();
        ctx.globalAlpha = Math.min(1, (p.life - (now - p.born)) / 400);
        ctx.fillStyle = p.color;
        ctx.fillRect(p.x, p.y, p.size, p.size);
      }
      raf = parts.length ? requestAnimationFrame(step) : 0;
    };

    const off = onFx((event, result) => {
      const level = effectiveFxLevel(useAppStore.getState().fxLevel, prefersReducedMotion());
      const kind = particlesFor(result.tier, level);
      if (!kind) return;
      const css = getComputedStyle(document.documentElement);
      const colors = COLOR_TOKENS.map((v) => css.getPropertyValue(v).trim()).filter(Boolean);
      const origin = event.origin ?? { x: window.innerWidth / 2, y: window.innerHeight / 2 };
      parts.push(...spawn(kind, origin, canvas.width, colors, performance.now(), dpr()));
      if (!raf) raf = requestAnimationFrame(step);
    });

    return () => {
      off();
      window.removeEventListener('resize', size);
      if (raf) cancelAnimationFrame(raf);
    };
  }, []);

  return <canvas ref={ref} className={styles.canvas} aria-hidden="true" />;
}
