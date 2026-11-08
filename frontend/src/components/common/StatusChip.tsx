import type { ReactNode } from 'react';
import styles from './StatusChip.module.css';

/** Los cinco estados de ADR-87 #9: éxito, en proceso, advertencia, error e info. */
export type ChipStatus = 'success' | 'progress' | 'warning' | 'error' | 'info';

const STATUS_CLASS: Record<ChipStatus, string> = {
  success: styles.success,
  progress: styles.progress,
  warning: styles.warning,
  error: styles.error,
  info: styles.info,
};

/**
 * 53.13 b (ADR-87 #9): estado de una cosa en palabras. El texto va siempre
 * visible: el color refuerza, nunca es la única señal (WCAG 1.4.1). No es el
 * `BandChip`: aquel dice cuánta evidencia hay de una skill (ADR-60); este dice
 * en qué punto está un trámite, un pago o un envío. `data-status` deja que los
 * tests lean el estado sin depender del idioma.
 */
export function StatusChip({ status, children }: { status: ChipStatus; children: ReactNode }) {
  return (
    <span className={`${styles.chip} ${STATUS_CLASS[status]}`} data-status={status}>
      {children}
    </span>
  );
}
