import type { ReactNode } from 'react';
import styles from './Surface.module.css';

/** Tono de la superficie (52.1): 1 tarjeta, 2 un mini o un dato, 3 un chip. */
export type SurfaceTone = 1 | 2 | 3;

interface Props {
  children: ReactNode;
  tone?: SurfaceTone;
  /** Relleno interior: `sm` 12 px, `md` 16 px (por defecto), `lg` 20 px. */
  pad?: 'sm' | 'md' | 'lg';
  className?: string;
  onClick?: () => void;
  'aria-label'?: string;
}

const TONE: Record<SurfaceTone, string> = { 1: styles.t1, 2: styles.t2, 3: styles.t3 };

/**
 * 52.2a (ADR-82): la superficie de la dirección 52.0. Sin borde: se separa del
 * fondo por tono y por el brillo superior (`--le-shadow-inset`). Sustituye a
 * `Card` pantalla a pantalla en la serie 52.3; con `onClick` es un botón.
 */
export function Surface({ children, tone = 1, pad = 'md', className = '', onClick, ...aria }: Props) {
  const Tag = onClick ? 'button' : 'div';
  return (
    <Tag
      className={`${styles.surface} ${TONE[tone]} ${styles[pad]} ${className}`}
      onClick={onClick}
      type={onClick ? 'button' : undefined}
      data-tone={tone}
      {...aria}
    >
      {children}
    </Tag>
  );
}
