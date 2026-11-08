import { useTranslation } from 'react-i18next';
import { Avatar } from './Avatar';
import styles from './AvatarGroup.module.css';

export interface GroupMember {
  name: string;
  /** El emoji que guarda el servidor (`avatar_emoji`); sin él, las iniciales. */
  emoji?: string | null;
}

interface Props {
  members: GroupMember[];
  /** Cuántos avatares se pintan antes del «+N». */
  max?: number;
  size?: 'sm' | 'md';
}

/**
 * 53.13 b (ADR-87 #9): avatares solapados con un «+N» al pasar el máximo.
 * Cada `Avatar` es decorativo (el nombre va escrito en otro sitio), así que el
 * grupo entero es una imagen con nombre: los nombres visibles y, si hay más, cuántos
 * faltan. El «+N» es decoración: lo que dice ya está en ese nombre.
 */
export function AvatarGroup({ members, max = 4, size = 'sm' }: Props) {
  const { t } = useTranslation();
  if (members.length === 0) return null;
  // Un máximo que no es un número (NaN) vuelve al de siempre en lugar de dejar el grupo sin avatares.
  const limit = Number.isFinite(max) ? Math.max(1, Math.floor(max)) : 4;
  const shown = members.slice(0, limit);
  const extra = members.length - shown.length;
  const names = shown.map((m) => m.name).join(', ');
  const label = extra > 0 ? `${names} ${t('ui.avatarGroup.more', { count: extra })}` : names;
  return (
    <span className={styles.group} role="img" aria-label={label} data-count={members.length}>
      {shown.map((m, i) => (
        <Avatar key={`${m.name}-${i}`} name={m.name} emoji={m.emoji} size={size} className={styles.item} />
      ))}
      {extra > 0 && (
        <span className={`${styles.more} ${styles[size]}`} aria-hidden="true">+{extra}</span>
      )}
    </span>
  );
}
