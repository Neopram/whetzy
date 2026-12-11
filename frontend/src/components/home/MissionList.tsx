import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import type { UserMissionRead } from '../../services/api';
import { ProgressBar } from '../common/ProgressBar';
import { GameIcon, StateIcon, type GameIconName } from '../common/AppIcon';
import { CountUp } from '../quiz/CountUp';
import styles from './MissionList.module.css';
import { useStillMotion } from '../../lib/useStillMotion';

interface MissionListProps {
  missions: UserMissionRead[];
  lang: 'es' | 'en';
  /** Ids completadas desde la última visita (lib/homeMoments.ts, 46.3b). */
  justDone: string[];
  /** ADR-75: bajo la tira de Hoy el título y el recuento ya están en el botón que la despliega. */
  header?: boolean;
}

/** 53.7 (lámina 1 «Hoy · misiones del día»): un icono por tipo de misión
 *  (`gamification/service.py`); el resto, la diana. */
const MISSION_ICON: Record<string, GameIconName> = {
  questions_answered: 'libro',
  correct_answers: 'diana',
  xp_earned: 'estrella',
  perfect_combo: 'rayo',
  reviews_completed: 'libro',
};

/** 47.3 (ADR-72): las misiones de hoy, cada una con su avance en cifras. Sale
 *  de Hoy con los `data-testid` de 46.12 intactos. */
export function MissionList({ missions, lang, justDone, header = true }: MissionListProps) {
  const { t } = useTranslation();
  const reduce = useStillMotion();
  const done = missions.filter((m) => m.completed).length;
  // 46.12: cuenta desde las que ya estaban completas en la foto.
  const from = justDone.length > 0 && !reduce ? done - justDone.length : undefined;

  return (
    <>
      {header && (
        <div className={styles.header}>
          <h2 className={styles.title}>
            <GameIcon name="diana" size={20} />
            {t('home.missions')}
          </h2>
          <span className={styles.badge} data-testid="missions-count" data-from={from}>
            {from === undefined ? done : <CountUp value={done} from={from} state="run" durationMs={600} />}/{missions.length}
          </span>
        </div>
      )}
      <ul className={styles.list}>
        {missions.map((m) => {
          const name = lang === 'es' ? m.mission.name_es : m.mission.name_en;
          const target = m.mission.target_value;
          const shown = Math.min(m.progress, target);
          return (
            <li key={m.mission.id} className={styles.mission} data-done={m.completed || undefined}>
              <span className={styles.icon}>
                {/* 53.7: la completada lleva el acierto, como en la lámina. */}
                {m.completed
                  ? <StateIcon name="acierto" size={26} />
                  : <GameIcon name={MISSION_ICON[m.mission.type] ?? 'diana'} size={26} />}
              </span>
              <div className={styles.info}>
                <p className={styles.name}>{name}</p>
                <div className={styles.progressRow}>
                  <ProgressBar
                    value={shown}
                    max={target}
                    label={t('a11y.progressMission', { name })}
                    color={m.completed ? 'var(--le-green)' : 'var(--le-brand)'}
                    height={8}
                  />
                  <span className={styles.count} data-testid={`mission-progress-${m.mission.id}`}>
                    {shown}/{target}
                  </span>
                </div>
              </div>
              <span className={m.completed ? styles.done : styles.xp}>
                {justDone.includes(m.mission.id) && (
                  <svg className={styles.check} viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" data-testid="mission-check">
                    <motion.path
                      d="M3 8.5 6.5 12 13 4.5"
                      initial={reduce ? false : { pathLength: 0 }}
                      animate={{ pathLength: 1 }}
                      transition={{ duration: 0.3, ease: 'easeOut' }}
                    />
                  </svg>
                )}
                {m.completed ? t('home.done') : `+${m.mission.xp_reward} XP`}
              </span>
            </li>
          );
        })}
      </ul>
    </>
  );
}
