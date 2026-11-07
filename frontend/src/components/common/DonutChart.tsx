import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { chartLabel, validData, type ChartDatum } from '../../lib/chartData';
import styles from './Chart.module.css';

interface Props {
  data: ChartDatum[];
  /** Qué es el gráfico, ya traducido. Obligatorio: es el nombre accesible. */
  label: string;
  /**
   * Lo que va en el centro, ya traducido. Es **decoración**: no entra en el nombre
   * accesible. Si dice algo que importa («64 respuestas»), eso tiene que estar
   * también en `label`.
   */
  children?: ReactNode;
  size?: number;
}

const R = 42;
const C = 2 * Math.PI * R;
/** Hueco entre dos arcos contiguos, en unidades de la circunferencia: sin él, dos tonos próximos se funden. */
export const ARC_GAP = 1.5;

/**
 * 53.13 b (ADR-87 #9): donut de cuentas observables (ADR-60). A diferencia de
 * `RingGauge`, que mide una cuenta sobre un total, este reparte un total entre
 * varias partes. La leyenda escribe cada parte con su valor: el color no es la
 * única señal. Sin datos válidos se pinta vacío y marcado; con total cero, sin arcos.
 * Los tonos `brand` y `developing` coinciden en el tema claro (así lo fija la
 * paleta v3): no se usan los dos en el mismo gráfico.
 */
export function DonutChart({ data, label, children, size = 120 }: Props) {
  const { t } = useTranslation();
  const valid = validData(data);
  const total = valid ? data.reduce((sum, d) => sum + d.value, 0) : 0;
  const drawable = valid && total > 0;
  const parts = valid ? data.filter((d) => d.value > 0).length : 0;
  const gap = parts > 1 ? ARC_GAP : 0;
  const noData = t('ui.chart.noData');
  let start = 0;
  return (
    <div className={styles.donut} {...(valid ? {} : { 'data-invalid': '' })}>
      <div
        className={styles.donutRing}
        style={{ width: size, height: size }}
        role="img"
        aria-label={valid ? chartLabel(label, data) : `${label}: ${noData}`}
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
                strokeDasharray={`${Math.max(0, C * frac - gap)} ${C}`}
                strokeDashoffset={offset}
              />
            );
          })}
        </svg>
        {children && <span className={styles.donutCenter} aria-hidden="true">{children}</span>}
      </div>
      {!valid && <span className={styles.noData} aria-hidden="true">{noData}</span>}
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
