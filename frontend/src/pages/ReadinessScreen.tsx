import { DecorPiece } from '../components/common/NeonArt';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { listItemVariants, listVariants } from '../lib/motion';
import { useAppStore } from '../stores/useAppStore';
import { useApi } from '../hooks/useApi';
import { bandForDomain, examBand, MIN_EVIDENCE_ANSWERS } from '../lib/evidenceBand';
import { ExamMap } from '../components/readiness/ExamMap';
import { EvidenceMarks } from '../components/common/EvidenceMarks';
import { RingGauge } from '../components/common/RingGauge';
import { content as contentApi, exams, type CertificationReadiness, type DomainReadiness, type TrackRead } from '../services/api';
import { RetiredCertNotice } from '../components/common/RetiredCertNotice';
import { LeverCard } from '../components/readiness/LeverCard';
import { biggestLever } from '../lib/readinessLever';
import styles from './ReadinessScreen.module.css';
import { Loading } from '../components/common/Loading';
import { Button } from '../components/common/Button';
import { useStillMotion } from '../lib/useStillMotion';

interface Props {
  trackId: string;
  onExit: () => void;
}

export function ReadinessScreen({ trackId, onExit }: Props) {
  const { t } = useTranslation();
  const reduce = useStillMotion();
  const lang = useAppStore((s) => s.user.language);
  const startMockExam = useAppStore((s) => s.startMockExam);
  const startQuiz = useAppStore((s) => s.startQuiz);

  const [data, setData] = useState<CertificationReadiness | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  // El formato del simulacro sale de la ruta: sin él, startMockExam caía en
  // 65 preguntas / 90 min también en PCEP (30 / 40).
  const { data: tracks } = useApi<TrackRead[]>(() => contentApi.tracks(), []);
  const track = tracks?.find((tr) => tr.id === trackId);

  useEffect(() => {
    setLoading(true);
    setError(null);
    exams
      .certificationReadiness(trackId)
      .then(setData)
      .catch(() => setError(t('readiness.errorLoading')))
      .finally(() => setLoading(false));
  }, [trackId, t]);

  if (loading) {
    return (
      <div className={styles.screen}>
        <Loading label={t('loading')} shape="card" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className={styles.screen}>
        <p className={styles.muted}>{error ?? t('readiness.errorLoading')}</p>
        <Button type="button" variant="ghost" className={styles.stack} onClick={onExit}>{t('back')}</Button>
      </div>
    );
  }

  // ADR-60 / D-16: estado con su evidencia, no porcentaje del modelo.
  const domainBands = data.domains.map(bandForDomain);
  const band = examBand(domainBands);
  const answers = data.domains.reduce((sum, d) => sum + (d.answers ?? 0), 0);
  const correct = data.domains.reduce((sum, d) => sum + (d.correct ?? 0), 0);
  const domainsReady = data.domains.filter((d) => d.ready).length;
  const domains = [...data.domains].sort((a, b) => b.weight_pct - a.weight_pct);
  const lever = biggestLever(data.domains);
  const name = (d: DomainReadiness) => (lang === 'en' ? d.name_en : d.name_es);
  // ADR-80: lo que falta, entre todos los dominios, para que cada uno tenga
  // banda (siete respuestas de práctica); el anillo se llena con las que ya hay.
  const toBand = domains.reduce((sum, d) => sum + Math.max(0, MIN_EVIDENCE_ANSWERS - (d.practice_answers ?? 0)), 0);
  const toBandMax = MIN_EVIDENCE_ANSWERS * domains.length;

  return (
    <div className={styles.screen}>
      <header className={styles.header}>
        <button type="button" className={styles.btnClose} onClick={onExit} aria-label={t('back')}>
          <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M15 5l-7 7 7 7" /></svg>
        </button>
        <div>
          <p className={styles.eyebrow}>{track ? (lang === 'en' ? track.name_en : track.name_es) : ''}</p>
          <h1 className={styles.title}>{t('readiness.title')}</h1>
        </div>
      </header>

      <RetiredCertNotice trackId={trackId} />

      {/* 52.3.4 (ADR-82): el veredicto es la pieza de foco; el mapa, aparte. */}
      <section className={styles.hero} aria-label={t('readiness.title')} data-focus="brand">
        {/* 53.18 (lenguaje neón, lámina 03): el veredicto con su pieza 3D. */}
        <DecorPiece name="escudo_medalla" size={120} className={styles.heroArt} />
        <p className={styles.eyebrow}>{t('readiness.gaugeLabel')}</p>
        <p className={`${styles.bandName} ${band === 'strong' ? styles.bandStrong : ''}`} data-testid="readiness-band">
          {t(`bands.${band}`)}
        </p>
        <p className={styles.gaugeMeta}>
          {t('bands.evidence', { answers, correct })} ·{' '}
          <strong>{domainsReady} / {data.domains.length}</strong> {t('readiness.domainsReadyShort')}
        </p>
        <p className={styles.threshold}>
          {band === 'insufficient'
            ? t('readiness.whyInsufficient', { n: MIN_EVIDENCE_ANSWERS })
            : t(`bands.why.${band}`)}
        </p>
      </section>

      <section className={styles.mapCard}>
        {/* ADR-80 (decisión B): el mapa del examen sustituye a la barra de
            recuentos de 47.4: un tramo por dominio, ancho = peso oficial,
            relleno = respuestas hacia la banda, color = la misma banda que
            cada dominio lleva abajo. La lista de abajo es el control. */}
        <p className={styles.eyebrow}>{t('producto:readiness.domainsByBand')}</p>
        <ExamMap className={styles.map} domains={domains} lang={lang === 'en' ? 'en' : 'es'} />
      </section>

      <section className={styles.unlock} aria-label={t('readiness.unlockBand')} data-testid="readiness-unlock">
        {/* 52.6a: el anillo cuenta respuestas hacia la banda de cada dominio
            (hasta 7 por dominio), nunca el modelo (ADR-60). En el centro, las que faltan. */}
        <RingGauge
          value={toBandMax - toBand}
          max={toBandMax}
          size={72}
          label={`${t('readiness.unlockBand')}: ${toBand > 0 ? t('readiness.unlockSub', { count: toBand }) : t('readiness.unlockDone')}`}
        >
          {toBand}
        </RingGauge>
        <div>
          <p className={styles.unlockTitle}>{t('readiness.unlockBand')}</p>
          <p className={styles.unlockSub}>{toBand > 0 ? t('readiness.unlockSub', { count: toBand }) : t('readiness.unlockDone')}</p>
        </div>
      </section>

      {lever && <LeverCard lever={lever} name={name(lever)} onPractice={() => startQuiz('study', 10, { trackId })} />}

      {/* 46.13: los dominios entran escalonados (plan §6.2). */}
      <motion.ul
        className={styles.domainList}
        {...(reduce ? {} : { 'data-enter': 'stagger', variants: listVariants, initial: 'initial', animate: 'animate' })}
      >
        {domains.map((d) => (
          <motion.li key={d.domain_id} className={styles.domain} variants={listItemVariants}>
            <div className={styles.domainTop}>
              <span className={styles.domainName}>{name(d)}</span>
              <span className={`${styles.badge} ${bandForDomain(d) === 'strong' ? styles.badgeReady : ''}`}>
                {t(`bands.${bandForDomain(d)}`)}
              </span>
            </div>
            <p className={styles.domainMeta}>
              <span>{t('readiness.weightOf', { n: d.weight_pct })}</span>
              <span>{t('readiness.skillsAssessed', { assessed: d.skills_assessed, total: d.skills_total })}</span>
              <b>{(d.answers ?? 0) > 0 ? t('bands.evidence', { answers: d.answers, correct: d.correct }) : t('readiness.notPractised')}</b>
            </p>
            {/* ADR-80: la marca de evidencia y, en la palanca, su etiqueta. */}
            {((d.answers ?? 0) > 0 || lever?.domain_id === d.domain_id) && (
              <div className={styles.domainMarks}>
                {(d.answers ?? 0) > 0 && <EvidenceMarks attempts={d.answers ?? 0} correct={d.correct ?? 0} practice={d.practice_answers ?? 0} band={bandForDomain(d)} />}
                {lever?.domain_id === d.domain_id && <span className={styles.leverTag} data-testid="lever-tag">{t('readiness.leverTag')}</span>}
              </div>
            )}
          </motion.li>
        ))}
      </motion.ul>

      <Button
        type="button"
        variant="ghost" className={styles.stack}
        onClick={() => {
          onExit();
          startMockExam(trackId, track?.exam_question_count ?? undefined, track?.exam_duration_minutes ?? undefined);
        }}
      >
        {t('readiness.startMock')}
        {track?.exam_question_count && track.exam_duration_minutes && (
          <span className={styles.btnMeta}>
            {t('mockExam.format', { count: track.exam_question_count, minutes: track.exam_duration_minutes })}
          </span>
        )}
      </Button>

      <p className={styles.explainer}>{t('readiness.explainer')}</p>
      {/* ADR-76: el nombre de la certificación es de su titular; Whetzy no la emite. */}
      <p className={styles.explainer}>
        {track?.cert_provider
          ? t('producto:readiness.trademarksProvider', { cert: lang === 'en' ? track.name_en : track.name_es, provider: track.cert_provider })
          : t('producto:readiness.trademarks')}
      </p>
    </div>
  );
}
