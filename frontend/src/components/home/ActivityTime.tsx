import { useTranslation } from 'react-i18next';
import type { ActivityPeriod, ActivityResponse } from '../../services/api';
import styles from './ActivityTime.module.css';

/** Tiempo RESPONDIENDO (suma de lo que tarda en contestar, tope 300 s por respuesta):
 *  no incluye leer lecciones. De ahí el rótulo; nunca se llama «tiempo de estudio». */
export function formatAnswering(seconds: number): string {
  if (seconds < 60) return `${seconds} s`;
  const m = Math.round(seconds / 60);
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const r = m % 60;
  return r === 0 ? `${h} h` : `${h} h ${r} min`;
}

const PERIODS = ['today', 'week', 'month'] as const;

export function ActivityTime({ data }: { data: ActivityResponse }) {
  const { t } = useTranslation();
  return (
    <section className={styles.root} aria-label={t('home.activity.title')} data-testid="home-activity">
      <p className={styles.title}>{t('home.activity.title')}</p>
      <div className={styles.grid}>
        {PERIODS.map((k) => {
          const p: ActivityPeriod = data[k];
          return (
            <div key={k} className={styles.cell} data-testid={`activity-${k}`}>
              <span className={styles.label}>{t(`home.activity.${k}`)}</span>
              <strong className={styles.value}>{formatAnswering(p.answering_seconds)}</strong>
              <span className={styles.meta}>{t('home.activity.answers', { count: p.answers })}</span>
              <span className={styles.meta}>
                {p.accuracy === null ? t('home.activity.noAccuracy') : t('home.activity.accuracy', { pct: Math.round(p.accuracy * 100) })}
              </span>
            </div>
          );
        })}
      </div>
      <p className={styles.note}>{t('home.activity.note')}</p>
    </section>
  );
}
