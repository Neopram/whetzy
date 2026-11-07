import type { CSSProperties } from 'react';
import { useTranslation } from 'react-i18next';
import { chartLabel, chartMax, validData, type ChartDatum } from '../../lib/chartData';
import styles from './Chart.module.css';

interface Props {
  data: ChartDatum[];
  /** Qué es el gráfico, ya traducido. Obligatorio: es el nombre accesible. */
  label: string;
  /** Alto del área de barras, en px. */
  height?: number;
}

/** Con más barras que estas, el valor escrito encima ya no cabe y se oculta (sigue en el nombre accesible). */
export const DENSE_FROM = 12;

/**
 * 53.13 b (ADR-87 #9): barras verticales de cuentas observables (ADR-60). Cada
 * barra lleva su valor escrito encima y su etiqueta debajo, así que nada
 * depende solo del color. La altura sale de la variable `--bar` (de 0 a 1), no
 * de un literal en el estilo. El gráfico entero es una imagen con nombre: el
 * nombre cita cada valor.
 *
 * Está pensado para hasta unas doce barras. Con más, el valor de encima se oculta
 * (`data-dense`) y las etiquetas se estrechan: para una serie larga en el tiempo,
 * `LineChart`. Los tonos `brand` y `developing` coinciden en el tema claro
 * (así lo fija la paleta v3): no se usan los dos en el mismo gráfico.
 */
export function BarChart({ data, label, height = 160 }: Props) {
  const { t } = useTranslation();
  const valid = validData(data);
  const max = valid ? chartMax(data) : 1;
  const noData = t('ui.chart.noData');
  return (
    <div
      className={styles.bars}
      role="img"
      aria-label={valid ? chartLabel(label, data) : `${label}: ${noData}`}
      {...(valid ? {} : { 'data-invalid': '' })}
      {...(valid && data.length > DENSE_FROM ? { 'data-dense': '' } : {})}
      style={{ '--cols': valid ? data.length : 1, height } as CSSProperties}
    >
      {!valid && <span className={styles.noData} aria-hidden="true">{noData}</span>}
      {valid && data.map((d, i) => (
        <div key={`${d.label}-${i}`} className={styles.col} aria-hidden="true">
          <span className={styles.value}>{d.value}</span>
          <span className={styles.barArea}>
            <span className={styles.bar} data-tone={d.tone ?? 'brand'} style={{ '--bar': d.value / max } as CSSProperties} />
          </span>
          <span className={styles.axisLabel}>{d.label}</span>
        </div>
      ))}
    </div>
  );
}
