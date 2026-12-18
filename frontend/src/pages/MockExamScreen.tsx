import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { DUR } from '../lib/motion';
import { emit as emitFx } from '../lib/feedbackFx';
import {
  ApiError,
  exams,
  type CertificatePublic,
  type CertificationAccess,
  type MockExamReport,
  type MockExamStartResponse,
  type QuestionPublic,
} from '../services/api';
import { CertificateCard } from '../components/certificate/CertificateCard';
import { ExamSitting } from '../components/exam/ExamSitting';
import { CERTIFICATION_PRICE_USD } from '../lib/plans';
import { canSell, purchaseHref } from '../lib/billing';
import { RetiredCertNotice } from '../components/common/RetiredCertNotice';
import { showToast } from '../components/common/Toast';
import { useBackGuard } from '../lib/screenHistory';
import styles from './MockExamScreen.module.css';
import { Loading } from '../components/common/Loading';
import { Button } from '../components/common/Button';
import btn from '../components/common/Button.module.css';
import { useStillMotion } from '../lib/useStillMotion';
import { IconV2, StateIcon } from '../components/common/AppIcon';

type Phase = 'intro' | 'running' | 'grading' | 'result';
/** `mock` rehearses the real exam; `certifying` is the paid sitting that can earn a certificate (38.7). */
type Mode = 'mock' | 'certifying';

interface Props {
  trackId: string;
  /** Blueprint figures shown before starting, so the learner knows what they
   *  are committing to. The server is the authority once the exam begins. */
  questionCount: number | null;
  durationMinutes: number | null;
  onExit?: () => void;
}

export function MockExamScreen({ trackId, questionCount, durationMinutes, onExit }: Props) {
  const { t, i18n } = useTranslation();
  const isSpanish = i18n.language.startsWith('es');
  // «3.000» y no «3000»: es-ES no agrupa los números de cuatro cifras por defecto.
  const credits = (n: number) => new Intl.NumberFormat(isSpanish ? 'es-ES' : 'en-US', { useGrouping: 'always' }).format(n);

  const [phase, setPhase] = useState<Phase>('intro');
  const [exam, setExam] = useState<MockExamStartResponse | null>(null);
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [report, setReport] = useState<MockExamReport | null>(null);
  // Con el examen en marcha «atrás» no sale (el reloj sigue en el servidor);
  // antes de empezar y con el resultado, sí.
  useBackGuard(() => {
    if (phase === 'running' || phase === 'grading') showToast(t('mockExam.backBlocked'), 'info');
    else onExit?.();
  });
  const [expired, setExpired] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [mode, setMode] = useState<Mode>('mock');
  const [access, setAccess] = useState<CertificationAccess | null>(null);
  // ADR-83: desbloquear con créditos. Un id por intento: reintentar no cobra dos veces.
  const [unlockRequest, setUnlockRequest] = useState(() => crypto.randomUUID());
  const [unlocking, setUnlocking] = useState(false);
  const [unlockError, setUnlockError] = useState(false);
  const [certificate, setCertificate] = useState<CertificatePublic | null>(null);

  useEffect(() => {
    let alive = true;
    exams
      .certificationAccess(trackId)
      .then((res) => alive && setAccess(res))
      // No access info means no certifying option shown — the mock still works.
      .catch(() => alive && setAccess(null));
    return () => {
      alive = false;
    };
  }, [trackId]);

  // Guards the auto-submit so a re-render at the deadline cannot fire it twice.
  const submittingRef = useRef(false);
  const progressVersionRef = useRef(0);
  const progressQueueRef = useRef<Promise<void>>(Promise.resolve());
  const answersRef = useRef(answers);
  const resumeTrackRef = useRef<string | null>(null);
  answersRef.current = answers;

  const persistProgress = useCallback((
    attemptId: string,
    nextAnswers: Record<string, number>,
    nextIndex: number,
  ) => {
    const operation = progressQueueRef.current.catch(() => undefined).then(async () => {
      const saved = await exams.saveProgress(
        attemptId,
        nextAnswers,
        nextIndex,
        progressVersionRef.current,
      );
      progressVersionRef.current = saved.progress_version;
    });
    progressQueueRef.current = operation;
    void operation.catch(() => setError(t('mockExam.errorGeneric')));
  }, [t]);

  // A page reload restores the newest active mock or certifying attempt for
  // this learner/track; the server remains authoritative for ownership/deadline.
  useEffect(() => {
    if (resumeTrackRef.current === trackId) return;
    resumeTrackRef.current = trackId;
    let alive = true;
    setPhase('grading');
    void (async () => {
      for (const candidate of ['certification', 'certifying'] as const) {
        try {
          const restored = await exams.resumeMock(trackId, candidate);
          if (!alive) return;
          setMode(candidate === 'certifying' ? 'certifying' : 'mock');
          setExam(restored);
          answersRef.current = restored.saved_answers ?? {};
          setAnswers(answersRef.current);
          setIndex(restored.current_index ?? 0);
          progressVersionRef.current = restored.progress_version ?? 0;
          progressQueueRef.current = Promise.resolve();
          submittingRef.current = false;
          setPhase('running');
          return;
        } catch (err) {
          if (!(err instanceof ApiError && err.status === 404)) {
            if (alive) {
              setError(t('mockExam.errorGeneric'));
              setPhase('intro');
            }
            return;
          }
        }
      }
      if (alive) setPhase('intro');
    })();
    return () => { alive = false; };
  }, [trackId, t]);

  const questions: QuestionPublic[] = exam?.questions ?? [];
  const current = questions[index];

  const submit = useCallback(async () => {
    if (!exam || submittingRef.current) return;
    submittingRef.current = true;
    setPhase('grading');
    try {
      await progressQueueRef.current.catch(() => undefined);
      const res = await exams.submitMock(exam.attempt_id, answersRef.current);
      setReport(res.report);
      setExpired(res.expired);
      setCertificate(res.certificate ?? null);
      setPhase('result');
    } catch {
      // Put them back in the exam rather than losing the answers.
      submittingRef.current = false;
      setPhase('running');
      setError(t('mockExam.errorGeneric'));
    }
  }, [exam, t]);

  // The countdown is derived from the server's deadline on every tick rather
  // than decremented locally: a background tab throttles timers, and a clock
  // that drifts would show time the learner does not actually have.
  useEffect(() => {
    if (phase !== 'running' || !exam) return;
    const deadline = new Date(exam.expires_at).getTime();
    const tick = () => {
      const left = Math.round((deadline - Date.now()) / 1000);
      setSecondsLeft(left);
      if (left <= 0) void submit();
    };
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, [phase, exam, submit]);

  const start = useCallback(
    async (next: Mode = mode) => {
      setError(null);
      setMode(next);
      setCertificate(null);
      setExam(null);
      setPhase('grading');
      try {
        const res = next === 'certifying' ? await exams.startCertifying(trackId) : await exams.startMock(trackId);
        setExam(res);
        answersRef.current = {};
        setAnswers({});
        setIndex(0);
        progressVersionRef.current = 0;
        progressQueueRef.current = Promise.resolve();
        submittingRef.current = false;
        setPhase('running');
      } catch (err) {
        setPhase('intro');
        setError(
          err instanceof ApiError && err.status === 402
            ? t('mockExam.certPurchaseRequired')
            : t('mockExam.errorGeneric'),
        );
      }
    },
    [mode, trackId, t],
  );

  const choose = useCallback(
    (questionId: string, option: number) => {
      const nextAnswers = { ...answersRef.current, [questionId]: option };
      answersRef.current = nextAnswers;
      setAnswers(nextAnswers);
      setError(null);
      if (exam) persistProgress(exam.attempt_id, nextAnswers, index);
    },
    [exam, index, persistProgress],
  );

  const goTo = useCallback((nextIndex: number) => {
    const bounded = Math.min(Math.max(0, nextIndex), Math.max(0, questions.length - 1));
    setIndex(bounded);
    if (exam) persistProgress(exam.attempt_id, answersRef.current, bounded);
  }, [questions.length, exam, persistProgress]);

  // 46.15 C: el resultado del servidor cierra la sesión (nivel 3), una vez.
  const reduce = useStillMotion();
  useEffect(() => {
    if (phase === 'result' && report) emitFx({ type: 'session_end' });
  }, [phase, report]);

  if (phase === 'intro' || (phase === 'grading' && !exam)) {
    return (
      <div className={styles.screen}>
        {/* 53.18 (lámina 03, decisión del dueño): «‹ Certificación» y dos tarjetas
            compactas, sin pestañas; lo largo, tras «Más información». */}
        <header className={styles.hubHead}>
          {onExit && (
            <button type="button" className={styles.back} onClick={onExit} aria-label={t('back')}>
              <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M15 5l-7 7 7 7" /></svg>
            </button>
          )}
          <p className={styles.hubTitle}>{t('mockExam.hubTitle')}</p>
        </header>
        <RetiredCertNotice trackId={trackId} />
        {error && <p className={styles.error} role="alert">{error}</p>}

        <section className={styles.examCard} data-focus="brand" aria-labelledby="mock-title">
          <IconV2 name="docs_codigo" size={72} className={styles.examIcon} />
          <div className={styles.examBody}>
            <h1 id="mock-title" className={styles.examTitle}>{t('mockExam.title')}</h1>
            {/* Sin el formato del track no se inventa ninguno (34.6). */}
            {questionCount != null && durationMinutes != null && (
              <p className={styles.format}>
                {t('mockExam.format', { count: questionCount, minutes: durationMinutes })}
              </p>
            )}
            <Button size="sm" className={styles.examCta} onClick={() => void start('mock')} disabled={phase === 'grading'}>
              {phase === 'grading' ? t('mockExam.starting') : t('mockExam.start')} <span aria-hidden="true">›</span>
            </Button>
            <p className={styles.small}>{t('trackExam.unansweredCountsWrong')}</p>
            <details className={styles.more}>
              <summary>{t('mockExam.moreInfo')}</summary>
              <p className={styles.intro}>{t('mockExam.intro')}</p>
            </details>
          </div>
        </section>

        {access && (
          <section className={`${styles.examCard} ${styles.certifying}`} aria-labelledby="certifying-title" data-testid="certifying">
            <IconV2 name="aprendizaje_medalla" size={72} className={styles.examIcon} />
            <div className={styles.examBody}>
            <h2 id="certifying-title" className={styles.examTitle}>{t('mockExam.certTitle')}</h2>
            {questionCount != null && durationMinutes != null && (
              <p className={styles.format}>
                {t('mockExam.format', { count: questionCount, minutes: durationMinutes })}
              </p>
            )}
            {/* ADR-77: en la app nativa ni precio ni compra hasta el pago de la tienda. */}
            {access.available && !access.can_start && access.paywall_enabled && canSell() && (
              <p className={styles.format}>
                {t('mockExam.certPrice', { price: isSpanish ? String(CERTIFICATION_PRICE_USD).replace('.', ',') : CERTIFICATION_PRICE_USD })}
              </p>
            )}
            {!access.available && (
              <p className={styles.intro} role="note">{t('mockExam.certUnavailable')}</p>
            )}
            {access.available && !access.can_start && access.paywall_enabled && canSell() && (
              <a className={`${btn.btn} ${btn.primary} ${btn.sm} ${btn.full}`} href={purchaseHref('certification', trackId) ?? undefined}>
                {t('mockExam.certBuy')}
              </a>
            )}
            {/* ADR-83: el mismo derecho, con créditos. Solo con el cobro encendido
                (si no, ya es gratis) y donde se vende (ADR-77). */}
            {access.available && !access.can_start && access.paywall_enabled && canSell()
              && typeof access.price_credits === 'number' && typeof access.credits_balance === 'number' && (
              <>
                <Button
                  variant="secondary" size="sm" className={styles.wide}
                  disabled={unlocking || access.credits_balance < access.price_credits}
                  onClick={async () => {
                    setUnlocking(true);
                    setUnlockError(false);
                    try {
                      setAccess(await exams.unlockCertificationWithCredits(trackId, unlockRequest));
                      setUnlockRequest(crypto.randomUUID()); // el siguiente sería otra compra
                    } catch {
                      setUnlockError(true);
                    } finally {
                      setUnlocking(false);
                    }
                  }}
                >
                  {t('producto:certification.unlockCredits', { credits: credits(access.price_credits) })}
                </Button>
                <p className={styles.intro}>
                  {access.credits_balance < access.price_credits
                    ? t('producto:certification.creditsMissing', { missing: credits(access.price_credits - access.credits_balance) })
                    : t('producto:certification.creditsBalance', { balance: credits(access.credits_balance) })}
                </p>
                {unlockError && <p className={styles.error} role="alert">{t('producto:certification.unlockError')}</p>}
              </>
            )}
            <Button
              variant="ghost" size="sm" className={styles.wide}
              onClick={() => void start('certifying')}
              disabled={phase === 'grading' || !access.can_start}
            >
              {t('mockExam.certStart')}
            </Button>
            <details className={styles.more}>
              <summary>{t('mockExam.moreInfo')}</summary>
              <p className={styles.intro}>{t('mockExam.certIntro')}</p>
            </details>
            </div>
          </section>
        )}
      </div>
    );
  }

  if (phase === 'result' && report) {
    const elapsedMinutes = Math.round(report.elapsed_seconds / 60);
    return (
      <div className={styles.screen}>
        <h1 className={styles.hubTitle}>{mode === 'certifying' ? t('mockExam.certResults') : t('mockExam.results')}</h1>

        {/* 53.18 (lámina 03, decisión del dueño): «X de Y aciertos» grande con el
            check; el % en la línea de debajo. */}
        <div className={styles.scoreHero}>
          <StateIcon name="acierto" size={72} />
          <p className={styles.scoreBig}>
            {t('mockExam.rawScore', { correct: report.correct, total: report.questions })}
          </p>
        </div>
        <p className={styles.pct}>{report.raw_pct}%</p>

        {report.passed != null && (
          <motion.p
            className={styles.note}
            role="status"
            data-testid="exam-verdict"
            data-fx={reduce ? undefined : 'reveal'}
            initial={reduce ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: DUR.response }}
          >
            <strong>{report.passed ? t('mockExam.certPassed') : t('mockExam.certFailed')}</strong>{' '}
            {isSpanish ? report.pass_note_es : report.pass_note_en}
          </motion.p>
        )}
        {certificate && <CertificateCard certificate={certificate} />}

        {expired && (
          <p className={styles.expired} role="status">
            <strong>{t('mockExam.expired')}</strong> {t('mockExam.expiredNote')}
          </p>
        )}

        {/* The engine never converts a raw percentage into the exam's scaled
            score. The note says why, in the learner's language. */}
        <p className={styles.note}>
          {isSpanish ? report.scoring_note_es : report.scoring_note_en}
        </p>

        <h2 className={styles.subtitle}>{t('mockExam.byDomain')}</h2>
        {/* El aviso de pocas preguntas, una vez encima de la lista (decisión del dueño). */}
        <p className={styles.caveat}>
          {isSpanish ? report.per_domain_caveat_es : report.per_domain_caveat_en}
          {report.per_domain.some((d) => !d.enough_questions_to_judge) && (
            <> <span className={styles.tooFew}>{t('mockExam.tooFewToJudge')}</span></>
          )}
        </p>

        <ul className={styles.domains}>
          {report.per_domain.map((domain) => (
            <li key={domain.domain_id} className={styles.domain}>
              <div className={styles.domainHead}>
                <span className={styles.domainName}>
                  {isSpanish ? domain.name_es : domain.name_en}
                </span>
                {domain.pct != null && <span className={styles.domainPct}>{domain.pct} %</span>}
                <span className={styles.domainScore}>
                  {t('mockExam.domainScore', { correct: domain.correct, total: domain.total })}
                </span>
              </div>
              <div
                className={styles.bar}
                role="progressbar"
                aria-valuenow={domain.pct ?? 0}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label={isSpanish ? domain.name_es : domain.name_en}
              >
                <div className={styles.barFill} style={{ width: `${domain.pct ?? 0}%` }} />
              </div>
              <div className={styles.domainMeta}>
                <span>{t('mockExam.domainWeight', { weight: domain.weight_pct })}</span>
              </div>
            </li>
          ))}
        </ul>

        <p className={styles.elapsed}>{t('mockExam.elapsed', { minutes: elapsedMinutes })}</p>
        <Button className={styles.wide} onClick={() => void start()}>
          {mode === 'certifying' ? t('mockExam.certRetry') : t('mockExam.retry')}
        </Button>
        {onExit && (
          <Button variant="ghost" className={styles.wide} onClick={onExit}>
            {t('back')}
          </Button>
        )}
      </div>
    );
  }

  if (!current) {
    return <div className={styles.screen}><Loading label={t('loading')} shape="card" /></div>;
  }

  return (
    <div className={styles.screen}>
      <ExamSitting
        title={t('mockExam.title')}
        questions={questions}
        index={index}
        onGo={goTo}
        answers={answers}
        onChoose={choose}
        secondsLeft={secondsLeft}
        grading={phase === 'grading'}
        error={error}
        onSubmit={() => void submit()}
      />
    </div>
  );
}
