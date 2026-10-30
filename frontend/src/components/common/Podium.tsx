import type { ReactNode } from 'react';
import { GameIcon } from './AppIcon';
import { Avatar } from './Avatar';
import styles from './Podium.module.css';

export interface PodiumEntry {
  id: string | number;
  name: string;
  emoji?: string | null;
  /** La cifra ya formateada («1.240 XP»). */
  value: ReactNode;
  /** «Tú»: el avatar lleva el anillo de marca. */
  you?: boolean;
}

const MEDAL = ['oro', 'plata', 'bronce'] as const;
/** Visualmente 2.º, 1.º, 3.º; en el árbol y para el lector, en orden. */
const VISUAL_ORDER = [1, 0, 2];

/**
 * 52.2c (ADR-82): el podio de la Liga (y de lo que lo necesite). Una lista
 * ordenada de verdad — el lector la lee 1.º, 2.º, 3.º — que el CSS coloca
 * como 2-1-3. Con menos de tres, los huecos quedan vacíos.
 */
export function Podium({ entries, label }: { entries: PodiumEntry[]; label: string }) {
  const top = entries.slice(0, 3);
  return (
    <ol className={styles.podium} aria-label={label}>
      {top.map((e, i) => (
        <li key={e.id} className={styles.slot} data-rank={i + 1} style={{ order: VISUAL_ORDER.indexOf(i) }}>
          <Avatar name={e.name} emoji={e.emoji} size={i === 0 ? 'lg' : 'md'} highlight={e.you} />
          <span className={styles.name}>{e.name}</span>
          <span className={styles.value}>{e.value}</span>
          <span className={styles.bar}>
            <GameIcon name={MEDAL[i]} size={i === 0 ? 32 : 26} />
          </span>
        </li>
      ))}
    </ol>
  );
}
