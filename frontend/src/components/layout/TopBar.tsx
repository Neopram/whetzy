import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { useSpring, useMotionValue, useTransform, motion } from 'framer-motion';
import { useAppStore } from '../../stores/useAppStore';
import { useOfflineSync } from '../../hooks/useOfflineSync';
import { BrandMark } from '../common/BrandMark';
import { GameIcon } from '../common/AppIcon';
import { StreakFlame } from './StreakFlame';
import { SettingsPopover } from './SettingsPopover';
import styles from './TopBar.module.css';

function useCountUp(value: number) {
  const mv = useMotionValue(value);
  const spring = useSpring(mv, { stiffness: 80, damping: 20 });
  const display = useTransform(spring, (v) => Math.round(v).toLocaleString());
  const prevRef = useRef(value);
  useEffect(() => {
    if (value !== prevRef.current) { mv.set(value); prevRef.current = value; }
  }, [value, mv]);
  return display;
}

/** La racha y el XP de la cabecera. 53.18 (lámina 02): también los pinta la barra
 *  propia de la lección, que sustituye a esta (`data-own-bar`). */
export function TopBarStats() {
  const { t } = useTranslation('common');
  const user = useAppStore((s) => s.user);
  const xpDisplay = useCountUp(user.totalXp);
  return (
    <>
      {/* Cada cifra lleva su etiqueta (design/v2): antes eran tres números
          sueltos (racha, XP, nivel) sin decir qué medía cada uno. El nivel
          vive en Yo. */}
      <div className={`${styles.stat} ${styles.streak}`} title={t('topbar.streakLabel')}>
        <StreakFlame days={user.currentStreak} />
        <span className={styles.value}>{user.currentStreak}</span>
        <span className={styles.unit}>{t('topbar.days', { count: user.currentStreak })}</span>
      </div>
      <div className={`${styles.stat} ${styles.gems}`} title={t('topbar.xpLabel')}>
        <GameIcon name="rayo" size={16} />
        <motion.span className={styles.value}>{xpDisplay}</motion.span>
        <span className={styles.unit}>{t('topbar.xp')}</span>
      </div>
    </>
  );
}

export function TopBar() {
  const { t } = useTranslation('common');
  const { isOnline, isSyncing, pendingAnswers } = useOfflineSync();

  return (
    <header className={styles.topbar}>
      <div className={styles.left}>
        <div className={styles.logo}>
          <BrandMark height={24} />
          <span>Whet<span className={styles.logoAccent}>zy</span></span>
        </div>
      </div>
      <div className={styles.right}>
        {!isOnline && (
          <div style={{
            fontSize: 'var(--le-fs-xs)', fontWeight: 700, color: 'var(--le-text-inverse)',
            background: isSyncing ? 'var(--le-brand)' : 'var(--le-orange)',
            borderRadius: 8, padding: '3px 8px', lineHeight: 'var(--le-lh-snug)',
          }}>
            {isSyncing ? t('offline.syncing') : pendingAnswers > 0 ? t('offline.noConnectionWithCount', { count: pendingAnswers }) : t('offline.noConnection')}
          </div>
        )}
        <TopBarStats />
        <SettingsPopover />
      </div>
    </header>
  );
}
