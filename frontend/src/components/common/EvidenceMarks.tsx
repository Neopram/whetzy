import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import { marksFor } from '../../lib/evidenceMarks';
import styles from './EvidenceMarks.module.css';

/**
 * La marca de evidencia (ADR-80): siete celdas, una por respuesta hasta la
 * banda. Es la misma pieza en Hoy, Preparación, Rutas y el resumen del quiz,
 * y solo pinta lo observable (respuestas y aciertos; ADR-60). El lector de
 * pantalla oye la evidencia y lo que falta; con `fresh`, las últimas celdas
 * entran animadas (`data-fx`: con el dial a 0 o 1, quietas; global.css).
 */
export function EvidenceMarks({
  attempts,
  correct,
  band,
  size = 'md',
  fresh = 0,
  className = '',
}: {
  attempts: number;
  correct: number;
  /** El color de las celdas: la banda que el dato sostiene. Sin ella, el acento. */
  band?: EvidenceBand | null;
  size?: 'sm' | 'md' | 'lg';
  /** Cuántas de las últimas celdas llenas son de ahora mismo (resumen del quiz). */
  fresh?: number;
  className?: string;
}) {
  const { t } = useTranslation();
  const m = marksFor(attempts, correct);
  const shown = m.cells.filter((c) => c !== 'empty').length;
  const label = m.missing > 0
    ? `${t('bands.evidence', { answers: attempts, correct })} · ${t('bands.toBand', { count: m.missing })}`
    : t('bands.evidence', { answers: attempts, correct });
  return (
    <span
      role="img"
      aria-label={label}
      className={`${styles.marks} ${styles[size]} ${className}`}
      data-band={band ?? undefined}
      data-testid="evidence-marks"
      data-fx="mark-in"
    >
      {m.cells.map((cell, i) => (
        <i
          key={i}
          className={styles.cell}
          data-cell={cell}
          data-gate={cell === 'empty' && i === m.cells.length - 1 ? '' : undefined}
          data-new={cell !== 'empty' && i >= shown - fresh ? '' : undefined}
        />
      ))}
      {m.extra > 0 && <span className={styles.extra}>+{m.extra}</span>}
    </span>
  );
}
