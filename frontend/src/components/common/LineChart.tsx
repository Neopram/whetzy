import { chartLabel, chartMax, validData, type ChartDatum } from '../../lib/chartData';
import styles from './Chart.module.css';

interface Props {
  data: ChartDatum[];
  /** Qué es el gráfico, ya traducido. Obligatorio: es el nombre accesible. */
  label: string;
}

const W = 100;
const H = 50;
const PAD = 4;

/**
 * 53.13 b (ADR-87 #9): línea de cuentas observables en el tiempo (ADR-60), por
 * ejemplo respuestas por día. El eje X escribe cada etiqueta y cada punto es
 * visible, así que no hay que adivinar valores por la pendiente. Con un solo
 * punto se pinta el punto, sin línea. Sin datos válidos se pinta vacío y marcado.
 */
export function LineChart({ data, label }: Props) {
  const valid = validData(data);
  const max = valid ? chartMax(data) : 1;
  const n = valid ? data.length : 0;
  const xs = (i: number) => (n <= 1 ? W / 2 : PAD + (i * (W - PAD * 2)) / (n - 1));
  const ys = (v: number) => H - PAD - (v / max) * (H - PAD * 2);
  const points = valid ? data.map((d, i) => `${xs(i).toFixed(2)},${ys(d.value).toFixed(2)}`) : [];
  return (
    <div className={styles.line} {...(valid ? {} : { 'data-invalid': '' })}>
      <svg
        className={styles.lineSvg}
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={valid ? chartLabel(label, data) : label}
      >
        <line className={styles.baseline} x1={PAD} x2={W - PAD} y1={H - PAD} y2={H - PAD} />
        {n > 1 && <polygon className={styles.area} points={`${xs(0).toFixed(2)},${H - PAD} ${points.join(' ')} ${xs(n - 1).toFixed(2)},${H - PAD}`} />}
        {n > 1 && <polyline className={styles.stroke} points={points.join(' ')} />}
        {valid && data.map((d, i) => (
          <circle key={`${d.label}-${i}`} className={styles.dot} cx={xs(i)} cy={ys(d.value)} r="1.6" />
        ))}
      </svg>
      {valid && (
        <ul className={styles.lineAxis} aria-hidden="true">
          {data.map((d, i) => (
            <li key={`${d.label}-${i}`} className={styles.axisLabel}>{d.label}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
