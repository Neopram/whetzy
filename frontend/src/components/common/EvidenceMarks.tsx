import { useTranslation } from 'react-i18next';
import type { EvidenceBand } from '../../lib/evidenceBand';
import { freshCells, freshExtra, marksFor } from '../../lib/evidenceMarks';
import styles from './EvidenceMarks.module.css';

/**
 * La marca de evidencia (ADR-80): siete celdas, una por respuesta hasta la
 * banda. Es la misma pieza en Hoy, Preparación, Rutas y el resumen del quiz.
 * Las celdas y el recuento muestran toda la actividad (ADR-60); `practice`
 * controla exclusivamente cuánto falta para la banda (ADR-81). El lector de
 * pantalla oye la evidencia y lo que falta; con `since`, las celdas de las
 * respuestas posteriores entran animadas (`data-fx`: con el dial a 0 o 1,
 * quietas; global.css).
 */
export function EvidenceMarks({
  attempts,
  correct,
  band,
  size = 'md',
  since,
  practice,
  className = '',
}: {
  attempts: number;
  correct: number;
  /** El color de las celdas: la banda que el dato sostiene. Sin ella, el acento. */
  band?: EvidenceBand | null;
  size?: 'sm' | 'md' | 'lg';
  /** La evidencia de antes (resumen del quiz): lo que hay de más, entra animado. */
  since?: { attempts: number; correct: number };
  /** 51.1: las de práctica, si llegan; solo ellas acercan la banda. */
  practice?: number;
  className?: string;
}) {
  const { t } = useTranslation();
  const m = marksFor(attempts, correct, practice);
  const fresh = since ? freshCells(attempts, correct, since) : [];
  const extraNew = since ? freshExtra(attempts, since) : false;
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
          data-new={fresh[i] ? '' : undefined}
        />
      ))}
      {m.extra > 0 && <span className={styles.extra} data-new={extraNew ? '' : undefined}>+{m.extra}</span>}
    </span>
  );
}
