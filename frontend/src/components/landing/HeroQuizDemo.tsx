import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StateIcon } from '../common/AppIcon';
import { Button } from '../common/Button';
import { EvidenceMarks } from '../common/EvidenceMarks';
import { ExamMap } from '../readiness/ExamMap';
import { CLF_C02_DOMAINS, LANDING_CERTS } from '../../lib/certCatalog';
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
      practice_answers: mine ? 1 : 0,
    };
  });
}

/** Hero de la landing (49.3, ADR-80 §E): una pregunta real de CLF-C02 que se
 *  puede responder sin cuenta ni backend. Al responder pinta la primera marca de
 *  evidencia y el mapa del examen con esa respuesta. 53.15: con la forma del móvil de la
 *  maqueta v2 (opciones con radio, «Marcar para revisar», Anterior y Comprobar), pero
 *  sin reloj ni «Pregunta 12 de 65»: es una sola pregunta y sin tiempo. La pregunta sin responder va
 *  en el HTML pre-renderizado (LCP); el clic funciona en cuanto carga el JS.
 *  No promete que la respuesta cuente al registrarse: no se traspasa a la cuenta. */
export function HeroQuizDemo({ lang }: { lang: Lang }) {
  const { t } = useTranslation();
  // 53.15 (maqueta v2): como en el simulacro, se elige y luego se comprueba.
  const [selected, setSelected] = useState<number | null>(null);
  const [answered, setAnswered] = useState(false);
  const [flagged, setFlagged] = useState(false);
  const q = DEMO_QUESTION;
  const picked = answered ? selected : null;
  const correct = picked === q.correctIndex;
  const domain = CLF_C02_DOMAINS.find((d) => d.domain_id === q.domainId)!;
  const domainName = lang === 'en' ? domain.name_en : domain.name_es;
  const options = q.options[lang];
  const minutes = LANDING_CERTS[0].minutes;

  return (
    <figure className={styles.window} aria-label={t('landing.demo.label')}>
      <div className={styles.phoneTop}>
        <span className={styles.phoneWhere}>
          <svg className={styles.chev} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
          {LANDING_CERTS[0].code} · {t('landing.demo.domainShort')}
          <span className="visually-hidden"> · {domainName}</span>
        </span>
        {minutes !== null && (
          <span className={styles.phoneTime}>
            <StateIcon name="reloj" size={18} />
            <span className="visually-hidden">{t('landing.demo.durationLabel')}</span>
            {minutes} min
          </span>
        )}
      </div>
      <div className={styles.windowBody}>
        <p className={styles.mockQuestion}>{q.question[lang]}</p>
        <ol className={styles.mockOptions}>
          {options.map((o, i) => {
            const state = !answered ? (i === selected ? 'selected' : undefined) : i === q.correctIndex ? 'correct' : i === picked ? 'wrong' : 'idle';
            return (
              <li key={o}>
                <button
                  type="button"
                  className={styles.demoOption}
                  data-state={state}
                  disabled={answered}
                  aria-pressed={i === selected}
                  onClick={() => setSelected(i)}
                >
                  <span className={styles.radio} aria-hidden="true" />
                  <span>{String.fromCharCode(65 + i)}. {o}</span>
                </button>
              </li>
            );
          })}
        </ol>

        <label className={styles.flag}>
          <input type="checkbox" checked={flagged} onChange={(e) => setFlagged(e.target.checked)} />
          {t('mockExam.flag')}
        </label>

        <div className={styles.phoneNav}>
          {/* Es la primera y única pregunta de la muestra: no hay anterior. */}
          <Button type="button" variant="secondary" size="md" className={styles.navBtn} disabled>
            <svg className={styles.chev} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
            {t('landing.demo.previous')}
          </Button>
          <Button type="button" variant="primary" size="md" className={styles.navBtn} disabled={selected === null || answered} onClick={() => setAnswered(true)}>
            {t('landing.demo.check')}
            <svg className={styles.chev} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
          </Button>
        </div>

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
