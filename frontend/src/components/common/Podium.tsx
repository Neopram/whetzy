import type { ReactNode } from 'react';
import { motion, type Variants } from 'framer-motion';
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
  /** 52.3.7: una acción sobre esa persona (el «⋯» de reportar, App Store 1.2). */
  action?: ReactNode;
}

const MEDAL = ['oro', 'plata', 'bronce'] as const;
/** Visualmente 2.º, 1.º, 3.º; en el árbol y para el lector, en orden. */
const VISUAL_ORDER = [1, 0, 2];

/** 52.3.7: la entrada escalonada de la Liga (46.13); sin ella, el podio no se mueve. */
export interface PodiumMotion {
  'data-enter'?: 'stagger';
  variants?: Variants;
  initial?: string;
  animate?: string;
}

/**
 * 52.2c (ADR-82): el podio de la Liga (y de lo que lo necesite). Una lista
 * ordenada de verdad — el lector la lee 1.º, 2.º, 3.º — que el CSS coloca
 * como 2-1-3. Con menos de tres, los huecos quedan vacíos.
 */
export function Podium({ entries, label, motionProps = {}, itemVariants, testId }: {
  entries: PodiumEntry[];
  label: string;
  motionProps?: PodiumMotion;
  itemVariants?: Variants;
  testId?: string;
}) {
  const top = entries.slice(0, 3);
  // Un hueco de la misma altura donde otro escalón lleva acción: los nombres alinean.
  const withActions = top.some((e) => e.action);
  return (
    <motion.ol className={styles.podium} aria-label={label} data-testid={testId} {...motionProps}>
      {top.map((e, i) => (
        <motion.li
          key={e.id}
          className={styles.slot}
          data-rank={i + 1}
          style={{ order: VISUAL_ORDER.indexOf(i) }}
          variants={itemVariants}
        >
          <Avatar name={e.name} emoji={e.emoji} size={i === 0 ? 'lg' : 'md'} highlight={e.you} />
          <span className={styles.name}>{e.name}</span>
          <span className={styles.value}>{e.value}</span>
          {e.action ?? (withActions && <span className={styles.actionGap} aria-hidden="true" />)}
          <span className={styles.bar}>
            <GameIcon name={MEDAL[i]} size={i === 0 ? 32 : 26} />
          </span>
        </motion.li>
      ))}
    </motion.ol>
  );
}
