import type { CSSProperties, ReactNode } from 'react';
import styles from './IconTile.module.css';

interface Props {
  /**
   * El icono: un `GameIcon` o un `TrackIcon` (SVG). Decorativo. Nunca un glifo
   * de texto: el tinte da 3:1, que basta a un icono (WCAG 1.4.11) pero no a un
   * texto (4.5:1); axe lo marcó en /_ui claro con «{ }» (nivel 2 de 0f119a48).
   */
  children: ReactNode;
  /** Color del rótulo: el del campo (`fieldColorVar`), una banda o la marca. */
  color?: string;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

/**
 * 52.2b (ADR-82): la baldosa de icono de la dirección 52.0 — un cuadrado con un
 * tinte suave del color de su campo. El color va aquí y no en el texto de al
 * lado: así una ruta se reconoce sin teñir la pantalla (tokens.sinColorDeTracks).
 */
export function IconTile({ children, color = 'var(--le-brand)', size = 'md', className = '' }: Props) {
  return (
    <span
      className={`${styles.tile} ${styles[size]} ${className}`}
      style={{ '--c': color } as CSSProperties}
      aria-hidden="true"
    >
      {children}
    </span>
  );
}
