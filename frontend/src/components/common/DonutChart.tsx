import type { ReactNode } from 'react';
import { chartLabel, validData, type ChartDatum } from '../../lib/chartData';
import styles from './Chart.module.css';

interface Props {
  data: ChartDatum[];
  /** Qué es el gráfico, ya traducido. Obligatorio: es el nombre accesible. */
  label: string;
  /** Lo que va en el centro, ya traducido («12 respuestas»). */
  children?: ReactNode;
  size?: number;
}

const R = 42;
const C = 2 * Math.PI * R;

/**
 * 53.13 b (ADR-87 #9): donut de cuentas observables (ADR-60). A diferencia de
 * `RingGauge`, que mide una cuenta sobre un total, este reparte un total entre
 * varias partes. La leyenda escribe cada parte con su valor: el color no es la
 * única señal. Sin datos válidos o con total cero se pinta vacío y marcado.
 */
export function DonutChart({ data, label, children, size = 120 }: Props) {
  const valid = validData(data);
  const total = valid ? data.reduce((sum, d) => sum + d.value, 0) : 0;
  const drawable = valid && total > 0;
  let start = 0;
  return (
    <div className={styles.donut} {...(valid ? {} : { 'data-invalid': '' })}>
      <div
        className={styles.donutRing}
        style={{ width: size, height: size }}
        role="img"
        aria-label={valid ? chartLabel(label, data) : label}
      >
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <circle className={styles.track} cx="50" cy="50" r={R} />
          {drawable && data.map((d, i) => {
            const frac = d.value / total;
            const offset = -C * start;
            start += frac;
            if (frac === 0) return null;
            return (
              <circle
                key={`${d.label}-${i}`}
                className={styles.segment}
                data-tone={d.tone ?? 'brand'}
                cx="50"
                cy="50"
                r={R}
                strokeDasharray={`${C * frac} ${C}`}
                strokeDashoffset={offset}
              />
            );
          })}
        </svg>
        {children && <span className={styles.donutCenter} aria-hidden="true">{children}</span>}
      </div>
      {valid && (
        <ul className={styles.legend} aria-hidden="true">
          {data.map((d, i) => (
            <li key={`${d.label}-${i}`} className={styles.legendItem}>
              <span className={styles.swatch} data-tone={d.tone ?? 'brand'} />
              <span className={styles.legendLabel}>{d.label}</span>
              <span className={styles.legendValue}>{d.value}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
