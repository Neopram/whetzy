/**
 * La vista de examen en curso, común al simulacro, al examen certificador y al
 * examen final de ruta (design/v2, brief-msg2 §F). Antes cada pantalla
 * repetía la suya, con la pregunta en texto plano: una pregunta con bloque de
 * código salía con los ``` a la vista.
 *
 * Añade lo que pedía el brief: cuadrícula para saltar a cualquier pregunta
 * (respondida / marcada / pendiente), «Marcar para revisar» y una
 * confirmación al entregar con preguntas en blanco, que cuentan como falladas.
 */
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { DUR } from '../../lib/motion';
import type { QuestionPublic } from '../../services/api';
import { parseQuestion } from '../../lib/question';
import { formatClock } from '../../hooks/useTimedExam';
import styles from './ExamSitting.module.css';
import { Button } from '../common/Button';
import { StateIcon } from '../common/AppIcon';
import { useStillMotion } from '../../lib/useStillMotion';
import { useOwnBar } from '../../lib/ownBar';

interface Props {
  title: string;
  questions: QuestionPublic[];
  index: number;
  onGo: (index: number) => void;
  answers: Record<string, number>;
  onChoose: (questionId: string, option: number) => void;
  secondsLeft: number | null;
  grading: boolean;
  error: string | null;
  onSubmit: () => void;
}

export function ExamSitting({
  title, questions, index, onGo, answers, onChoose, secondsLeft, grading, error, onSubmit,
}: Props) {
  const { t, i18n } = useTranslation();
  const isSpanish = i18n.language.startsWith('es');
  const [flagged, setFlagged] = useState<Set<string>>(new Set());
  const [confirming, setConfirming] = useState(false);
  const reduce = useStillMotion();
  // 53.18 (lámina 03, «Simulacro»): el examen en curso lleva su barra (título y
  // reloj) y la de la app se oculta, como el quiz y la lección.
  useOwnBar(true);

  const current = questions[index];
  if (!current) return null;

  const options = (isSpanish ? current.options_es : current.options_en) ?? [];
  const { prose, code } = parseQuestion(isSpanish ? current.question_es : current.question_en);
  const unanswered = questions.filter((q) => answers[q.id] === undefined).length;
  const isLast = index === questions.length - 1;
  const isFlagged = flagged.has(current.id);
  const timeUp = secondsLeft !== null && secondsLeft <= 0;
  // Bajo cinco minutos el reloj cambia de color y además de texto: el aviso
  // no depende solo del color (línea roja 6).
  const urgent = secondsLeft !== null && secondsLeft <= 300;

  const toggleFlag = () =>
    setFlagged((prev) => {
      const next = new Set(prev);
      if (next.has(current.id)) next.delete(current.id);
      else next.add(current.id);
      return next;
    });

  const requestSubmit = () => {
    if (unanswered > 0) setConfirming(true);
    else onSubmit();
  };

  return (
    <div className={styles.sitting} data-confirming={confirming || undefined}>
      <div className={styles.bar}>
        <span className={styles.barTitle}>{title}</span>
        {/* 46.15 C: al entrar en los 5 últimos minutos el reloj late una vez (la
            `key` lo remonta solo en ese cambio). Sin sonido: avisa, no asusta. */}
        <motion.span
          key={urgent ? 'urgent' : 'calm'}
          className={urgent ? styles.clockUrgent : styles.clock}
          role="timer"
          aria-live="off"
          aria-label={t('mockExam.timeLeft')}
          data-fx={urgent && !reduce ? 'urgent' : undefined}
          animate={urgent && !reduce ? { scale: [1, 1.15, 1] } : undefined}
          transition={{ duration: DUR.response }}
        >
          <StateIcon name="reloj" size={18} />
          {timeUp ? t('mockExam.timeUp') : formatClock(secondsLeft ?? 0)}
        </motion.span>
      </div>

      {/* 53.18 (lámina 03): «Pregunta n de N» con su barra de avance debajo. */}
      <div className={styles.progressHead}>
        <span className={styles.counter}>
          {t('mockExam.question', { current: index + 1, total: questions.length })}
        </span>
        <span className={styles.track} aria-hidden="true">
          <span className={styles.trackFill} style={{ width: `${((index + 1) / questions.length) * 100}%` }} />
        </span>
      </div>

      <div className={styles.question}>
        <p className={styles.prose}>{prose}</p>
        {code && <pre className={styles.code} tabIndex={0}><code>{code}</code></pre>}
      </div>

      <div className={styles.options} role="radiogroup" aria-label={title}>
        {options.map((option, i) => {
          const selected = answers[current.id] === i;
          return (
            <button
              key={`${current.id}-${i}`}
              type="button"
              role="radio"
              aria-checked={selected}
              className={`${styles.option} ${selected ? styles.optionSelected : ''}`}
              onClick={() => onChoose(current.id, i)}
            >
              <span className={styles.letter} aria-hidden="true">{String.fromCharCode(65 + i)}</span>
              <span>{option}</span>
            </button>
          );
        })}
      </div>

      <button type="button" className={styles.flag} aria-pressed={isFlagged} onClick={toggleFlag}>
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill={isFlagged ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
          <path d="M6 3h12v18l-6-4-6 4z" />
        </svg>
        {isFlagged ? t('mockExam.flagged') : t('mockExam.flag')}
      </button>

      {error && <p className={styles.error} role="alert">{error}</p>}

      <div className={styles.nav}>
        <Button type="button" variant="ghost" className={styles.grow} onClick={() => onGo(Math.max(0, index - 1))} disabled={index === 0}>
          {t('mockExam.previous')}
        </Button>
        {!isLast ? (
          <Button type="button" className={styles.grow} onClick={() => onGo(index + 1)}>
            {t('mockExam.next')}
          </Button>
        ) : (
          <Button type="button" className={styles.grow} onClick={requestSubmit} disabled={grading}>
            {grading ? t('mockExam.finishing') : t('mockExam.finish')}
          </Button>
        )}
      </div>

      {confirming && (
        <div className={styles.confirm} role="alertdialog" aria-label={t('mockExam.confirmTitle')}>
          {/* 53.8 (lámina 3 «Confirmar»): el icono de entregar. 53.18: sustituye a la
              pregunta, con el título y las dos acciones apiladas, la principal arriba. */}
          <span className={styles.confirmIcon}><StateIcon name="entregado" size={96} /></span>
          <h2 className={styles.confirmTitle}>{t('mockExam.confirmTitle')}</h2>
          <p className={styles.confirmBody}>{t('mockExam.unansweredWarning', { count: unanswered })}</p>
          <div className={styles.confirmActions}>
            <Button type="button" full onClick={() => { setConfirming(false); onSubmit(); }}>
              {t('mockExam.submitAnyway')}
            </Button>
            <Button type="button" variant="secondary" full onClick={() => setConfirming(false)} autoFocus>
              {t('mockExam.keepAnswering')}
            </Button>
          </div>
        </div>
      )}

      {/* 53.18 (lámina 03, decisión del dueño): la cuadrícula, siempre a la vista
          (antes plegada), con el recuento debajo. */}
      <nav className={styles.navigator} aria-label={t('mockExam.overview', { answered: questions.length - unanswered, total: questions.length, flagged: flagged.size })}>
        <ol className={styles.grid}>
          {questions.map((q, i) => {
            const state = flagged.has(q.id) ? 'flagged' : answers[q.id] !== undefined ? 'answered' : 'pending';
            return (
              <li key={q.id}>
                <button
                  type="button"
                  className={`${styles.cell} ${styles[state]} ${i === index ? styles.cellCurrent : ''}`}
                  aria-current={i === index ? 'step' : undefined}
                  aria-label={t('mockExam.cellLabel', { n: i + 1, state: t(`mockExam.state_${state}`) })}
                  onClick={() => onGo(i)}
                >
                  {i + 1}
                </button>
              </li>
            );
          })}
        </ol>
        <p className={styles.summary}>
          {t('mockExam.overview', { answered: questions.length - unanswered, total: questions.length, flagged: flagged.size })}
        </p>
      </nav>

      {unanswered > 0 && !confirming && (
        <p className={styles.unanswered}>{t('mockExam.unansweredWarning', { count: unanswered })}</p>
      )}
    </div>
  );
}
