import { useState, useCallback, useEffect, useRef, lazy, Suspense } from 'react';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useStillMotion } from '../lib/useStillMotion';
import { DUR } from '../lib/motion';
import { emit as emitFx } from '../lib/feedbackFx';
import { useAppStore } from '../stores/useAppStore';
import { useApi } from '../hooks/useApi';
import { useRuntime, type RuntimeType } from '../hooks/useRuntime';
import {
  ApiError,
  projects as projectsApi,
  type ProjectStepRead,
  type ProjectSubmissionRead,
} from '../services/api';
import styles from './ProjectScreen.module.css';
import { GameIcon } from '../components/common/AppIcon';
import { Loading } from '../components/common/Loading';
import { ErrorState } from '../components/common/ErrorState';
import { Button } from '../components/common/Button';
import { DecorPiece } from '../components/common/NeonArt';
import { SettingsPopover } from '../components/layout/SettingsPopover';
import { useOwnBar } from '../lib/ownBar';

const MonacoCodeEditor = lazy(
  () => import('../components/quiz/MonacoCodeEditor').then((m) => ({ default: m.MonacoCodeEditor }))
);

const MONACO_LANG: Record<RuntimeType, string> = {
  python: 'python',
  sql: 'sql',
  js: 'javascript',
};

export function ProjectScreen() {
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);

  if (selectedSlug) {
    return <ProjectRunner slug={selectedSlug} onBack={() => setSelectedSlug(null)} />;
  }

  return <ProjectList onSelect={setSelectedSlug} />;
}

function ProjectList({ onSelect }: { onSelect: (slug: string) => void }) {
  const { t } = useTranslation();
  const lang = useAppStore((s) => s.user.language);
  const setScreen = useAppStore((s) => s.setScreen);
  // 43.6: desde el detalle de una ruta, solo los de esa ruta.
  const trackId = useAppStore((s) => s.projectsTrackId);
  const listing = useApi(() => projectsApi.list(trackId ?? undefined), [trackId]);

  const runtimeClass: Record<string, string> = {
    python: styles.runtimePython,
    sql: styles.runtimeSql,
    js: styles.runtimeJs,
  };

  return (
    <div className={styles.listScreen}>
      {/* 53.18 (lenguaje neón): «‹ Título» y la pieza 3D arriba a la derecha. */}
      <div className={styles.listHead}>
        <button className={styles.backBtn} onClick={() => setScreen('home')} aria-label={t('common.back')}><span aria-hidden="true">‹</span></button>
        <h1 className={styles.listTitle}>{t('project.title')}</h1>
        <DecorPiece name="cubos_cristal" size={96} className={styles.listPiece} />
      </div>

      {listing.loading && <Loading label={t('home.loading')} shape="line" />}

      {/* Revisión de UI del 2026-10-23: un fallo de red dejaba la pantalla en blanco. */}
      {listing.error !== null && <ErrorState message={t('common.loadError')} onRetry={listing.reload} />}

      {listing.data && listing.data.length === 0 && (
        <div className={styles.empty}>
          <DecorPiece name="cubos_cristal" size={120} />
          <p>{t('project.noProjects')}</p>
        </div>
      )}

      {listing.data?.map((p) => (
        // Era un <div> con onClick: con teclado no se podía abrir ningún proyecto.
        <motion.button
          type="button"
          key={p.id}
          className={styles.projectCard}
          onClick={() => onSelect(p.slug)}
          whileTap={{ scale: 0.98 }}
        >
          {/* Dentro de un <button> solo vale contenido en línea: <span>, no <p>/<div>. */}
          <span className={styles.projectInfo}>
            <span className={styles.projectName}>
              {lang === 'es' ? p.name_es : p.name_en}
            </span>
            <span className={styles.projectMeta}>
              <span role="img" aria-label={`${p.difficulty}/3`}>
                {Array.from({ length: Math.min(Math.max(p.difficulty, 1), 3) }, (_, k) => (
                  <GameIcon key={k} name="estrella" size={14} />
                ))}
              </span>
              {' · '}
              {p.source_license}
            </span>
          </span>
          <span className={`${styles.runtimeBadge} ${runtimeClass[p.runtime] ?? ''}`}>
            {p.runtime.toUpperCase()}
          </span>
          <span className={styles.go} aria-hidden="true">›</span>
        </motion.button>
      ))}
    </div>
  );
}

function ProjectRunner({ slug, onBack }: { slug: string; onBack: () => void }) {
  const { t } = useTranslation();
  const lang = useAppStore((s) => s.user.language);
  // 53.18 (lenguaje neón): el proyecto en marcha es de una sola tarea: barra propia.
  useOwnBar(true);

  const project = useApi(() => projectsApi.get(slug), [slug]);
  const [currentStep, setCurrentStep] = useState(0);
  const [codes, setCodes] = useState<Record<number, string>>({});
  const [output, setOutput] = useState('');
  const [error, setError] = useState('');
  const [testResult, setTestResult] = useState<'pass' | 'fail' | null>(null);
  const [testNotice, setTestNotice] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const reduce = useStillMotion();
  // 43.6 (ADR-65 D8): el progreso es el del servidor. Antes vivía solo aquí y
  // se perdía al salir; el servidor nunca se enteraba.
  const [submission, setSubmission] = useState<ProjectSubmissionRead | null>(null);
  const [syncFailed, setSyncFailed] = useState(false);
  const positioned = useRef(false);
  const outputRef = useRef<HTMLDivElement>(null);

  const runtime: RuntimeType = project.data?.runtime ?? 'python';
  const { status: runtimeStatus, runCode } = useRuntime(runtime);

  const steps = project.data?.steps ?? [];
  const step: ProjectStepRead | undefined = steps[currentStep];
  const serverStep = submission?.current_step ?? 1;
  const projectCompleted = submission?.completed ?? false;
  const isDone = (s: ProjectStepRead) => projectCompleted || s.step_number < serverStep;
  const isOpen = (s: ProjectStepRead) => projectCompleted || s.step_number <= serverStep;

  useEffect(() => {
    let alive = true;
    projectsApi
      .progress(slug)
      .catch((e: unknown) => {
        if (!(e instanceof ApiError && e.status === 404)) throw e;
        // Si otra petición lo empezó a la vez (StrictMode, dos pestañas), 409:
        // el progreso ya existe y se lee.
        return projectsApi.start(slug).catch((err: unknown) => {
          if (err instanceof ApiError && err.status === 409) return projectsApi.progress(slug);
          throw err;
        });
      })
      .then((sub) => { if (alive) setSubmission(sub); })
      .catch(() => { if (alive) setSyncFailed(true); });
    return () => { alive = false; };
  }, [slug]);

  // Se abre en el paso donde se dejó, una vez, cuando llegan los dos datos.
  useEffect(() => {
    if (positioned.current || !submission || steps.length === 0) return;
    positioned.current = true;
    const idx = steps.findIndex((s) => s.step_number === submission.current_step);
    setCurrentStep(submission.completed || idx < 0 ? steps.length - 1 : idx);
  }, [submission, steps]);

  const getCode = useCallback(
    (stepIdx: number) => {
      if (codes[stepIdx] !== undefined) return codes[stepIdx];
      const s = project.data?.steps[stepIdx];
      const saved = s ? submission?.step_code?.[String(s.step_number)] : undefined;
      return saved ?? s?.starter_code ?? '';
    },
    [codes, project.data, submission]
  );

  const handleRun = useCallback(async () => {
    if (!runCode || isRunning) return;
    setIsRunning(true);
    setOutput('');
    setError('');
    setTestResult(null);
    setTestNotice('');

    const code = getCode(currentStep);
    const result = await runCode(code, 10000);

    if (result.timedOut) {
      setError(t('playground.timedOut'));
    } else if (result.error) {
      setError(result.error);
      setOutput(result.output);
    } else {
      setOutput(result.output);
    }
    setIsRunning(false);
    outputRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [runCode, isRunning, getCode, currentStep, t]);

  const handleRunTests = useCallback(async () => {
    if (!runCode || isRunning || !step) return;
    setIsRunning(true);
    setOutput('');
    setError('');
    setTestResult(null);
    setTestNotice('');

    const userCode = getCode(currentStep);
    const testCode = step.test_code;
    const combined = `${userCode}\n\n${testCode}`;

    const result = await runCode(combined, 15000);
    const clientPassed = !result.timedOut && !result.error;

    if (result.timedOut) {
      setError(t('playground.timedOut'));
    } else if (result.error) {
      setError(result.error);
      setOutput(result.output);
    } else {
      setOutput(result.output);
    }

    if (submission && !submission.completed && step.step_number === submission.current_step) {
      // El paso actual cuenta solo si el servidor lo acepta. SQL se ejecuta
      // en el servidor; Python/JS son pruebas locales no autoritativas.
      try {
        const res = await projectsApi.submitStep(slug, step.step_number, userCode, clientPassed);
        setSubmission(res);
        setSyncFailed(false);
        if (res.step_passed) {
          setTestResult('pass');
          // 46.15 B: el acierto lo da el servidor, nunca el navegador solo.
          emitFx({ type: 'correct' });
        } else if (
          runtime !== 'sql' &&
          (res.error === 'server_verification_unavailable' || (res.error === null && !res.step_passed))
        ) {
          // Python/JS nunca se verifican en el servidor en el contrato actual.
          // También cubrimos respuestas legacy/incompletas sin código de error:
          // un false sin error no debe convertirse en «fallo del servidor».
          // La salida local es solo feedback; no desbloquea el siguiente paso.
          setTestResult(clientPassed ? 'pass' : 'fail');
          if (clientPassed) setTestNotice(t('project.localTestsUnverified'));
        } else {
          setTestResult('fail');
          if (res.timed_out) setError(t('playground.timedOut'));
          else if (res.error) setError(res.error);
          else if (clientPassed) setError(t('project.serverFailed'));
        }
      } catch {
        setSyncFailed(true);
        setTestResult(null);
      }
    } else {
      // Repasar un paso ya hecho: solo la comprobación del navegador.
      setTestResult(clientPassed ? 'pass' : 'fail');
    }
    setIsRunning(false);
    outputRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [runCode, isRunning, step, getCode, currentStep, t, submission, slug, runtime]);

  if (project.loading) {
    return (
      <div className={styles.screen}>
        <div className={styles.header}>
          <button className={styles.backBtn} onClick={onBack} aria-label={t('common.back')}><span aria-hidden="true">‹</span></button>
          <span className={styles.title} />
          <SettingsPopover />
        </div>
        <Loading label={t('home.loading')} shape="card" />
      </div>
    );
  }

  // Revisión de UI del 2026-10-23: un fallo de red decía «no encontrado».
  if (project.error !== null) {
    return (
      <div className={styles.screen}>
        <div className={styles.header}>
          <button className={styles.backBtn} onClick={onBack} aria-label={t('common.back')}><span aria-hidden="true">‹</span></button>
          <span className={styles.title} />
          <SettingsPopover />
        </div>
        <ErrorState message={t('common.loadError')} onRetry={project.reload} />
      </div>
    );
  }

  if (!project.data || !step) {
    return (
      <div className={styles.screen}>
        <div className={styles.header}>
          <button className={styles.backBtn} onClick={onBack} aria-label={t('common.back')}><span aria-hidden="true">‹</span></button>
          <span className={styles.title}>{t('project.notFound')}</span>
          <SettingsPopover />
        </div>
      </div>
    );
  }

  const totalSteps = project.data.steps.length;

  return (
    <div className={styles.screen}>
      <div className={styles.header}>
        <button className={styles.backBtn} onClick={onBack} aria-label={t('common.back')}><span aria-hidden="true">‹</span></button>
        <span className={styles.title}>
          {lang === 'es' ? project.data.name_es : project.data.name_en}
        </span>
        <span className={styles.barEnd}>
          <span className={styles.badge}>
            {steps.filter(isDone).length}/{totalSteps}
          </span>
          <SettingsPopover />
        </span>
      </div>

      {projectCompleted && (
        <div className={styles.completedBanner}>
          <DecorPiece name="escudo_medalla" size={96} />
          <span>{t('project.completed')} <GameIcon name="confeti" size={22} /></span>
          {!submission?.verified && <p className={styles.note}>{t('project.unverified')}</p>}
        </div>
      )}
      {syncFailed && <p role="alert" className={styles.errorOutput}>{t('project.syncFailed')}</p>}
      {!projectCompleted && submission && <p className={styles.note}>{t('project.saved')}</p>}
      {runtime !== 'sql' && !projectCompleted && <p className={styles.note}>{t('project.runtimeUnverified')}</p>}

      <div className={styles.stepTabs}>
        {project.data.steps.map((s, idx) => (
          <button
            key={s.id}
            className={`${styles.stepTab} ${idx === currentStep ? styles.active : ''} ${isDone(s) ? styles.completed : ''}`}
            disabled={!isOpen(s)}
            title={isOpen(s) ? undefined : t('project.lockedStep')}
            aria-label={isDone(s) ? `${idx + 1} ✓` : String(idx + 1)}
            onClick={() => {
              setCurrentStep(idx);
              setOutput('');
              setError('');
              setTestResult(null);
              setTestNotice('');
            }}
          >
            <span aria-hidden="true">{isDone(s) ? '✓' : idx + 1}</span>
          </button>
        ))}
      </div>

      <div className={styles.body}>
        <div className={styles.instructions}>
          <h2 className={styles.stepTitle}>
            {t('project.step')} {currentStep + 1}: {lang === 'es' ? step.title_es : step.title_en}
          </h2>
          <p className={styles.stepInstructions}>
            {lang === 'es' ? step.instructions_es : step.instructions_en}
          </p>
        </div>

        <div className={styles.editorArea}>
          <div className={styles.editorContainer}>
            <Suspense fallback={<div className={styles.loading}><Loading label={t('playground.loadingEditor')} shape="line" /></div>}>
              <MonacoCodeEditor
                value={getCode(currentStep)}
                onChange={(val) => setCodes((prev) => ({ ...prev, [currentStep]: val ?? '' }))}
                language={MONACO_LANG[runtime]}
              />
            </Suspense>
          </div>

          <div className={styles.controls}>
            <Button
              className={styles.grow}
              onClick={handleRun}
              disabled={isRunning || runtimeStatus !== 'ready'}
              aria-busy={isRunning}
            >
              {isRunning ? t('playground.running') : t('playground.run')}
            </Button>
            <Button
              variant="success" className={styles.grow}
              onClick={handleRunTests}
              disabled={isRunning || runtimeStatus !== 'ready'}
            >
              {t('project.runTests')}
            </Button>
          </div>

          {(output || error || testResult) && (
            <div className={styles.outputPanel} ref={outputRef}>
              {testResult === 'pass' && (
                <motion.p
                  className={styles.passOutput}
                  data-fx={reduce ? undefined : 'pass'}
                  initial={reduce ? false : { opacity: 0, scale: 0.96 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: DUR.response / 2 }}
                >
                  {testNotice ? t('project.localTestsPassed') : t('project.testsPassed')}
                </motion.p>
              )}
              {testNotice && <p role="status" className={styles.note}>{testNotice}</p>}
              {error && <pre className={styles.errorOutput}>{error}</pre>}
              {output && <pre className={styles.stdOutput}>{output}</pre>}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
