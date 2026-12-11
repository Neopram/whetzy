import { useState, useEffect, useCallback, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useStillMotion } from '../lib/useStillMotion';
import { DUR } from '../lib/motion';
import { emit as emitFx } from '../lib/feedbackFx';
import { useAppStore } from '../stores/useAppStore';
import { useApi } from '../hooks/useApi';
import { Button } from '../components/common/Button';
import {
  ApiError,
  duels as duelsApi,
  progress as progressApi,
  type DuelSummary,
  type DuelAnswerResponse,
  type DuelChallengeResponse,
  type DuelResultResponse,
  type DuelRivalAnswer,
  type QuestionPublic,
} from '../services/api';
import { parseQuestion } from '../lib/question';
import { showToast } from '../components/common/Toast';
import { RankingTabs } from '../components/layout/RankingTabs';
import styles from './DuelScreen.module.css';
import { Loading } from '../components/common/Loading';
import { ErrorState } from '../components/common/ErrorState';
import { ReportUserSheet } from '../components/social/ReportUserSheet';
import { ModerationButton } from '../components/social/ModerationButton';
import i18n from '../i18n';
import { useOwnBar } from '../lib/ownBar';
import { DecorPiece } from '../components/common/NeonArt';
import { SettingsPopover } from '../components/layout/SettingsPopover';

/** Los rechazos con código (bloqueo, baja de ligas del rival) en el idioma del alumno (App Store 1.2). */
function duelErrorMessage(e: unknown): string {
  if (e instanceof ApiError && i18n.exists(`producto:moderation.errors.${e.message}`)) {
    return i18n.t(`producto:moderation.errors.${e.message}`);
  }
  return e instanceof Error ? e.message : 'Error';
}

type View = 'list' | 'challenge-modal' | 'playing' | 'result';

/** Reintentos de la lista ante un fallo transitorio (red o 5xx), como el
 *  arranque de App.tsx. Un 4xx no se arregla reintentando. */
const REINTENTOS_LISTA = 2;

export function DuelScreen() {
  const language = useAppStore((s) => s.user.language);
  const currentUser = useAppStore((s) => s.user);
  const { t } = useTranslation();

  const [view, setView] = useState<View>('list');
  const [myDuels, setMyDuels] = useState<DuelSummary[]>([]);
  // App Store 1.2: a quién se reporta o bloquea, y a quién ya no se muestra.
  const [target, setTarget] = useState<{ id: string; name: string } | null>(null);
  const [hidden, setHidden] = useState<ReadonlySet<string>>(new Set());
  const [loading, setLoading] = useState(true);
  // Revisión de UI del 2026-10-23: un fallo de red salía como «no tienes duelos».
  const [loadFailed, setLoadFailed] = useState(false);
  // Nombres de habilidad: el duelo solo trae `skill_id`, y la lista enseñaba
  // «sk010102» tal cual (auditoría).
  const skills = useApi(() => progressApi.skills(), []);
  const skillName = (id: string) => {
    const s = skills.data?.find((x) => x.skill_id === id);
    return s ? (language === 'en' ? s.name_en : s.name_es) : null;
  };
  const practised = (skills.data ?? []).filter((s) => s.attempts > 0);

  // Challenge modal
  const [opponent, setOpponent] = useState('');
  const [skillId, setSkillId] = useState('');
  const [challenging, setChallenging] = useState(false);

  // Playing a duel
  const [activeDuel, setActiveDuel] = useState<DuelChallengeResponse | null>(null);
  const [qIndex, setQIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [playingDuelId, setPlayingDuelId] = useState<string | null>(null);
  const [duelResult, setDuelResult] = useState<DuelResultResponse | null>(null);
  // Partida grabada: si el rival ya jugó, tras cada respuesta se ve cómo le fue
  // a él en esa misma pregunta. Lo decide el servidor (`rival` solo llega
  // cuando el otro terminó); aquí no se adivina nada.
  const [rival, setRival] = useState<DuelRivalAnswer | null>(null);
  // 42.4: tras contestar, si acertó, cuál era la buena y por qué.
  const [feedback, setFeedback] = useState<DuelAnswerResponse | null>(null);
  const [answerError, setAnswerError] = useState(false);
  // Se reinicia con cada pregunta: antes se fijaba al montar la pantalla y el
  // tiempo de respuesta que llega al motor crecía pregunta a pregunta.
  const questionStart = useRef(Date.now());

  // Un corte de red o un 5xx en la lista dejaba el ErrorState para siempre:
  // sin «Jugar» hasta pulsar «Reintentar» (e2e/duel.spec.ts:138 falló así 2 de
  // 22 veces en el nivel 2 del 2026-10-29). Lo transitorio se reintenta solo,
  // con la pantalla de carga mientras; nunca después de desmontar.
  const reintento = useRef<ReturnType<typeof setTimeout> | null>(null);
  const montada = useRef(true);

  const fetchDuels = useCallback(async (intento = 0): Promise<void> => {
    if (reintento.current) clearTimeout(reintento.current);
    reintento.current = null;
    try {
      const data = await duelsApi.my();
      setMyDuels(data);
      setLoadFailed(false);
    } catch (e) {
      if (e instanceof ApiError && e.esTransitorio && intento < REINTENTOS_LISTA && montada.current) {
        reintento.current = setTimeout(() => { void fetchDuels(intento + 1); }, 1500 * (intento + 1));
        return;
      }
      setLoadFailed(true);
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    montada.current = true;
    fetchDuels();
    return () => {
      montada.current = false;
      if (reintento.current) clearTimeout(reintento.current);
    };
  }, [fetchDuels]);

  const startPlaying = (res: DuelChallengeResponse) => {
    // 42.5: quien vuelve a un duelo a medias sigue por la primera sin contestar.
    const answered = new Set(res.answered_question_ids ?? []);
    const next = res.questions.findIndex((x) => !answered.has(x.id));
    setActiveDuel(res);
    setQIndex(next === -1 ? 0 : next);
    setSelected(null);
    setRival(null);
    setFeedback(null);
    setAnswerError(false);
    setPlayingDuelId(res.duel_id);
    questionStart.current = Date.now();
    setView('playing');
  };

  // ── Challenge ─────────────────────────────────────────────────────────────
  const handleChallenge = async () => {
    if (!opponent.trim()) return;
    setChallenging(true);
    try {
      const res = await duelsApi.challenge({
        opponent_username: opponent.trim(),
        skill_id: skillId || undefined,
      });
      startPlaying(res);
      showToast(t('duel.challengeSent', { username: res.opponent_username }), 'success');
    } catch (e) {
      showToast(duelErrorMessage(e), 'error');
    } finally {
      setChallenging(false);
    }
  };

  // ── Playing: join existing duel ───────────────────────────────────────────
  const joinDuel = async (duel: DuelSummary) => {
    try {
      startPlaying(await duelsApi.join(duel.duel_id));
    } catch (e) {
      showToast(duelErrorMessage(e), 'error');
    }
  };

  // ── Answer ────────────────────────────────────────────────────────────────
  const handleAnswer = async (choice: number) => {
    if (!activeDuel || !playingDuelId || submitting || feedback !== null) return;
    // Once selected, only that same option can be retried. The API is
    // idempotent for a stored identical answer, including a lost response.
    if (selected !== null && selected !== choice) return;
    if (selected === null) setSelected(choice);
    setSubmitting(true);
    setAnswerError(false);
    const rt = Date.now() - questionStart.current;
    const q = activeDuel.questions[qIndex];
    try {
      const res = await duelsApi.answer(playingDuelId, {
        question_id: q.id,
        selected_index: choice,
        response_time_ms: rt,
      });
      setRival(res.rival ?? null);
      setFeedback(res);
    } catch {
      // Keep the choice on screen. The learner can retry the same option;
      // advancing is blocked until the server confirms the stored answer.
      setAnswerError(true);
    } finally {
      setSubmitting(false);
    }
  };

  const handleNext = () => {
    if (!activeDuel || feedback === null) return;
    if (qIndex + 1 < activeDuel.questions.length) {
      setQIndex((i) => i + 1);
      setSelected(null);
      setRival(null);
      setFeedback(null);
      setAnswerError(false);
      questionStart.current = Date.now();
    } else {
      setDuelResult(null);
      setView('result');
      fetchDuels();
      // Try to fetch the result immediately; 202 means opponent hasn't finished.
      if (playingDuelId) {
        duelsApi.result(playingDuelId).then(setDuelResult).catch(() => { /* 202 or network */ });
      }
    }
  };

  // ── Render ────────────────────────────────────────────────────────────────
  // 46.15 C: el resultado del servidor cierra la sesión (nivel 3), una vez.
  const reduce = useStillMotion();
  useEffect(() => {
    if (duelResult) emitFx({ type: 'session_end' });
  }, [duelResult]);

  // 53.18 (lenguaje neón): el duelo en curso es una sola tarea y pinta su propia
  // barra (✕, el rival centrado, ⚙); la de la app se oculta.
  useOwnBar(view === 'playing' && activeDuel !== null);

  if (view === 'challenge-modal') {
    return (
      <div className={styles.screen}>
        <section className={styles.panel} aria-labelledby="duel-new">
          <DecorPiece name="cubos_cristal" size={112} className={styles.piece} />
          <h1 id="duel-new" className={styles.title}>{t('duel.challengeTitle')}</h1>
          <label className={styles.field}>
            <span>{t('duel.opponentLabel')}</span>
            <input
              className={styles.input}
              placeholder={t('duel.opponentPlaceholder')}
              value={opponent}
              onChange={(e) => setOpponent(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleChallenge()}
              autoFocus
              autoComplete="off"
            />
          </label>
          <label className={styles.field}>
            <span>{t('duel.skillLabel')}</span>
            <select className={styles.input} value={skillId} onChange={(e) => setSkillId(e.target.value)}>
              <option value="">{t('duel.anySkill')}</option>
              {practised.map((s) => (
                <option key={s.skill_id} value={s.skill_id}>{language === 'en' ? s.name_en : s.name_es}</option>
              ))}
            </select>
          </label>
          <div className={styles.row}>
            <Button type="button" variant="ghost" onClick={() => setView('list')}>{t('duel.cancel')}</Button>
            <Button
              type="button"
              onClick={handleChallenge}
              disabled={challenging || !opponent.trim()}
            >
              {challenging ? t('duel.sending') : t('duel.send')}
            </Button>
          </div>
        </section>
      </div>
    );
  }

  if (view === 'playing' && activeDuel) {
    const q: QuestionPublic = activeDuel.questions[qIndex];
    const { prose, code } = parseQuestion(language === 'en' ? q.question_en : q.question_es);
    const options = (language === 'en' ? q.options_en : q.options_es) ?? [];
    const isLast = qIndex === activeDuel.questions.length - 1;

    return (
      <div className={styles.screen}>
        <div className={styles.header}>
          <div className={styles.playHead}>
            <button type="button" className={styles.closeBtn} onClick={() => { setView('list'); void fetchDuels(); }} aria-label={t('quiz.close')}>
              <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20" aria-hidden="true">
                <path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z" />
              </svg>
            </button>
            <span className={styles.vs}>{t('duel.vs', { username: activeDuel.opponent_username })}</span>
            <SettingsPopover />
          </div>
          <div className={styles.progress} aria-hidden="true">
            <span style={{ width: `${((qIndex + 1) / activeDuel.questions.length) * 100}%` }} />
          </div>
          <span className={styles.counter}>{t('duel.q')} {qIndex + 1} {t('duel.of')} {activeDuel.questions.length}</span>
        </div>

        <div className={styles.questionCard}>
          <p className={styles.questionText}>{prose}</p>
          {code && <pre className={styles.code} tabIndex={0}><code>{code}</code></pre>}

        {/* e2e/duel.spec.ts responde por `duel-option`: «el primer botón de la
            vista» dejó de ser una opción con la franja de 45.3 en el armazón. */}
        <div className={styles.options}>
          {options.map((opt, i) => (
            <button
              key={i}
              type="button"
              data-testid="duel-option"
              className={`${styles.option} ${selected === i ? styles.optionSelected : ''} ${
                feedback?.correct_index === i ? styles.optionCorrect : ''
              } ${feedback && selected === i && !feedback.correct ? styles.optionWrong : ''}`}
              onClick={() => handleAnswer(i)}
              disabled={submitting || feedback !== null || (selected !== null && selected !== i)}
              aria-busy={submitting && selected === i}
            >
              <span className={styles.letter} aria-hidden="true">{String.fromCharCode(65 + i)}</span>
              <span>{opt}</span>
            </button>
          ))}
        </div>
        </div>

        {submitting && <p className={styles.muted} role="status">{t('duel.savingAnswer')}</p>}
        {answerError && <p className={styles.muted} role="alert">{t('duel.answerNotSaved')}</p>}

        {/* Una sola región viva: el veredicto, la explicación y, si el rival ya
            jugó, cómo le fue en esta pregunta (42.4). */}
        {(feedback || rival) && (
          <div className={styles.feedback} role="status" data-testid="duel-feedback">
            {feedback && (
              <p className={feedback.correct ? styles.won : styles.lost}>
                {t(feedback.correct ? 'duel.youGotIt' : 'duel.youMissedIt')}
              </p>
            )}
            {feedback && (language === 'en' ? feedback.explanation_en : feedback.explanation_es) && (
              <p className={styles.muted}>
                {language === 'en' ? feedback.explanation_en : feedback.explanation_es}
              </p>
            )}
            {rival && (
              <p className={styles.rival} data-testid="duel-rival">
                <span className={rival.correct ? styles.won : styles.lost} aria-hidden="true">
                  {rival.correct ? '✓' : '✗'}
                </span>{' '}
                {t(rival.correct ? 'duel.rivalCorrect' : 'duel.rivalWrong', {
                  username: activeDuel.opponent_username,
                  s: (rival.response_time_ms / 1000).toLocaleString(language, { maximumFractionDigits: 1 }),
                })}
              </p>
            )}
          </div>
        )}

        {selected !== null && feedback !== null && (
          <Button type="button" onClick={handleNext}>
            {isLast ? t('duel.finish') : t('duel.next')}
          </Button>
        )}
      </div>
    );
  }

  if (view === 'result') {
    const weakSkillName = duelResult?.weak_skill_id ? skillName(duelResult.weak_skill_id) : null;
    return (
      <div className={`${styles.screen} ${styles.centered}`}>
        <DecorPiece name={duelResult && !duelResult.is_draw && duelResult.winner_id === currentUser.id ? 'pedestal_redondo' : 'cubos_cristal'} size={128} className={styles.piece} />
        <h1 className={styles.title}>{t('duel.completed')}</h1>
        {duelResult ? (
          <>
            <motion.p
              className={styles.resultOutcome}
              data-fx={reduce ? undefined : 'reveal'}
              initial={reduce ? false : { opacity: 0, scale: 0.94 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: DUR.response }}
            >
              {duelResult.is_draw
                ? t('duel.draw')
                : duelResult.winner_id === currentUser.id
                  ? t('duel.won')
                  : t('duel.lost')}
            </motion.p>
            {duelResult.weak_skill_id && (
              <p className={styles.practiceHint}>
                {t('duel.practiceHint', { skill: weakSkillName ?? duelResult.weak_skill_id })}
              </p>
            )}
          </>
        ) : (
          <p className={styles.muted}>{t('duel.waitingResult')}</p>
        )}
        <Button type="button" onClick={() => { setView('list'); fetchDuels(); }}>
          {t('duel.viewMyDuels')}
        </Button>
      </div>
    );
  }

  // List view
  return (
    <div className={styles.screen}>
      <RankingTabs />
      {/* 53.18 (lenguaje neón): título de página, la pieza 3D a la derecha y «Retar» como acción de foco. */}
      <div className={styles.listHead}>
        <div className={styles.listTitle}>
          <h1 className={styles.title}>{t('duel.title')}</h1>
          <Button type="button" onClick={() => setView('challenge-modal')}>
            {t('duel.challenge')}
          </Button>
        </div>
        <DecorPiece name="cubos_cristal" size={120} className={styles.piece} />
      </div>

      {loading ? (
        <Loading label={t('duel.loading')} shape="list" />
      ) : loadFailed ? (
        <ErrorState
          message={t('common.loadError')}
          onRetry={() => { setLoading(true); void fetchDuels(); }}
        />
      ) : myDuels.length === 0 ? (
        <div className={styles.empty}>
          <DecorPiece name="trio_cubos" size={120} className={styles.piece} />
          <p>{t('duel.noDuels')}</p>
        </div>
      ) : (
        <ul className={styles.list}>
          {myDuels.filter((duel) => !hidden.has(duel.opponent_id)).map((duel) => (
            <DuelCard
              key={duel.duel_id}
              duel={duel}
              skill={skillName(duel.skill_id)}
              currentUserId={currentUser.id}
              onPlay={duel.is_your_turn ? () => { void joinDuel(duel); } : undefined}
              onModerate={() => setTarget({ id: duel.opponent_id, name: duel.opponent_username })}
            />
          ))}
        </ul>
      )}
      <ReportUserSheet
        key={target?.id ?? 'none'}
        open={target !== null}
        user={target ?? { id: '', name: '' }}
        context="duel"
        onClose={() => setTarget(null)}
        onBlocked={(id) => setHidden((h) => new Set(h).add(id))}
      />
    </div>
  );
}

function DuelCard({
  duel,
  skill,
  currentUserId,
  onPlay,
  onModerate,
}: {
  duel: DuelSummary;
  skill: string | null;
  currentUserId: string;
  onPlay?: () => void;
  onModerate: () => void;
}) {
  const { t } = useTranslation();
  const isWinner = duel.winner_id === currentUserId;
  const isDraw = duel.status === 'completed' && !duel.winner_id;

  const statusLabel =
    duel.status === 'pending' ? t('duel.status_pending')
    : duel.status === 'in_progress' ? t('duel.status_in_progress')
    : duel.status === 'expired' ? t('duel.status_expired')
    : t('duel.status_completed');

  return (
    <li className={styles.card}>
      <span className={styles.avatar} aria-hidden="true">{duel.opponent_avatar}</span>
      <span className={styles.cardBody}>
        <span className={styles.opponent}>{duel.opponent_username}</span>
        <span className={styles.cardMeta}>{skill ? `${skill} · ` : ''}{statusLabel}</span>
      </span>
      {duel.status === 'completed' ? (
        <span className={`${styles.outcome} ${isWinner ? styles.won : ''}`}>
          {isDraw ? t('duel.draw') : isWinner ? t('duel.won') : t('duel.lost')}
          {!isDraw && duel.your_correct !== null && <b> {duel.your_correct}/5</b>}
        </span>
      ) : duel.is_your_turn ? (
        <Button type="button" variant="secondary" size="sm" onClick={onPlay}>{t('duel.play')}</Button>
      ) : (
        <span className={styles.cardMeta}>{t('duel.waiting')}</span>
      )}
      <ModerationButton name={duel.opponent_username} onClick={onModerate} />
    </li>
  );
}
