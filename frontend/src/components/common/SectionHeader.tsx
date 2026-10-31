import type { ReactNode } from 'react';
import styles from './SectionHeader.module.css';

interface Props {
  title: ReactNode;
  /** Rótulo corto encima del título, en mayúsculas de la mono. */
  eyebrow?: ReactNode;
  /** Acción a la derecha (un enlace o un `Button` `text`). */
  action?: ReactNode;
  as?: 'h2' | 'h3';
  id?: string;
}

/** 52.2a (ADR-82): cabecera de sección — rótulo, título y una acción opcional. */
export function SectionHeader({ title, eyebrow, action, as: H = 'h2', id }: Props) {
  return (
    <div className={styles.head}>
      <div className={styles.text}>
        {eyebrow && <span className={styles.eyebrow}>{eyebrow}</span>}
        <H className={styles.title} id={id}>{title}</H>
      </div>
      {action && <div className={styles.action}>{action}</div>}
    </div>
  );
}
