import { useEffect, type ReactNode } from 'react';
import styles from './QuestionCard.module.css';

export interface QuestionOption {
  value: string;
  label: ReactNode;
  sub?: ReactNode;
  /** Icono propio (un `GameIcon`, un emoji del contenido…); va oculto al lector. */
  icon?: ReactNode;
}

interface Props {
  /** Paso actual, desde 0, y total de pasos: la barra tiene un segmento por paso. */
  index: number;
  total: number;
  /** Segmento que acaba de aparecer (el paso de certificación): entra animado. */
  grownAt?: number;
  /** Rótulo «Paso 1 de 4» ya traducido; lo pone quien conoce el idioma. */
  counter: ReactNode;
  title: ReactNode;
  options: QuestionOption[];
  value?: string;
  onSelect: (value: string) => void;
  /** Sin `onBack` no hay vuelta atrás (primer paso). */
  onBack?: () => void;
  /** Pista de teclado ya traducida («Elige con 1–4 · ← vuelve»). No se ve en táctil. */
  hint?: ReactNode;
  /** Lo que va bajo las baldosas (la marca de evidencia vacía del primer paso). */
  footer?: ReactNode;
}

/**
 * 52.2a (ADR-82, patrón A): una pregunta por pantalla con baldosas. La barra
 * gana un segmento si aparece un paso; elegir avanza (lo decide `onSelect`);
 * las teclas 1–9 eligen y ← o Retroceso vuelven, salvo si se escribe en un
 * campo. Lo usan Onboarding y la prueba de nivel en 52.4.2.
 */
export function QuestionCard({
  index, total, grownAt, counter, title, options, value, onSelect, onBack, hint, footer,
}: Props) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const n = Number(e.key);
      if (Number.isInteger(n) && n >= 1 && n <= Math.min(9, options.length)) {
        e.preventDefault();
        onSelect(options[n - 1].value);
      } else if (onBack && (e.key === 'ArrowLeft' || e.key === 'Backspace')) {
        e.preventDefault();
        onBack();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [options, onSelect, onBack]);

  const cols = options.length === 2 || options.length === 4 ? 2 : 3;

  return (
    <section className={styles.card}>
      <div className={styles.head}>
        <span className={styles.counter}>{counter}</span>
        <div className={styles.segs} aria-hidden="true">
          {Array.from({ length: total }, (_, n) => (
            <i
              key={n}
              className={styles.seg}
              data-s={n < index ? 'done' : n === index ? 'now' : 'next'}
              {...(n === grownAt ? { 'data-new': '', 'data-fx': 'grow' } : {})}
            />
          ))}
        </div>
      </div>
      <h2 className={styles.title} id={`qc-${index}`}>{title}</h2>
      <div className={styles.tiles} role="radiogroup" aria-labelledby={`qc-${index}`} data-cols={cols}>
        {options.map((o, n) => (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={value === o.value}
            className={styles.tile}
            onClick={() => onSelect(o.value)}
          >
            {n < 9 && <span className={styles.key} aria-hidden="true">{n + 1}</span>}
            {o.icon && <span className={styles.icon} aria-hidden="true">{o.icon}</span>}
            <span className={styles.label}>
              {o.label}
              {o.sub && <span className={styles.sub}>{o.sub}</span>}
            </span>
          </button>
        ))}
      </div>
      {footer}
      {hint && <p className={styles.hint}>{hint}</p>}
    </section>
  );
}
