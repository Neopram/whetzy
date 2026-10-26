import { useTranslation } from 'react-i18next';
import { BandChip } from '../common/BandChip';
import { EvidenceMarks } from '../common/EvidenceMarks';
import { ExamMap } from '../readiness/ExamMap';
import { CLF_C02_DOMAINS, CLF_C02_GUIDE_URL } from '../../lib/certCatalog';
import { bandForDomain } from '../../lib/evidenceBand';
import type { DomainReadiness } from '../../services/api';
import styles from './LandingMocks.module.css';

type Lang = 'es' | 'en';

/** Respuestas de ejemplo, rotuladas como tal: no son de ningún alumno. Cubren las
 *  tres bandas (ADR-60): una fuerte, una en desarrollo y dos sin evidencia suficiente. */
const EXAMPLE: Record<string, { answers: number; correct: number; ready: boolean }> = {
  mod0801: { answers: 9, correct: 8, ready: true },
  mod0802: { answers: 8, correct: 5, ready: false },
  mod0803: { answers: 3, correct: 2, ready: false },
  mod0804: { answers: 0, correct: 0, ready: false },
};

export const EXAMPLE_DOMAINS: DomainReadiness[] = CLF_C02_DOMAINS.map((d) => ({
  ...d,
  ...EXAMPLE[d.domain_id],
  p_known_mean: 0,
  skills_assessed: 0,
  skills_total: 0,
}));

/** Preparación por dominio en la landing (49.3, ADR-80 §E): el mismo `ExamMap` que
 *  ve el alumno, con los pesos de `tracks.json` (`lib/certCatalog.ts`), y una fila
 *  por dominio con su banda y la evidencia que la sostiene. Sin porcentaje global. */
export function ReadinessExample({ lang }: { lang: Lang }) {
  const { t } = useTranslation();
  const name = (d: DomainReadiness) => (lang === 'en' ? d.name_en : d.name_es);
  return (
    <figure className={styles.window} aria-label={t('landing.readiness.figure')}>
      <div className={styles.windowHeader}>
        <span className={styles.windowBrand}>AWS Certified Cloud Practitioner (CLF-C02)</span>
      </div>
      <div className={styles.windowBody}>
        <ExamMap domains={EXAMPLE_DOMAINS} lang={lang} />
      </div>
      <ul className={styles.domainList}>
        {EXAMPLE_DOMAINS.map((d) => (
          <li key={d.domain_id} className={styles.domainRow}>
            <span className={styles.domainName}>
              {name(d)}
              <span className={styles.domainWeight}>{t('readiness.weightOf', { n: d.weight_pct })}</span>
              <EvidenceMarks attempts={d.answers ?? 0} correct={d.correct ?? 0} band={bandForDomain(d)} size="sm" />
            </span>
            <BandChip band={bandForDomain(d)} />
          </li>
        ))}
      </ul>
      <figcaption className={styles.mockCaption}>
        {t('landing.readiness.example')}{' '}
        <a className={styles.demoSource} href={CLF_C02_GUIDE_URL} target="_blank" rel="noopener noreferrer">{t('landing.readiness.guide')}</a>
      </figcaption>
    </figure>
  );
}
