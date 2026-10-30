import styles from './Avatar.module.css';

interface Props {
  /** El emoji que guarda el servidor (`avatar_emoji`); si no hay, las iniciales. */
  emoji?: string | null;
  name: string;
  size?: 'sm' | 'md' | 'lg';
  /** Un anillo de marca: «tú» en una lista. */
  highlight?: boolean;
  className?: string;
}

/** Hasta dos iniciales; con el nombre vacío, «?». */
export function initialsOf(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return '?';
  const letters = parts.length === 1 ? [...parts[0]].slice(0, 2) : [[...parts[0]][0], [...parts[parts.length - 1]][0]];
  return letters.join('').toUpperCase();
}

/**
 * 52.2b (ADR-82): avatar de la dirección 52.0. Decorativo: el nombre siempre va
 * escrito al lado, así que el avatar no lo repite al lector de pantalla.
 */
export function Avatar({ emoji, name, size = 'md', highlight = false, className = '' }: Props) {
  return (
    <span
      className={`${styles.avatar} ${styles[size]} ${highlight ? styles.highlight : ''} ${className}`}
      aria-hidden="true"
      data-kind={emoji ? 'emoji' : 'initials'}
    >
      {emoji || initialsOf(name)}
    </span>
  );
}
