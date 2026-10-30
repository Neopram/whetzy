import type { ReactNode } from 'react';
import type { EvidenceBand } from '../../lib/evidenceBand';
import styles from './RingGauge.module.css';

interface Props {
  /** Cuántos (respuestas, dominios con evidencia, peso oficial cubierto…). */
  value: number;
  /** De cuántos. Los dos son **cuentas enteras**: nunca una probabilidad. */
  max: number;
  /** El color: la banda que la cuenta sostiene. Sin ella, la marca. */
  band?: EvidenceBand | null;
  /** Lo que va en el centro, ya traducido («5/7»). */
  children?: ReactNode;
  /** Lo que dice el anillo en palabras («5 de 7 respuestas»). Obligatorio. */
  label: string;
  size?: number;
}

const R = 42;
const C = 2 * Math.PI * R;

/**
 * 52.2c y 52.6a (ADR-82): anillo de una **cuenta observable** — respuestas
 * sobre 7, dominios con evidencia, peso oficial del examen cubierto. ADR-60:
 * nunca `p_known` ni otra estimación del modelo. Por eso solo admite enteros:
 * un 0,84 de 1 sería un porcentaje del modelo disfrazado, y se pinta vacío y
 * marcado (`data-invalid`). La guarda ringGauge.soloCuentas vigila a quien lo usa.
 */
export function RingGauge({ value, max, band, children, label, size = 96 }: Props) {
  const valid = Number.isInteger(value) && Number.isInteger(max) && max > 0 && value >= 0;
  const frac = valid ? Math.min(value, max) / max : 0;
  return (
    <div
      className={styles.ring}
      style={{ width: size, height: size }}
      role="img"
      aria-label={label}
      data-band={band ?? 'brand'}
      {...(valid ? {} : { 'data-invalid': '' })}
    >
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle className={styles.track} cx="50" cy="50" r={R} />
        <circle
          className={styles.arc}
          cx="50"
          cy="50"
          r={R}
          strokeDasharray={`${C * frac} ${C}`}
          data-fx="grow"
        />
      </svg>
      {children && <span className={styles.center} aria-hidden="true">{children}</span>}
    </div>
  );
}
