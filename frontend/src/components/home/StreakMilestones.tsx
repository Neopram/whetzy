import { useTranslation } from 'react-i18next';
import { useApi } from '../../hooks/useApi';
import { economy } from '../../services/api';
import { ProgressBar } from '../common/ProgressBar';
import { GameIcon } from '../common/AppIcon';
import styles from './StreakMilestones.module.css';

/** Los hitos que el backend paga (`learning_rewards.py`): 7 días, una vez por
 *  semana; 30 días, una vez al mes. El importe sale de `/economy/prices`. */
const MILESTONES = [
  { days: 7, event: 'streak_7', per: 'week' },
  { days: 30, event: 'streak_30', per: 'month' },
] as const;

/** 47.3 (ADR-72): en vez de un cofre al azar (plan §6.0), lo que de verdad
 *  se gana manteniendo la racha. Sin precios no se promete nada. */
export function StreakMilestones({ streak }: { streak: number }) {
  const { t } = useTranslation();
  const prices = useApi(() => economy.prices(), []);
  // Una respuesta con otra forma no tumba Hoy (CI de df4a56f: con `{}`,
  // `grifos.find` lanzaba y la pantalla entera se caía): no se pinta nada.
  const grifos = Array.isArray(prices.data?.grifos) ? prices.data.grifos : null;
  if (!prices.data || !grifos) return null;

  const rows = MILESTONES.flatMap((m) => {
    const credits = grifos.find((g) => g.event === m.event)?.credits;
    return credits === undefined ? [] : [{ ...m, credits }];
  });
  if (rows.length === 0) return null;
  const cap = prices.data.learning_monthly_cap;

  return (
    <section className={styles.wrap} aria-label={t('producto:streak.milestoneTitle')}>
      <p className={styles.title}>{t('producto:streak.milestoneTitle')}</p>
      <ul className={styles.list}>
        {rows.map((m) => {
          const reached = streak >= m.days;
          const left = m.days - streak;
          return (
            <li key={m.days} className={styles.row} data-testid={`streak-milestone-${m.days}`} data-reached={reached ? 'true' : undefined}>
              <span className={styles.icon}>
                <GameIcon name="racha" size={24} />
              </span>
              <div className={styles.body}>
                <p className={styles.head}>
                  <span className={styles.days}>{t('producto:streak.milestoneDays', { count: m.days })}</span>
                  <span className={styles.reward}>
                    {t(m.per === 'week' ? 'producto:streak.rewardWeek' : 'producto:streak.rewardMonth', { credits: m.credits })}
                  </span>
                </p>
                <ProgressBar
                  value={Math.min(streak, m.days)}
                  max={m.days}
                  label={t('producto:streak.milestoneDays', { count: m.days })}
                  color={reached ? 'var(--le-green)' : 'var(--le-orange)'}
                  height={8}
                />
                <p className={reached ? styles.reached : styles.left}>
                  {reached ? t('producto:streak.reached') : t('producto:streak.left', { count: left })}
                </p>
              </div>
            </li>
          );
        })}
      </ul>
      {cap !== undefined && <p className={styles.note}>{t('producto:streak.capNote', { cap })}</p>}
    </section>
  );
}
