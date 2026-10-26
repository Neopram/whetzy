import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAppStore } from '../stores/useAppStore';
import { ProgressBar } from '../components/common/ProgressBar';
import { Card } from '../components/common/Card';
import { StreakFreezeShop } from '../components/home/StreakFreezeShop';
import { StreakMilestones } from '../components/home/StreakMilestones';
import { MissionList } from '../components/home/MissionList';
import { GroupSummary, type GroupRow } from '../components/home/GroupSummary';
import { BandBar } from '../components/common/BandBar';
import { useApi } from '../hooks/useApi';
import { content as contentApi, exams, progress as progressApi, gamification } from '../services/api';
import { listVariants, listItemVariants } from '../lib/motion';
import { bandForDomain, bandForSkill, overallBand, MIN_EVIDENCE_ANSWERS, type EvidenceBand } from '../lib/evidenceBand';
import { nextLessonSkillId } from '../lib/nextStep';
import { bandMoments, missionMoments, trackMoments } from '../lib/homeMoments';
import { CountUp } from '../components/quiz/CountUp';
import { emit as emitFx } from '../lib/feedbackFx';
import { biggestLever } from '../lib/readinessLever';
import { LeverCard } from '../components/readiness/LeverCard';
import styles from './HomeScreen.module.css';
import { TrackIcon } from '../components/common/AppIcon';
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

export function HomeScreen() {
  const user = useAppStore((s) => s.user);
  const startQuiz = useAppStore((s) => s.startQuiz);
  const setScreen = useAppStore((s) => s.setScreen);
  const openProjects = useAppStore((s) => s.openProjects);
  const openTrack = useAppStore((s) => s.openTrack);
  // 43.4 (ADR-65 D6): Hoy es de la ruta activa. La banda, el siguiente paso,
  // los repasos y el resumen por dominio o módulo salen solo de ella; antes
  // mezclaban todas.
  const activeTrackId = useAppStore((s) => s.activeTrackId);
  const browseTracks = useAppStore((s) => s.browseTracks);
  const startLesson = useAppStore((s) => s.startLesson);
  const lang = user.language;
  const { t } = useTranslation();

  const dash = useApi(() => progressApi.dashboard(), []);
  const missions = useApi(() => gamification.missions(), []);
  const decaying = useApi(() => progressApi.decaying(7, 5, activeTrackId ?? undefined), [activeTrackId]);
  const skills = useApi(() => progressApi.skills(activeTrackId ?? undefined), [activeTrackId]);
  // 43.5 (ADR-65 D7): «Estudiar» abre la siguiente lección pendiente de la
  // ruta activa; solo cuando no queda ninguna, practica.
  const cur = useApi(
    () => (activeTrackId ? progressApi.curriculum(activeTrackId) : Promise.resolve(null)),
    [activeTrackId],
  );
  const curFailed = Boolean(activeTrackId) && !cur.loading && cur.error !== null;
  // 46.3c: «Tu mayor palanca» sube aquí desde Preparación. Solo hay dominios
  // de examen en una certificación: la ruta activa si lo es y, si no, la
  // certificación elegida en el onboarding (que deja activa la ruta de
  // aprendizaje). Sin ninguna de las dos no se pide nada.
  const trackList = useApi(() => contentApi.tracks(), []);
  const isCertTrack = (id: string | null) => Boolean(id && trackList.data?.find((tr) => tr.id === id)?.is_certification);
  const certTrackId = isCertTrack(activeTrackId) ? activeTrackId : isCertTrack(user.targetCertificationId) ? user.targetCertificationId : null;
  const certTrack = trackList.data?.find((tr) => tr.id === certTrackId);
  const readiness = useApi(
    () => (certTrackId ? exams.certificationReadiness(certTrackId) : Promise.resolve(null)),
    [certTrackId],
  );
  // Sin ninguna respuesta en esa certificación la palanca solo sería «el
  // dominio que más pesa», y practicar llevaría a «Empieza por la lección»
  // (needs_lesson, medido en local): lo primero sigue siendo la lección.
  const certAnswers = readiness.data?.domains.reduce((sum, d) => sum + (d.answers ?? 0), 0) ?? 0;
  const lever = readiness.data && certAnswers > 0 ? biggestLever(readiness.data.domains) : undefined;
  const nextLessonId = cur.data ? nextLessonSkillId(cur.data) : null;
  const nextLesson = cur.data?.modules.flatMap((m) => m.skills).find((s) => s.skill_id === nextLessonId);

  const activeTrack = (dash.data?.tracks ?? []).find((tr) => tr.track_id === activeTrackId);
  // Solo las rutas con algo practicado: el panel devuelve las 35, y promediar
  // sobre las que nunca se abrieron hundía el dominio a 0 % con progreso real.
  // La activa va en la cabecera, no aquí: esto son «otras rutas en curso».
  const tracks = (dash.data?.tracks ?? [])
    .filter((tr) => tr.track_id !== activeTrackId)
    .filter((tr) => tr.average_mastery > 0 || tr.skills_mastered > 0)
    .sort((a, b) => b.average_mastery - a.average_mastery);
  const shownTracks = tracks.slice(0, 5);
  const reviewsDue = dash.data?.reviews_due ?? 0;
  const streak = dash.data?.current_streak ?? user.currentStreak;

  // Elo medio real de las skills con al menos un intento (24.4). undefined
  // mientras no haya ninguna: mostrar 1500 (el arranque) sería inventarlo.
  const practicedSkills = skills.data?.filter((s) => s.attempts > 0) ?? [];
  const skillBands = practicedSkills.map(bandForSkill);
  const band = overallBand(skillBands);
  const bandCount = (b: EvidenceBand) => skillBands.filter((x) => x === b).length;
  const answers = practicedSkills.reduce((sum, s) => sum + s.attempts, 0);
  const correct = practicedSkills.reduce((sum, s) => sum + s.correct_count, 0);
  // 46.3b: lo que cambió desde la última visita se celebra una vez (foto en
  // localStorage, lib/homeMoments.ts). Sin foto previa no se celebra nada.
  const reduceMotion = useStillMotion();
  const [missionsJustDone, setMissionsJustDone] = useState<string[]>([]);
  const [groupsJustUp, setGroupsJustUp] = useState<string[]>([]);

  // Hoy por dominios (2026-10-26): una fila por dominio del examen (si la ruta
  // activa es una certificación) o por módulo (aprendizaje), con su banda, su
  // evidencia y una acción. Sustituye a «Tu territorio» (8 skills sueltas).
  const groupKind: 'domain' | 'module' = certTrackId !== null && certTrackId === activeTrackId ? 'domain' : 'module';
  const name = (o: { name_es: string; name_en: string }) => (lang === 'es' ? o.name_es : o.name_en);
  const groupRows: GroupRow[] = groupKind === 'domain'
    ? [...(readiness.data?.domains ?? [])]
      .sort((a, b) => b.weight_pct - a.weight_pct)
      .map((d) => ({
        id: d.domain_id,
        name: name(d),
        band: (d.answers ?? 0) > 0 ? bandForDomain(d) : null,
        answers: d.answers ?? 0,
        correct: d.correct ?? 0,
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
  // 46.12: rutas con más skills dominadas que en la foto, con su valor anterior.
  const [tracksFrom, setTracksFrom] = useState<Record<string, number>>({});
  useEffect(() => {
    if (!dash.data) return;
    setTracksFrom(trackMoments(user.id, dash.data.tracks.map((tr) => ({ id: tr.track_id, mastered: tr.skills_mastered }))));
  }, [dash.data, user.id]);
  useEffect(() => {
    if (!missions.data) return;
    const today = new Date().toISOString().slice(0, 10);
    const done = missionMoments(
      user.id, today, missions.data.map((m) => ({ id: m.mission.id, completed: m.completed })),
    );
    setMissionsJustDone(done);
    if (done.length > 0) emitFx({ type: 'mission' });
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

  const avgElo = practicedSkills.length > 0
    ? Math.round(practicedSkills.reduce((sum, s) => sum + s.elo_rating, 0) / practicedSkills.length)
    : undefined;

  return (
    <motion.div className={styles.screen} variants={listVariants} initial="initial" animate="animate">
      <motion.header className={styles.head} variants={listItemVariants}>
        <p className={styles.eyebrow}>{t(greetingKey())}, {user.displayName.split(' ')[0]}</p>
        <h1 className={styles.title}>{t('home.heroTitle')}</h1>
        <p className={styles.activeTrack} data-testid="home-active-track">
          {activeTrackId
            ? <span>{t('home.activeTrack', { name: activeTrack ? (lang === 'es' ? activeTrack.name_es : activeTrack.name_en) : activeTrackId })}</span>
            : <span>{t('home.noActiveTrack')}</span>}
          <Button type="button" variant="text" onClick={browseTracks}>
            {activeTrackId ? t('home.changeTrack') : t('home.chooseTrack')}
          </Button>
        </p>
      </motion.header>

      {lever && certTrackId && (
        <LeverCard
          lever={lever}
          name={lang === 'es' ? lever.name_es : lever.name_en}
          examName={certTrack ? (lang === 'es' ? certTrack.name_es : certTrack.name_en) : undefined}
          onPractice={() => startQuiz('study', 10, { trackId: certTrackId })}
        />
      )}

      {/* Preparación + siguiente paso: lo único que hay que hacer, arriba. */}
      <div className={styles.topGrid}>
        <motion.section className={styles.readiness} variants={listItemVariants} aria-label={t('home.bandTitle')}>
          <div className={styles.bandHeader}>
            <p className={styles.bandLabel}>{t('home.bandTitle')}</p>
            {/* ADR-60: el Elo es un número crudo del modelo; solo para depurar. */}
            {import.meta.env.DEV && avgElo !== undefined && (
              <span className={`${styles.badge} ${styles.eloBadge}`} title={t('home.eloHint')}>
                {t('home.eloLabel')}: {avgElo}
              </span>
            )}
          </div>
          {/* Revisión de UI del 2026-10-23: sin skills cargadas, `overallBand([])`
              es «Evidencia insuficiente»; mientras cargaban o si fallaban, un
              fallo de red se leía como un diagnóstico del alumno. Mientras carga,
              la banda guarda su sitio oculta (sin ella, al llegar los datos
              empujaba «Siguiente paso»: CLS 0,043 en esqueletos.spec) y el
              esqueleto va encima. */}
          {skills.loading && (
            <div className={styles.bandLoading} data-testid="home-band-loading">
              <Loading label={t('home.loading')} shape="line" />
            </div>
          )}
          {skills.error !== null ? (
            <>
              <p className={styles.threshold} role="alert">{t('home.bandError')}</p>
              <Button className={styles.study} onClick={skills.reload}>
                {t('home.retryBand')}
              </Button>
            </>
          ) : (
            <div className={skills.loading ? styles.bandPending : styles.bandBody} aria-hidden={skills.loading || undefined}>
              <p className={`${styles.bandName} ${styles[BAND_CLASS[band]]}`} data-testid={skills.loading ? undefined : 'home-band'}>
                {t(`bands.${band}`)}
              </p>
              <p className={styles.gaugeMeta}>
                <span className={styles.readyDot} aria-hidden="true" />
                {t('bands.evidence', { answers, correct })}
              </p>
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
            </div>
          )}
        </motion.section>

        <motion.section className={styles.next} variants={listItemVariants} aria-label={t('home.nextStep')}>
          <p className={styles.nextLabel}>{t('home.nextStep')}</p>
          <p className={styles.nextName} data-testid="home-next">
            {nextLesson
              ? t('home.nextLesson', { name: lang === 'es' ? nextLesson.name_es : nextLesson.name_en })
              : t('home.nextStudy')}
          </p>
          <p className={styles.nextHint}>
            {curFailed ? t('home.curriculumError') : nextLesson ? t('home.nextLessonHint') : t('home.nextHint')}
          </p>
          {curFailed ? (
            // Segundo §7 de 43.5: si el currículo no carga no hay forma de
            // saber la siguiente lección; lanzar un quiz entonces es lo mismo
            // que pulsar mientras carga. Se ofrece reintentar.
            <Button className={styles.study} onClick={cur.reload}>
              {t('home.retry')}
            </Button>
          ) : (
          <Button
            className={styles.study}
            // §7 de 43.5: mientras carga el currículo de la ruta activa no se
            // sabe cuál es la siguiente lección; pulsar entonces lanzaba un quiz
            // y el backend respondía `needs_lesson`. Sin ruta activa no hay
            // «siguiente lección»: decide el backend (practica si hay lección
            // vista; si no, «Empieza por la lección» → «Ir a las lecciones»).
            disabled={Boolean(activeTrackId) && cur.loading}
            onClick={() => {
              if (nextLessonId) startLesson(nextLessonId);
              else startQuiz('study', 10, activeTrackId ? { trackId: activeTrackId } : undefined);
            }}
          >
            {t('home.studyNow')}
          </Button>
          )}
        </motion.section>
      </div>

      <div className={styles.split}>
        {/* Repaso: FSRS a la vista, con el estado tranquilo cuando no toca. */}
        <motion.div variants={listItemVariants}>
          <Card className={styles.panel}>
            <h2 className={styles.cardTitle}>{t('home.reviewTitle')}</h2>
            {reviewsDue > 0 ? (
              <>
                <p className={styles.reviewCount}>
                  <strong>{reviewsDue}</strong> {t('home.reviewsPending')}
                </p>
                <Button type="button" variant="ghost" className={styles.alignStart} onClick={() => startQuiz('review', reviewsDue, activeTrackId ? { trackId: activeTrackId } : undefined)}>
                  {t('home.review')}
                </Button>
              </>
            ) : (
              // «Vuelve mañana» no casa con una lista de skills que se olvidan hoy.
              <p className={styles.muted}>
                {decaying.data && decaying.data.length > 0 ? t('home.reviewCalmDecaying') : t('home.reviewCalm')}
              </p>
            )}
            {decaying.data && decaying.data.length > 0 && (
              <div className={styles.decay}>
                <p className={styles.decayTitle}>{t('home.decayTitle')}</p>
                <p className={styles.muted}>{t('home.decaySubtitle')}</p>
                <ul className={styles.decayList}>
                  {decaying.data.map((s) => (
                    <li key={s.skill_id} className={styles.decayItem}>
                      <button
                        type="button"
                        className={styles.decayName}
                        onClick={() => startQuiz('review', 10, { skillId: s.skill_id })}
                      >
                        {lang === 'es' ? s.name_es : s.name_en}
                      </button>
                      <span className={styles.decayWhen}>
                        {s.days_until_due <= 0
                          ? t('home.decayNow')
                          : s.days_until_due === 1
                            ? t('home.decayTomorrow')
                            : t('home.decayInDays', { count: s.days_until_due })}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </Card>
        </motion.div>

        {/* Racha compacta: tres cifras con su nombre, sin cuadrícula vacía. */}
        <motion.div variants={listItemVariants}>
          <Card className={styles.panel}>
            <h2 className={styles.cardTitle}>
              {t('home.yourStreak')}: {streak} {t('home.days', { count: streak })}
            </h2>
            <div className={styles.streakStats}>
              <div className={styles.streakItem}>
                <strong>{streak}</strong>
                <span>{t('home.currentStreak')}</span>
              </div>
              <div className={styles.streakItem}>
                <strong>{dash.data?.max_streak ?? user.maxStreak}</strong>
                <span>{t('home.best')}</span>
              </div>
              <div className={styles.streakItem}>
                <strong>{user.streakFreezeAvailable}</strong>
                <span>{t('home.freezeLabel')}</span>
              </div>
            </div>
            <p className={styles.muted}>
              {t('home.freeze', { count: user.streakFreezeAvailable })} {t('home.streakKind')}
            </p>
            <StreakMilestones streak={streak} />
            <StreakFreezeShop />
          </Card>
        </motion.div>
      </div>

      {shownTracks.length > 0 && (
        <motion.section className={styles.section} variants={listItemVariants}>
          <div className={styles.cardHeader}>
            <h2 className={styles.sectionTitle}>{activeTrackId ? t('home.otherTracks') : t('home.yourTracks')}</h2>
            <Button type="button" variant="text" onClick={() => setScreen('tracks')}>
              {t('home.allTracks')} →
            </Button>
          </div>
          <div className={styles.trackList}>
            {shownTracks.map((tr) => (
              <button key={tr.track_id} type="button" className={styles.trackRow} onClick={() => openTrack(tr.track_id)}>
                <motion.span
                  className={styles.trackIcon}
                  aria-hidden="true"
                  data-testid={`track-icon-${tr.track_id}`}
                  // 46.12: un toque (tapScale) cuando la ruta sumó skills dominadas.
                  data-fx={tr.track_id in tracksFrom && !reduceMotion ? 'tap' : undefined}
                  animate={tr.track_id in tracksFrom && !reduceMotion ? { scale: [1, 0.94, 1] } : undefined}
                  transition={{ duration: 0.12, delay: 0.6 }}
                >
                  <TrackIcon trackId={tr.track_id} fallback={tr.icon} size={28} />
                </motion.span>
                <span className={styles.trackBody}>
                  <span className={styles.trackName}>{lang === 'es' ? tr.name_es : tr.name_en}</span>
                  {/* Sin ninguna dominada, una barra vacía no dice nada: basta el recuento. */}
                  {tr.skills_mastered > 0 && (
                    <ProgressBar
                      value={tr.skills_mastered}
                      max={Math.max(tr.total_skills, 1)}
                      label={lang === 'es' ? tr.name_es : tr.name_en}
                      color="var(--le-blue)"
                      height={6}
                    />
                  )}
                  <span className={styles.trackNumbers}>
                    <span
                      data-testid={`track-mastered-${tr.track_id}`}
                      data-from={tr.track_id in tracksFrom && !reduceMotion ? tracksFrom[tr.track_id] : undefined}
                    >
                      {tr.track_id in tracksFrom && !reduceMotion
                        ? <CountUp value={tr.skills_mastered} from={tracksFrom[tr.track_id]} state="run" durationMs={600} />
                        : tr.skills_mastered}
                      /{tr.total_skills} {t('home.skillsMastered')}
                    </span>
                  </span>
                </span>
              </button>
            ))}
          </div>
        </motion.section>
      )}

      {/* Sin misiones de hoy no hay nada que enseñar: una tarjeta «0/0» vacía, no. */}
      {missions.data?.length !== 0 && (
        <motion.div variants={listItemVariants}>
          <Card className={styles.panel}>
            {missions.loading && (
              <>
                <h2 className={styles.cardTitle}>{t('home.missions')}</h2>
                <Loading label={t('home.loading')} shape="line" />
              </>
            )}
            {missions.data && <MissionList missions={missions.data} lang={lang} justDone={missionsJustDone} />}
          </Card>
        </motion.div>
      )}

      {/* Por dominio o por módulo (2026-10-26): la altura a la que se decide qué practicar. */}
      {groupRows.length > 0 && (
        <motion.div variants={listItemVariants}>
          <GroupSummary
            kind={groupKind}
            rows={groupRows.map((r) => ({ ...r, justUp: groupsJustUp.includes(r.id) }))}
            onAction={onGroupAction}
          />
        </motion.div>
      )}

      <motion.section className={styles.section} variants={listItemVariants}>
        <h2 className={styles.sectionTitle}>{t('home.tools')}</h2>
        <div className={styles.tools}>
          {/* 43.7 (ADR-65 D9): el playground sale de Hoy; se abre desde la lección
              («Probar este código») y, libre, desde Rutas. */}
          <button type="button" className={styles.tool} onClick={() => openProjects(null)}>
            <span aria-hidden="true">🏗️</span>
            <span className={styles.toolName}>{t('project.title')}</span>
            <span className={styles.toolMeta}>{t('home.projectsMeta')}</span>
          </button>
        </div>
      </motion.section>
    </motion.div>
  );
}
