import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAppStore } from '../stores/useAppStore';
import { useApi } from '../hooks/useApi';
import { content as contentApi, progress as progressApi } from '../services/api';
import { listVariants, listItemVariants } from '../lib/motion';
import { GameIcon, type GameIconName } from '../components/common/AppIcon';
import styles from './PracticeScreen.module.css';

interface Mode {
  id: string;
  icon: GameIconName;
  title: string;
  meta: string;
  disabled?: boolean;
  onClick: () => void;
}

/** 47.5 (ADR-72): la pestaña Practicar. Antes lanzaba una sesión adaptativa sin
 *  preguntar; ahora enseña los modos que existen y lo que cada uno hará. */
export function PracticeScreen() {
  const { t } = useTranslation();
  const startQuiz = useAppStore((s) => s.startQuiz);
  const startMockExam = useAppStore((s) => s.startMockExam);
  const setScreen = useAppStore((s) => s.setScreen);
  const activeTrackId = useAppStore((s) => s.activeTrackId);
  const targetCertificationId = useAppStore((s) => s.user.targetCertificationId);

  const dash = useApi(() => progressApi.dashboard(), []);
  const trackList = useApi(() => contentApi.tracks(), []);
  const reviewsDue = dash.data?.reviews_due ?? 0;
  const scope = activeTrackId ? { trackId: activeTrackId } : undefined;
  // El simulacro necesita una certificación con formato de examen: la ruta
  // activa si lo es y, si no, la elegida en el onboarding (como en Hoy).
  const catalog = Array.isArray(trackList.data) ? trackList.data : [];
  const cert = [activeTrackId, targetCertificationId]
    .map((id) => catalog.find((tr) => tr.id === id))
    .find((tr) => tr?.is_certification && tr.exam_question_count && tr.exam_duration_minutes);

  const modes: Mode[] = [
    {
      id: 'adaptive',
      // 53.7: la diana de la maestra (antes, el cerebro).
      icon: 'diana',
      title: t('producto:practice.adaptive'),
      meta: t('producto:practice.adaptiveMeta'),
      onClick: () => startQuiz('study', 10, scope),
    },
    {
      id: 'review',
      icon: 'libro',
      title: t('producto:practice.review'),
      // Sin el panel no se sabe cuántas tocan: ni «Al día» ni un 0 inventado.
      meta: dash.loading ? t('producto:practice.reviewLoading')
        : dash.error ? t('producto:practice.reviewUnknown')
        : reviewsDue > 0 ? t('producto:practice.reviewDue', { count: reviewsDue }) : t('producto:practice.reviewNone'),
      disabled: dash.loading || !!dash.error || reviewsDue === 0,
      onClick: () => startQuiz('review', reviewsDue, scope),
    },
    ...(cert ? [{
      id: 'mock',
      icon: 'simulacro' as const,
      title: t('mockExam.title'),
      meta: t('mockExam.format', { count: cert.exam_question_count, minutes: cert.exam_duration_minutes }),
      onClick: () => startMockExam(cert.id, cert.exam_question_count ?? null, cert.exam_duration_minutes ?? null),
    }] : []),
    {
      id: 'duel',
      icon: 'duelo',
      title: t('producto:practice.duel'),
      meta: t('producto:practice.duelMeta'),
      onClick: () => setScreen('duels'),
    },
  ];

  return (
    <motion.div className={styles.screen} variants={listVariants} initial="initial" animate="animate">
      <motion.header className={styles.head} variants={listItemVariants}>
        <h1 className={styles.title}>{t('producto:practice.title')}</h1>
        <p className={styles.subtitle}>{t('producto:practice.subtitle')}</p>
      </motion.header>
      <ul className={styles.modes}>
        {modes.map((m) => (
          <motion.li key={m.id} variants={listItemVariants}>
            <button
              type="button"
              className={styles.mode}
              data-mode={m.id}
              // 52.3.5 (ADR-82): la práctica adaptativa es la pieza de foco.
              {...(m.id === 'adaptive' ? { 'data-focus': 'brand' } : {})}
              disabled={m.disabled}
              aria-label={`${m.title}. ${m.meta}`}
              onClick={m.onClick}
            >
              <span className={styles.icon}><GameIcon name={m.icon} size={60} /></span>
              <span className={styles.text}>
                <span className={styles.modeTitle}>{m.title}</span>
                <span className={styles.meta}>{m.meta}</span>
              </span>
              <svg className={styles.go} viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
                <path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </button>
          </motion.li>
        ))}
      </ul>
    </motion.div>
  );
}
