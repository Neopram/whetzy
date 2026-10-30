import type { ReactNode } from 'react';
import styles from './FocusCard.module.css';

interface Props {
  children: ReactNode;
  /** `success` solo para el veredicto o un acierto (pantallas de estudio). */
  tone?: 'brand' | 'success';
  className?: string;
  'aria-label'?: string;
}

/**
 * 52.2a (ADR-82): la pieza de foco de una pantalla — la acción o el dato
 * principal — con el degradado de marca y su resplandor. Hay **una** por
 * pantalla: `data-focus` deja que los tests de cada pantalla (52.3) la cuenten.
 */
export function FocusCard({ children, tone = 'brand', className = '', ...aria }: Props) {
  return (
    <section className={`${styles.focus} ${styles[tone]} ${className}`} data-focus={tone} {...aria}>
      {children}
    </section>
  );
}
