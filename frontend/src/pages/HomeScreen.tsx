import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAppStore } from '../stores/useAppStore';
import { Surface } from '../components/common/Surface';
import { MissionList } from '../components/home/MissionList';
import { GroupSummary, type GroupRow } from '../components/home/GroupSummary';
import { ActivityTime } from '../components/home/ActivityTime';
import { BandBar } from '../components/common/BandBar';
import { useApi } from '../hooks/useApi';
import { content as contentApi, exams, progress as progressApi, gamification } from '../services/api';
import { listVariants, listItemVariants } from '../lib/motion';
import { bandForDomain, bandForSkill, overallBand, MIN_EVIDENCE_ANSWERS, type EvidenceBand } from '../lib/evidenceBand';
import { bandMoments, missionMoments } from '../lib/homeMoments';
import { todayAction } from '../lib/todayAction';
import { EvidenceMarks } from '../components/common/EvidenceMarks';
import { GameIcon, IconV3, StateIcon } from '../components/common/AppIcon';
import { DecorPiece } from '../components/common/NeonArt';
import { CountUp } from '../components/quiz/CountUp';
import { emit as emitFx } from '../lib/feedbackFx';
import styles from './HomeScreen.module.css';
import { Loading } from '../components/common/Loading';
import { Button } from '../components/common/Button';
import { useStillMotion } from '../lib/useStillMotion';

// Saludo entero por clave: «Buenos» + «noches» salía «Buenos noches».
function greetingKey(): 'home.greetingMorning' | 'home.greetingAfternoon' | 'home.greetingEvening' {
  const h = new Date().getHours();
  return h < 12 ? 'home.greetingMorning' : h < 19 ? 'home.greetingAfternoon' : 'home.greetingEvening';
}

// ADR-60 / D-16: Hoy no enseña porcentajes del modelo mientras no esté
// calibrado; enseña un estado con la evidencia que lo sostiene.
const BAND_CLASS: Record<EvidenceBand, string> = {
  strong: 'dominated',
  developing: 'partial',
  insufficient: 'frontier',
};

/**
 * Hoy (ADR-75, 2026-10-26; v3, panel 40): una sola acción. «Tu preparación»
 * reúne la ruta activa y la evidencia contable; «Hoy toca» decide entre repaso,
 * palanca de la certificación, siguiente lección y práctica
 * (`lib/todayAction.ts`), con la diana de la lámina y tres métricas observables.
 * «Tu estado» lleva el detalle abierto por defecto (recuentos, barra de bandas
 * y tarjetas por dominio o módulo); racha y misiones, en una tira. Sin
 * porcentajes del modelo, sin minutos estimados y sin recompensas inventadas.
 */
export function HomeScreen() {
  const user = useAppStore((s) => s.user);
  const startQuiz = useAppStore((s) => s.startQuiz);
  // 43.4 (ADR-65 D6): Hoy es de la ruta activa. La banda, la acción y el
  // resumen por dominio o módulo salen solo de ella.
  const activeTrackId = useAppStore((s) => s.activeTrackId);
  const browseTracks = useAppStore((s) => s.browseTracks);
  const startLesson = useAppStore((s) => s.startLesson);
  const lang = user.language;
  const { t } = useTranslation();

  const dash = useApi(() => progressApi.dashboard(), []);
  const missions = useApi(() => gamification.missions(), []);
  const activity = useApi(() => progressApi.activity(), []);
  const skills = useApi(() => progressApi.skills(activeTrackId ?? undefined), [activeTrackId]);
  // 43.5 (ADR-65 D7): la siguiente lección pendiente sale del currículo de la ruta activa.
  const cur = useApi(
    () => (activeTrackId ? progressApi.curriculum(activeTrackId) : Promise.resolve(null)),
    [activeTrackId],
  );
  const curFailed = Boolean(activeTrackId) && !cur.loading && cur.error !== null;
  // 46.3c: solo hay dominios de examen en una certificación: la ruta activa si
  // lo es y, si no, la certificación elegida en el onboarding (que deja activa
  // la ruta de aprendizaje). Sin ninguna de las dos no se pide nada.
  const trackList = useApi(() => contentApi.tracks(), []);
  const isCertTrack = (id: string | null) => Boolean(id && trackList.data?.find((tr) => tr.id === id)?.is_certification);
  const certTrackId = isCertTrack(activeTrackId) ? activeTrackId : isCertTrack(user.targetCertificationId) ? user.targetCertificationId : null;
  const certTrack = trackList.data?.find((tr) => tr.id === certTrackId);
  const readiness = useApi(
    () => (certTrackId ? exams.certificationReadiness(certTrackId) : Promise.resolve(null)),
    [certTrackId],
  );

  const name = (o: { name_es: string; name_en: string }) => (lang === 'es' ? o.name_es : o.name_en);
  const activeTrack = (dash.data?.tracks ?? []).find((tr) => tr.track_id === activeTrackId);
  const trackInfo = trackList.data?.find((tr) => tr.id === activeTrackId);
  const streak = dash.data?.current_streak ?? user.currentStreak;
  const bestStreak = dash.data?.max_streak ?? user.maxStreak;

  // «Hoy toca» se decide con todas las entradas en la mano: sin las rutas no se
  // sabe cuál es la certificación y la pantalla saltaría de «lección» a «palanca».
  // `useApi` pinta un render con `loading: false` y los datos de antes cuando
  // cambian sus dependencias, y la certificación cambia justo cuando llegan las
  // rutas (el render que pasa a «decidido»): la preparación tiene que ser la suya.
  // La ruta activa sale del store, no de una petición de Hoy, así que el
  // currículo no necesita esa comprobación (verificador §7 de 48.1).
  const readinessReady = !readiness.loading
    && (certTrackId === null || readiness.error !== null || readiness.data?.track_id === certTrackId);
  const curReady = !cur.loading;
  const decided = !dash.loading && !trackList.loading && readinessReady && curReady;
  const action = todayAction({
    reviewsDue: dash.data?.reviews_due ?? 0,
    certTrackId,
    readiness: readiness.data ?? null,
    curriculum: cur.data ?? null,
  });
  // Sin currículo no se sabe cuál es la siguiente lección (43.5): solo la lección
  // y la práctica esperan a reintentar. El repaso y la palanca no dependen de él
  // (verificador §7 de 48.1).
  const blockedByCurriculum = curFailed && (action.kind === 'lesson' || action.kind === 'study');
  // ADR-80 (decisión A): con repasos vencidos, la pila dice cuáles son
  // (`GET /progress/decaying`: skill, due_at, days_until_due; no devuelve
  // cuándo se repasó por última vez, y por eso no se dice) y cada uno lleva
  // su marca de evidencia, que sale de las skills ya cargadas. Solo se pide
  // cuando toca repasar; una respuesta vacía deja la pila sin pintar.
  const wantDue = decided && action.kind === 'review';
  const due = useApi(
    () => (wantDue
      ? Promise.resolve(progressApi.decaying(0, 10, activeTrackId ?? undefined)).then((list) => list ?? [])
      : Promise.resolve(null)),
    [wantDue, activeTrackId],
  );
  const dueList = (due.data ?? []).filter((s) => s.days_until_due <= 0);
  const skillById = new Map((skills.data ?? []).map((s) => [s.skill_id, s]));
  // 53.18 (decisión del dueño, lámina 00): sin la línea «Después» de ADR-80.
  // La llama (ADR-80): encendida si la actividad de hoy ya cuenta para la racha
  // (`last_active` del panel, en fecha UTC, como el día del servidor).
  const todayUtc = new Date().toISOString().slice(0, 10);
  const lit = (dash.data?.last_active ?? '').slice(0, 10) === todayUtc;
  const today = (() => {
    switch (action.kind) {
      case 'review':
        return {
          title: t('home.todayReviewTitle', { count: action.count }),
          why: t('home.todayReviewWhy'),
          label: t('home.todayReview', { count: action.count }),
          run: () => startQuiz('review', action.count, activeTrackId ? { trackId: activeTrackId } : undefined),
        };
      case 'lever': {
        const domainName = name(action.domain);
        // La certificación no es la ruta activa: la acción dice cuál es.
        const examName = certTrack && certTrackId !== activeTrackId ? ` · ${name(certTrack)}` : '';
        return {
          title: `${domainName}${examName}`,
          why: t('readiness.leverBody', { name: domainName, weight: action.domain.weight_pct, band: t(`bands.${bandForDomain(action.domain)}`) }),
          label: t('home.todayPractice', { name: domainName }),
          run: () => startQuiz('study', 10, { trackId: action.trackId, domainId: action.domain.domain_id }),
        };
      }
      case 'lesson':
        return {
          title: t('home.nextLesson', { name: name(action.skill) }),
          why: t('home.nextLessonHint'),
          label: t('home.studyNow'),
          run: () => startLesson(action.skillId),
        };
      default:
        return {
          title: t('home.nextStudy'),
          why: t('home.nextHint'),
          label: t('home.studyNow'),
          run: () => startQuiz('study', 10, activeTrackId ? { trackId: activeTrackId } : undefined),
        };
    }
  })();

  // Skills con al menos un intento: de ahí salen la banda y la evidencia de «Tu estado».
  const practicedSkills = skills.data?.filter((s) => s.attempts > 0) ?? [];
  const skillBands = practicedSkills.map(bandForSkill);
  const band = overallBand(skillBands);
  const bandCount = (b: EvidenceBand) => skillBands.filter((x) => x === b).length;
  const answers = practicedSkills.reduce((sum, s) => sum + s.attempts, 0);
  const correct = practicedSkills.reduce((sum, s) => sum + s.correct_count, 0);
  const incorrect = answers - correct;
  const evidenceReady = !skills.loading && skills.error === null;
  // 46.3b: lo que cambió desde la última visita se celebra una vez (foto en
  // localStorage, lib/homeMoments.ts). Sin foto previa no se celebra nada.
  const reduceMotion = useStillMotion();
  const [missionsJustDone, setMissionsJustDone] = useState<string[]>([]);
  const [groupsJustUp, setGroupsJustUp] = useState<string[]>([]);
  // 53.22 (panel 40): a ancho de escritorio, el progreso por dominio ya viene abierto; en móvil, plegado.
  // Decisión del dueño (2026-11-02): «Tu estado» va desplegado por defecto también en móvil.
  const [stateOpen, setStateOpen] = useState(true);
  const [missionsOpen, setMissionsOpen] = useState(false);

  // Hoy por dominios (2026-10-26): una fila por dominio del examen (si la ruta
  // activa es una certificación) o por módulo (aprendizaje), con su banda, su
  // evidencia y una acción. Desde ADR-75 van dentro del detalle de «Tu estado».
  const groupKind: 'domain' | 'module' = certTrackId !== null && certTrackId === activeTrackId ? 'domain' : 'module';
  const groupRows: GroupRow[] = groupKind === 'domain'
    ? [...(readiness.data?.domains ?? [])]
      .sort((a, b) => b.weight_pct - a.weight_pct)
      .map((d) => ({
        id: d.domain_id,
        name: name(d),
        band: (d.answers ?? 0) > 0 ? bandForDomain(d) : null,
        answers: d.answers ?? 0,
        correct: d.correct ?? 0,
        practice: d.practice_answers ?? 0,
        weight: d.weight_pct,
        assessed: d.skills_assessed,
        total: d.skills_total,
        action: 'practice',
      }))
    : (cur.data?.modules ?? []).map((m) => {
      const practiced = m.skills.filter((s) => s.attempts > 0);
      const locked = m.status === 'locked';
      const prerequisite = cur.data?.modules.find((p) => p.id === m.prerequisite_id);
      return {
        id: m.id,
        name: name(m),
        band: practiced.length > 0 ? overallBand(practiced.map(bandForSkill)) : null,
        answers: practiced.reduce((sum, s) => sum + s.attempts, 0),
        correct: practiced.reduce((sum, s) => sum + s.correct_count, 0),
        practice: practiced.reduce((sum, s) => sum + (s.practice_attempts ?? s.attempts), 0),
        locked,
        lockReason: locked ? (prerequisite ? t('tracks.unlockWith', { name: name(prerequisite) }) : t('tracks.lockNote')) : undefined,
        // Sin ninguna lección vista en el módulo, lo primero sigue siendo la lección (43.5).
        action: locked ? null : m.skills.some((s) => s.lesson_seen) ? 'practice' : 'lesson',
      };
    });
  const groupKey = groupRows.map((r) => `${r.id}:${r.band ?? '-'}`).join('|');
  const onGroupAction = (row: GroupRow) => {
    if (!activeTrackId) return;
    if (row.action === 'lesson') {
      const m = cur.data?.modules.find((x) => x.id === row.id);
      const first = m?.skills.find((s) => !s.lesson_seen) ?? m?.skills[0];
      if (first) startLesson(first.skill_id);
      return;
    }
    startQuiz('study', 10, groupKind === 'domain' ? { trackId: activeTrackId, domainId: row.id } : { trackId: activeTrackId, moduleId: row.id });
  };

  // D3 (v3): solo métricas observables. Los grupos por debajo de 7 respuestas,
  // los repasos que vencen y las skills con práctica sobre el total de la ruta.
  const pendingGroups = groupRows.filter((r) => r.answers < MIN_EVIDENCE_ANSWERS).length;
  const assessedTotal = groupKind === 'domain'
    ? (readiness.data?.domains ?? []).reduce(
      (acc, d) => ({ assessed: acc.assessed + d.skills_assessed, total: acc.total + d.skills_total }),
      { assessed: 0, total: 0 },
    )
    : (cur.data?.modules ?? []).reduce(
      (acc, m) => ({
        assessed: acc.assessed + m.skills.filter((s) => s.attempts > 0).length,
        total: acc.total + m.skills.length,
      }),
      { assessed: 0, total: 0 },
    );
  const reviewsDue = dash.data?.reviews_due ?? null;
  const hasQuickMetrics = groupRows.length > 0 || reviewsDue !== null || assessedTotal.total > 0;

  useEffect(() => {
    if (!missions.data) return;
    const today = new Date().toISOString().slice(0, 10);
    const done = missionMoments(
      user.id, today, missions.data.map((m) => ({ id: m.mission.id, completed: m.completed })),
    );
    setMissionsJustDone(done);
    if (done.length > 0) {
      emitFx({ type: 'mission' });
      // El check que se dibuja (46.3b) tiene que verse: la lista se abre sola esa vez.
      setMissionsOpen(true);
    }
  }, [missions.data, user.id]);
  useEffect(() => {
    // La foto es por grupo (dominio o módulo); solo los que tienen banda, como
    // antes solo las skills con respuestas. La foto antigua por skill no cuenta.
    const withBand = groupRows.filter((r) => r.band !== null).map((r) => ({ id: r.id, band: r.band as EvidenceBand }));
    if (withBand.length === 0) return;
    const up = bandMoments(user.id, withBand);
    setGroupsJustUp(up);
    // 47.3 (ADR-72): un grupo que subió de banda desde la última visita suena una vez.
    if (up.length > 0) emitFx({ type: 'unlock' });
    // `groupKey` resume ids y bandas: las filas se recalculan en cada render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groupKey, user.id]);

  // Sin misiones de hoy (o sin respuesta) no hay nada que enseñar: ni tarjeta vacía ni «0/0».
  const missionList = missions.data && missions.data.length > 0 ? missions.data : null;
  const missionsDone = missionList ? missionList.filter((m) => m.completed).length : 0;
  // 46.12: cuenta desde las que ya estaban completas en la foto.
  const missionsFrom = missionsJustDone.length > 0 && !reduceMotion ? missionsDone - missionsJustDone.length : undefined;

  return (
    <motion.div className={styles.screen} variants={listVariants} initial="initial" animate="animate">
      <motion.header className={styles.head} variants={listItemVariants}>
        {/* 53.4 (ADR-86 #6): la pieza 3D de la lámina maestra junto al título. Decorativa. */}
        <DecorPiece name="bloque_cubos" size={120} className={styles.decor} />
        {/* 53.18 (lámina 00, ADR-88): el saludo en blanco y en frase, no en rótulo. */}
        <div className={styles.prepEyebrow}>
          <p className={styles.eyebrow}>{t('home.heroTitle')}</p>
          {evidenceReady && (
            <p className={styles.prepBand} data-band={band} data-testid="home-prep-band">{t(`bands.${band}`)}</p>
          )}
        </div>
        <h1 className={styles.title}>
          {t(greetingKey())}, <span className={styles.titleName}>{user.displayName.split(' ')[0]}</span>
        </h1>
        <p className={styles.trackName} data-testid="home-active-track">
          {activeTrackId
            ? <span>{t('home.activeTrack', { name: activeTrack ? name(activeTrack) : activeTrackId })}</span>
            : <span>{t('home.noActiveTrack')}</span>}
          <Button type="button" variant="text" onClick={browseTracks}>
            {activeTrackId ? t('home.changeTrack') : t('home.chooseTrack')}
          </Button>
        </p>
        <p className={styles.trackMeta}>
          {trackInfo
            ? trackInfo.is_certification
              ? (trackInfo.cert_provider
                ? t('home.trackCertMeta', { provider: trackInfo.cert_provider })
                : t('home.trackCertification'))
              : t('home.trackLearning')
            : null}
        </p>
        {/* Evidencia contable de la ruta: respuestas, aciertos y fallos. Sin el
            «% de acierto» que pedía la lámina (ADR-60 / D2). */}
        <div className={styles.prepEvidence} data-ready={evidenceReady || undefined} aria-hidden={!evidenceReady || undefined}>
          <div className={styles.prepStats}>
            <div className={styles.prepAnswers}>
              <strong>{answers}</strong>
              <span>{t('home.answersUnit', { count: answers })}</span>
            </div>
            <div className={styles.prepBreakdown}>
              <p><strong>{correct}</strong> {t('home.correctUnit', { count: correct })}</p>
              <p><strong>{incorrect}</strong> {t('home.incorrectUnit', { count: incorrect })}</p>
            </div>
          </div>
          {answers > 0 && (
            <div className={styles.accuracyTrack} aria-hidden="true">
              <span style={{ inlineSize: `${Math.round((correct / answers) * 100)}%` }} />
            </div>
          )}
        </div>
        <p className={styles.disclaimer}>{t('home.evidenceDisclaimer')}</p>
      </motion.header>

      {/* Una sola acción. Mientras se decide, el bloque guarda su sitio oculto
          (patrón de la banda, 2026-10-23: sin ello el contenido empujaba lo de
          abajo al llegar; hoy-47 mide CLS < 0,01) y el esqueleto va encima. */}
      <motion.section
        className={styles.today}
        variants={listItemVariants}
        aria-label={t('home.today')}
        data-testid={decided ? 'home-today' : undefined}
        data-kind={decided ? action.kind : undefined}
        data-focus="brand"
      >
        <DecorPiece name="diana" size={160} className={styles.todayDecor} />
        {!decided && (
          <div className={styles.todayLoading} data-testid="home-today-loading">
            <Loading label={t('home.loading')} shape="line" />
          </div>
        )}
        <div className={decided ? styles.todayBody : styles.todayPending} aria-hidden={!decided || undefined}>
          <div className={styles.todayMain}>
            <p className={styles.nextLabel}><StateIcon name="calendario" size={20} />{t('home.today')}</p>
            <p className={styles.nextName} data-testid="home-next">{today.title}</p>
            <p className={styles.nextHint}>{blockedByCurriculum ? t('home.curriculumError') : today.why}</p>
            {action.kind === 'review' && (
              <div className={styles.reviewStack} data-testid="home-review-stack">
                {dueList.length > 0 && (
                  <ul className={styles.stackList} aria-label={t('home.reviewStack')}>
                    {dueList.map((s) => {
                      const sk = skillById.get(s.skill_id);
                      return (
                        <li key={s.skill_id} className={styles.stackItem} data-overdue={s.days_until_due < 0 || undefined}>
                          <span className={styles.stackName}>{name(s)}</span>
                          <span className={styles.stackDue}>
                            {s.days_until_due < 0 ? t('home.overdueDays', { count: -s.days_until_due }) : t('home.dueToday')}
                          </span>
                          {sk && sk.attempts > 0 && (
                            <EvidenceMarks attempts={sk.attempts} correct={sk.correct_count} practice={sk.practice_attempts} band={bandForSkill(sk)} size="sm" className={styles.stackMarks} />
                          )}
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            )}
            {blockedByCurriculum ? (
              // Segundo §7 de 43.5: si el currículo no carga no hay forma de saber
              // la siguiente lección; lanzar un quiz entonces es lo mismo que
              // pulsar mientras carga. Se ofrece reintentar.
              <Button className={styles.study} onClick={cur.reload}>
                {t('home.retry')}
              </Button>
            ) : (
              <Button className={styles.study} disabled={!decided} onClick={today.run}>
                {today.label}
              </Button>
            )}
          </div>
          {decided && hasQuickMetrics && (
            <div className={styles.quickMetrics} data-testid="home-quick">
              {groupRows.length > 0 && (
                <div className={styles.quickMetric}>
                  <span className={styles.quickIcon}><IconV3 name={groupKind === 'domain' ? 'ruta_objetivo' : 'contenido_leccion'} size={22} /></span>
                  <span>
                    <strong>{pendingGroups}</strong>{' '}
                    {t(groupKind === 'domain' ? 'home.quickPendingDomains' : 'home.quickPendingModules', { count: pendingGroups })}
                  </span>
                </div>
              )}
              {reviewsDue !== null && (
                <div className={styles.quickMetric}>
                  <span className={styles.quickIcon}><StateIcon name="calendario" size={22} /></span>
                  <span>
                    <strong>{reviewsDue}</strong>{' '}
                    {t('home.quickReviews', { count: reviewsDue })}
                  </span>
                </div>
              )}
              {assessedTotal.total > 0 && (
                <div className={styles.quickMetric}>
                  <span className={styles.quickIcon}><IconV3 name="ruta_habilidad" size={22} /></span>
                  <span>
                    <strong>{assessedTotal.assessed}/{assessedTotal.total}</strong>{' '}
                    {t('home.quickSkills')}
                  </span>
                </div>
              )}
            </div>
          )}
        </div>
      </motion.section>

      {/* Tu estado: una línea; el detalle (recuentos, barra y filas por dominio o módulo) se despliega. */}
      <motion.section className={styles.state} variants={listItemVariants} aria-label={t('home.bandTitle')} data-testid="home-state">
        {/* 53.18 (lámina 00, decisión del dueño): compacta y sin Elo. Rótulo y estado en
            píldora en una fila; la evidencia, con su icono, debajo; la flecha despliega el detalle. */}
        <div className={styles.stateLine}>
          <div className={styles.stateTitle}>
            <span className={styles.stateIcon}><IconV3 name="estado_progreso" size={26} /></span>
            <p className={styles.bandLabel}>{t('home.bandTitle')}</p>
          </div>
          {/* Revisión de UI del 2026-10-23: sin skills cargadas, `overallBand([])`
              es «Evidencia insuficiente»; mientras cargaban o si fallaban, un
              fallo de red se leía como un diagnóstico del alumno. */}
          {skills.loading && (
            <div className={styles.bandLoading} data-testid="home-band-loading">
              <Loading label={t('home.loading')} shape="line" />
            </div>
          )}
          {skills.error !== null ? (
            <div className={styles.bandError}>
              <p className={styles.threshold} role="alert">{t('home.bandError')}</p>
              <Button onClick={skills.reload}>{t('home.retryBand')}</Button>
            </div>
          ) : (
            <div className={skills.loading ? styles.bandPending : styles.bandBody} aria-hidden={skills.loading || undefined}>
              <p className={`${styles.bandName} ${styles[BAND_CLASS[band]]}`} data-testid={skills.loading ? undefined : 'home-band'}>
                {t(`bands.${band}`)}
              </p>
              <p className={styles.gaugeMeta}>
                <StateIcon name="calendario" size={22} />
                {t('bands.evidence', { answers, correct })}
              </p>
            </div>
          )}
          <Button
            type="button"
            variant="text"
            className={styles.stateToggle}
            aria-expanded={stateOpen}
            aria-controls="home-state-detail"
            aria-label={stateOpen ? t('home.stateLess') : t('home.stateMore')}
            data-open={stateOpen || undefined}
            onClick={() => setStateOpen((o) => !o)}
          >
            <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
          </Button>
        </div>
        {stateOpen && (
          <div id="home-state-detail" className={styles.stateDetail}>
            <p className={styles.threshold}>
              {band === 'insufficient'
                // Aquí se suman las respuestas de todas las skills: «menos de 7
                // respuestas» contradecía un total de 40. Lo que falta es por skill.
                ? t('bands.why.insufficientPerSkill', { n: MIN_EVIDENCE_ANSWERS })
                : t('home.bandCounts', {
                  strong: bandCount('strong'),
                  developing: bandCount('developing'),
                  insufficient: bandCount('insufficient'),
                })}
            </p>
            {/* 47.3: los mismos recuentos, a la vista (ADR-60: sin porcentajes). */}
            {skillBands.length > 0 && (
              <BandBar
                className={styles.bandBar}
                strong={bandCount('strong')}
                developing={bandCount('developing')}
                insufficient={bandCount('insufficient')}
              />
            )}
            {activity.data && <ActivityTime data={activity.data} />}
            {groupRows.length > 0 && (
              <GroupSummary
                variant="card"
                kind={groupKind}
                rows={groupRows.map((r) => ({ ...r, justUp: groupsJustUp.includes(r.id) }))}
                onAction={onGroupAction}
              />
            )}
          </div>
        )}
      </motion.section>

      {/* Racha y misiones en una tira; la lista de misiones se despliega. */}
      <motion.section className={styles.strip} variants={listItemVariants} aria-label={t('home.stripTitle')}>
        <p className={styles.streakLine} data-testid="home-flame" data-lit={lit || undefined}>
          {/* La llama (ADR-80): apagada hasta la primera respuesta del día, encendida después. */}
          <GameIcon name="racha" size={40} className={styles.flame} />
          <span className={styles.streakBody}>
            <strong className={styles.streakValue}>{t('home.yourStreak')}: {streak} {t('home.days', { count: streak })}</strong>
            <span className={styles.muted}>
              {t('home.best')}: {bestStreak}{' · '}{t('home.freezeLabel')}: {user.streakFreezeAvailable}
            </span>
            <span className={styles.streakHint}>{t('home.streakHint')}</span>
            <span className={styles.flameState}>{dash.data ? (lit ? t('home.streakOn') : t('home.streakOff')) : ''}</span>
          </span>
        </p>
        {missionList && (
          <button
            type="button"
            className={styles.missionsToggle}
            aria-expanded={missionsOpen}
            aria-controls="home-missions"
            onClick={() => setMissionsOpen((o) => !o)}
          >
            {t('home.missions')}
            <span className={styles.badge} data-testid="missions-count" data-from={missionsFrom}>
              {missionsFrom === undefined
                ? missionsDone
                : <CountUp value={missionsDone} from={missionsFrom} state="run" durationMs={600} />}
              /{missionList.length}
            </span>
          </button>
        )}
      </motion.section>

      {missionList && missionsOpen && (
        <motion.div variants={listItemVariants} id="home-missions">
          <Surface className={styles.panel}>
            <MissionList missions={missionList} lang={lang} justDone={missionsJustDone} header={false} />
          </Surface>
        </motion.div>
      )}
    </motion.div>
  );
}
