import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { BrandMark } from '../common/BrandMark';
import { EvidenceMarks } from '../common/EvidenceMarks';
import { ExamMap } from '../readiness/ExamMap';
import { CLF_C02_DOMAINS } from '../../lib/certCatalog';
import { DEMO_QUESTION } from '../../lib/landingDemo';
import type { DomainReadiness } from '../../services/api';
import styles from './LandingMocks.module.css';

type Lang = 'es' | 'en';

/** El mapa del examen tal como lo vería quien acaba de responder: una respuesta en
 *  el dominio de la pregunta y nada en el resto. Sin estimación del modelo (ADR-60). */
function demoDomains(correct: boolean): DomainReadiness[] {
  return CLF_C02_DOMAINS.map((d) => {
    const mine = d.domain_id === DEMO_QUESTION.domainId;
    return {
      ...d,
      p_known_mean: 0,
      skills_assessed: 0,
      skills_total: 0,
      ready: false,
      answers: mine ? 1 : 0,
      correct: mine && correct ? 1 : 0,
    };
  });
}

/** Hero de la landing (49.3, ADR-80 §E): una pregunta real de CLF-C02 que se
 *  puede responder sin cuenta ni backend. Al responder pinta la primera marca de
 *  evidencia y el mapa del examen con esa respuesta. La pregunta sin responder va
 *  en el HTML pre-renderizado (LCP); el clic funciona en cuanto carga el JS.
 *  No promete que la respuesta cuente al registrarse: no se traspasa a la cuenta. */
export function HeroQuizDemo({ lang }: { lang: Lang }) {
  const { t } = useTranslation();
  const [picked, setPicked] = useState<number | null>(null);
  const q = DEMO_QUESTION;
  const answered = picked !== null;
  const correct = picked === q.correctIndex;
  const domain = CLF_C02_DOMAINS.find((d) => d.domain_id === q.domainId)!;
  const domainName = lang === 'en' ? domain.name_en : domain.name_es;
  const options = q.options[lang];

  return (
    <figure className={styles.window} aria-label={t('landing.demo.label')}>
      <div className={styles.windowHeader}>
        <span className={styles.windowBrand}>
          <BrandMark height={18} /> Whetzy
        </span>
        <span className={styles.windowMeta}>CLF-C02</span>
      </div>
      <div className={styles.windowBody}>
        <span className={styles.levelTag}>{t('landing.demo.domain', { name: domainName })}</span>
        <p className={styles.mockQuestion}>{q.question[lang]}</p>
        <ol className={styles.mockOptions}>
          {options.map((o, i) => {
            const state = !answered ? undefined : i === q.correctIndex ? 'correct' : i === picked ? 'wrong' : 'idle';
            return (
              <li key={o}>
                <button
                  type="button"
                  className={styles.demoOption}
                  data-state={state}
                  disabled={answered}
                  aria-pressed={answered ? i === picked : undefined}
                  onClick={() => setPicked(i)}
                >
                  <span className={styles.mockLetter} aria-hidden="true">{String.fromCharCode(65 + i)}</span>
                  <span>{o}</span>
                </button>
              </li>
            );
          })}
        </ol>

        <div className={styles.demoResult} aria-live="polite">
          {!answered ? (
            <p className={styles.demoHint}>{t('landing.demo.hint')}</p>
          ) : (
            <>
              <p className={correct ? styles.demoVerdictOk : styles.demoVerdictKo}>
                {correct ? t('landing.demo.correct') : t('landing.demo.wrong', { answer: options[q.correctIndex] })}
              </p>
              <p className={styles.demoExplanation}>{q.explanation[lang]}</p>
              <a className={styles.demoSource} href={q.sourceUrl} target="_blank" rel="noopener noreferrer">
                {t('landing.demo.source')}: {q.sourceTitle}
              </a>
              <div className={styles.demoEvidence}>
                <EvidenceMarks attempts={1} correct={correct ? 1 : 0} size="md" since={{ attempts: 0, correct: 0 }} />
                <p className={styles.demoEvidenceText}>{t('landing.demo.firstMark', { domain: domainName })}</p>
              </div>
              <ExamMap domains={demoDomains(correct)} lang={lang} selectedId={q.domainId} legend={false} />
              <p className={styles.demoHint}>{t('landing.demo.notSaved')}</p>
            </>
          )}
        </div>
      </div>
    </figure>
  );
}
