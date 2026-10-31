import { useEffect, type ReactNode } from 'react';
import { Button } from './Button';
import styles from './QuestionCard.module.css';

export interface QuestionOption {
  value: string;
  label: ReactNode;
  sub?: ReactNode;
  /** Icono propio (un `GameIcon`, un emoji del contenido…); va oculto al lector. */
  icon?: ReactNode;
  /** `data-testid` de la baldosa (las e2e eligen ruta y certificación por él). */
  testId?: string;
}

/** Baldosas agrupadas bajo un rótulo (las rutas, por campo). */
export interface QuestionGroup {
  id: string;
  title: ReactNode;
  options: QuestionOption[];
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
  /** Texto bajo el título (la prueba de nivel dice cuántas preguntas y cuánto dura). */
  desc?: ReactNode;
  /** Baldosas sueltas; con ellas, las teclas 1–9 eligen. */
  options?: QuestionOption[];
  /** O baldosas por grupos. Son más de nueve: sin teclas numéricas. */
  groups?: QuestionGroup[];
  value?: string;
  onSelect: (value: string) => void;
  /** Sin `onBack` no hay vuelta atrás (primer paso). */
  onBack?: () => void;
  /** Texto del botón de volver ya traducido; sin él, volver solo va con teclado. */
  backLabel?: ReactNode;
  /** Pista de teclado ya traducida («Elige con 1–4 · ← vuelve»). No se ve en táctil. */
  hint?: ReactNode;
  /** Lo que va bajo las baldosas (un aviso, un estado de carga). */
  footer?: ReactNode;
}

/**
 * 52.2a (ADR-82, patrón A): una pregunta por pantalla con baldosas. La barra
 * gana un segmento si aparece un paso; elegir avanza (lo decide `onSelect`);
 * las teclas 1–9 eligen y ← o Retroceso vuelven, salvo si se escribe en un
 * campo.
 *
 * 53.4: lo usa el onboarding. Las baldosas son botones con `aria-pressed`, no
 * radios: elegir es una acción (avanza), y en un grupo de radios las flechas
 * mueven la selección, mientras que aquí ← vuelve al paso anterior.
 */
export function QuestionCard({
  index, total, grownAt, counter, title, desc, options, groups, value, onSelect, onBack, backLabel, hint, footer,
}: Props) {
  const keyed = groups ? [] : (options ?? []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement | null;
      if (el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const n = Number(e.key);
      if (Number.isInteger(n) && n >= 1 && n <= Math.min(9, keyed.length)) {
        e.preventDefault();
        onSelect(keyed[n - 1].value);
      } else if (onBack && (e.key === 'ArrowLeft' || e.key === 'Backspace')) {
        e.preventDefault();
        onBack();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [keyed, onSelect, onBack]);

  const tiles = (list: QuestionOption[], withKeys: boolean, labelledBy: string) => {
    const cols = list.length === 2 || list.length === 4 ? 2 : 3;
    return (
      <div className={styles.tiles} role="group" aria-labelledby={labelledBy} data-cols={cols}>
        {list.map((o, n) => (
          <button
            key={o.value}
            type="button"
            aria-pressed={value === o.value}
            className={styles.tile}
            data-testid={o.testId}
            onClick={() => onSelect(o.value)}
          >
            {withKeys && n < 9 && <span className={styles.key} aria-hidden="true">{n + 1}</span>}
            {o.icon && <span className={styles.icon} aria-hidden="true">{o.icon}</span>}
            <span className={styles.label}>
              {o.label}
              {o.sub && <span className={styles.sub}>{o.sub}</span>}
            </span>
          </button>
        ))}
      </div>
    );
  };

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
      {desc && <p className={styles.desc}>{desc}</p>}
      {groups
        ? groups.map((g) => (
          <section key={g.id} className={styles.group}>
            <h3 className={styles.groupTitle} id={`qc-${index}-${g.id}`}>{g.title}</h3>
            {tiles(g.options, false, `qc-${index}-${g.id}`)}
          </section>
        ))
        : tiles(keyed, true, `qc-${index}`)}
      {footer}
      {(hint || (onBack && backLabel)) && (
        <div className={styles.foot}>
          {onBack && backLabel ? (
            <Button type="button" variant="text" className={styles.back} onClick={onBack}>
              <span aria-hidden="true">← </span>{backLabel}
            </Button>
          ) : <span />}
          {hint && <p className={styles.hint}>{hint}</p>}
        </div>
      )}
    </section>
  );
}
