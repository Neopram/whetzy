import { useState, useEffect, useMemo, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { AnimatePresence, motion } from 'framer-motion';
import { useAppStore } from '../stores/useAppStore';
import { lessonsApi, isQuotaError, type LessonRead } from '../services/api';
import { lessonSteps, parseSource } from '../lib/lessonSteps';
import { Loading } from '../components/common/Loading';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorState } from '../components/common/ErrorState';
import styles from './LessonScreen.module.css';
import { GameIcon, StateIcon } from '../components/common/AppIcon';
import { Button } from '../components/common/Button';
import { SettingsPopover } from '../components/layout/SettingsPopover';
import { TopBarStats } from '../components/layout/TopBar';
import { useOwnBar } from '../lib/ownBar';

interface Props {
  skillId: string;
  onExit: () => void;
  onStartQuiz?: () => void;
}

export function LessonScreen({ skillId, onExit, onStartQuiz }: Props) {
  const { t } = useTranslation();
  const language = useAppStore((s) => s.user.language);
  const openPlayground = useAppStore((s) => s.openPlayground);

  const [lessons, setLessons] = useState<LessonRead[]>([]);
  const [step, setStep] = useState(0);
  const [showOutput, setShowOutput] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    setStep(0);
    lessonsApi
      .forSkill(skillId)
      .then((data) => {
        setLessons(data);
        // 43.7: de vuelta del playground, al paso del ejemplo y no al primero.
        const back = useAppStore.getState().lessonReturn;
        if (back?.skillId === skillId) {
          setStep(back.step);
          useAppStore.setState({ lessonReturn: null });
        }
      })
      .catch((e) => {
        // Free-tier daily quota (39.4/39.34): a friendly message with the
        // reset time instead of the generic load-error copy.
        if (isQuotaError(e)) {
          setError(
            t('lesson.quotaReachedLessons', {
              limit: e.detail.limit,
              time: new Date(e.detail.resets_at).toLocaleTimeString(),
            }),
          );
        } else {
          setError(t('lesson.errorLoading', 'No se pudo cargar la lección.'));
        }
      })
      .finally(() => setLoading(false));
  }, [skillId, t]);

  const steps = useMemo(() => lessonSteps(lessons, language), [lessons, language]);
  const isLast = step === steps.length - 1;
  // 53.18 (lámina 02, panel 7): la lección lleva su barra (✕, racha, XP y ⚙) y la
  // de la app se oculta, como en el quiz.
  useOwnBar(!loading && !error && steps.length > 0);
  const finish = onStartQuiz ?? onExit;

  // ← / → recorren los pasos, como los botones del pie. Con actualización
  // funcional el listener no depende de `step`: dos flechas seguidas no leen un
  // paso viejo entre que React pinta y re-engancha el listener.
  useEffect(() => {
    const last = steps.length - 1;
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLElement && e.target.closest('input, textarea')) return;
      if (e.key === 'ArrowRight') setStep((s) => Math.min(s + 1, Math.max(last, 0)));
      if (e.key === 'ArrowLeft') setStep((s) => Math.max(s - 1, 0));
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [steps.length]);

  useEffect(() => { setShowOutput(false); }, [step]);

  if (loading) {
    return (
      <div className={styles.screen}>
        <Loading label={t('lesson.loading', 'Cargando lección…')} shape="card" />
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.screen}>
        <ErrorState
          message={error}
          retryLabel={t('lesson.back', '← Volver')}
          onRetry={onExit}
        />
      </div>
    );
  }

  if (steps.length === 0) {
    return (
      <div className={styles.screen}>
        <EmptyState
          icon={<GameIcon name="libro" size={48} />}
          title={t('lesson.noContentTitle', 'Sin contenido disponible')}
          description={t('lesson.noContent', 'No hay lecciones para esta habilidad todavía.')}
          actionLabel={t('lesson.back', '← Volver')}
          onAction={onExit}
        />
      </div>
    );
  }

  const current = steps[step];
  const lesson = lessons[current.lesson];
  const title = language === 'en' ? lesson.title_en : lesson.title_es;
  const source = parseSource(lesson.source);

  return (
    <div className={styles.screen}>
      <header className={styles.header}>
        <div className={styles.barTop}>
          <button type="button" className={styles.btnClose} onClick={onExit} aria-label={t('lesson.close', 'Cerrar')}>
            ✕
          </button>
          <div className={styles.barStats}>
            <TopBarStats />
            <SettingsPopover />
          </div>
        </div>
        <div className={styles.barProgress}>
        <div
          className={styles.progress}
          role="progressbar"
          aria-label={t('lesson.stepOf', { current: step + 1, total: steps.length })}
          aria-valuenow={step + 1}
          aria-valuemin={1}
          aria-valuemax={steps.length}
        >
          {steps.map((_, i) => (
            <span key={i} className={`${styles.seg} ${i <= step ? styles.segDone : ''}`} />
          ))}
        </div>
        <span className={styles.counter} aria-hidden="true">
          {step + 1} / {steps.length}
        </span>
        </div>
      </header>

      <main className={styles.main}>
        <p className={styles.eyebrow}>
          {current.kind === 'example' ? <span aria-hidden="true">🧪</span> : <GameIcon name="bombilla" size={18} />}
          {current.kind === 'example' ? t('lesson.example') : t('lesson.concept')}
        </p>
        <h1 className={styles.title}>{title}</h1>

        <AnimatePresence mode="wait">
          <motion.section
            key={step}
            className={styles.card}
            data-kind={current.kind}
            initial={{ opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -12 }}
            transition={{ duration: 0.16 }}
            aria-live="polite"
          >
            {current.kind === 'text' ? (
              <p className={styles.body}>{current.text}</p>
            ) : (
              <>
                {/* 53.5 (lámina 2 «Lección · salida»): el ejemplo con números de
                    línea. Los pone el CSS (::before), así que no se copian ni los
                    lee el lector de pantalla. */}
                {/* 53.18 (panel 7): el código es su propia tarjeta neón, con «Copiar»
                    en su esquina. */}
                <div className={styles.codeCard}>
                  <pre className={styles.code} tabIndex={0}>
                    <code>
                      {(lesson.example_code ?? '').split('\n').map((line, i, all) => (
                        <span key={i} className={styles.line}>{line}{i < all.length - 1 ? '\n' : ''}</span>
                      ))}
                    </code>
                  </pre>
                  {lesson.example_code && <CopyCode code={lesson.example_code} />}
                </div>
                {lesson.example_code && lesson.code_runtime && (
                  // 43.7 (ADR-65 D9): el ejemplo se abre en el playground, en su runtime.
                  <Button
                    type="button"
                    variant="text"
                    size="sm"
                    className={styles.tryLink}
                    onClick={() => {
                      useAppStore.setState({ lessonReturn: { skillId, step } });
                      openPlayground({
                        runtime: lesson.code_runtime!,
                        code: lesson.example_code!,
                        skillId: lesson.skill_id,
                      });
                    }}
                  >
                    <span aria-hidden="true">▶</span> {t('lesson.tryCode')}
                  </Button>
                )}
                {lesson.example_output && (
                  showOutput ? (
                    <div className={styles.output}>
                      <span className={styles.outputLabel}>
                        <StateIcon name="acierto" size={24} />
                        {t('lesson.output')}
                      </span>
                      <pre className={styles.outputPre} tabIndex={0}>{lesson.example_output}</pre>
                    </div>
                  ) : (
                    <div className={styles.predict}>
                      <p>{t('lesson.predict')}</p>
                      <Button type="button" variant="ghost" onClick={() => setShowOutput(true)}>
                        {t('lesson.showOutput')}
                      </Button>
                    </div>
                  )
                )}
              </>
            )}
          </motion.section>
        </AnimatePresence>

        <p className={styles.source}>
          <span aria-hidden="true">🔗</span>
          <span>
            {t('lesson.source')}:{' '}
            {source.url ? (
              <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label}</a>
            ) : (
              source.label
            )}
          </span>
        </p>
      </main>

      <footer className={styles.footer}>
        <Button
          type="button"
          variant="ghost"
          onClick={() => setStep((s) => s - 1)}
          disabled={step === 0}
        >
          ← {t('lesson.prev')}
        </Button>
        {!isLast ? (
          <Button type="button" className={styles.grow} onClick={() => setStep((s) => s + 1)}>
            {t('lesson.next')} →
          </Button>
        ) : (
          <Button type="button" className={styles.grow} onClick={finish}>
            {onStartQuiz ? t('lesson.startPractice') : t('lesson.done')}
          </Button>
        )}
      </footer>
    </div>
  );
}

/**
 * 46.15 B: copiar el ejemplo. «Copiado» es texto con `role="status"`, así que
 * lo oye el lector de pantalla y se ve igual con movimiento reducido. Si el
 * navegador no deja copiar, se dice; no se finge.
 */
function CopyCode({ code }: { code: string }) {
  const { t } = useTranslation();
  const [state, setState] = useState<'idle' | 'copied' | 'failed'>('idle');
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setState('copied');
    } catch {
      setState('failed');
    }
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setState('idle'), 1500);
  };

  return (
    <div className={styles.copyRow}>
      <Button type="button" variant="ghost" size="sm" onClick={copy}>
        {t('lesson.copyCode')}
      </Button>
      <span role="status" className={styles.copyStatus}>
        {state === 'copied' ? t('lesson.copied') : state === 'failed' ? t('lesson.copyFailed') : ''}
      </span>
    </div>
  );
}
