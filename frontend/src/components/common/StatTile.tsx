import type { ReactNode } from 'react';
import styles from './StatTile.module.css';

interface Props {
  /** La cifra ya formateada (con `Intl` o `t`): va en la mono, en tabular. */
  value: ReactNode;
  label: ReactNode;
  /** Una línea más pequeña bajo el rótulo (unidad, «esta semana»…). */
  sub?: ReactNode;
  icon?: ReactNode;
  className?: string;
}

/**
 * 52.2b (ADR-82): un dato en una superficie s2 — cifra grande y rótulo. ADR-60:
 * aquí van recuentos, aciertos observados o notas frente al aprobado; nunca un
 * porcentaje del modelo (la guarda adr60.sinPorcentajeDelModelo lo vigila en
 * las pantallas que lo usan).
 */
export function StatTile({ value, label, sub, icon, className = '' }: Props) {
  return (
    <div className={`${styles.stat} ${className}`}>
      {icon && <span className={styles.icon} aria-hidden="true">{icon}</span>}
      <span className={styles.value}>{value}</span>
      <span className={styles.label}>{label}</span>
      {sub && <span className={styles.sub}>{sub}</span>}
    </div>
  );
}
