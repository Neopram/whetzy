import { useTranslation } from 'react-i18next';
import { LANDING_CERTS, type LandingCert } from '../../lib/certCatalog';
import styles from '../../pages/LandingScreen.module.css';

type Lang = 'es' | 'en';

const PROVIDERS = [...new Set(LANDING_CERTS.map((c) => c.provider))];

/** Franja de certificaciones (49.3, ADR-80 §E): las vigentes de `tracks.json`, con
 *  código y el formato que tiene fuente; sin logos (las marcas son de sus titulares,
 *  ADR-76 #3) y sin MLA-C01, retirada en inglés el 28-09-2026. */
export function CertStrip({ lang }: { lang: Lang }) {
  const { t } = useTranslation();
  const format = (c: LandingCert) =>
    [
      c.questions !== null ? t('landing.certs.questions', { count: c.questions }) : null,
      c.minutes !== null ? t('landing.certs.minutes', { n: c.minutes }) : null,
    ].filter(Boolean).join(' · ');
  return (
    <section id="certs" className={styles.certsSection} aria-labelledby="certs-title">
      <div className={styles.sectionHeader}>
        <p className={styles.eyebrow}>{t('landing.certs.eyebrow')}</p>
        <h2 id="certs-title" className={styles.sectionHeading}>{t('landing.certs.title')}</h2>
        <p className={styles.sectionSubheading}>{t('landing.certs.body')}</p>
      </div>
      <div className={styles.certsGrid}>
        {PROVIDERS.map((p) => (
          <div key={p} className={styles.certsGroup}>
            <h3 className={styles.certsProvider}>{p}</h3>
            <ul className={styles.certsList}>
              {LANDING_CERTS.filter((c) => c.provider === p).map((c) => (
                <li key={c.code} className={styles.certItem}>
                  <span className={styles.certCode}>{c.code}</span>
                  <span className={styles.certName}>{lang === 'en' ? c.name_en : c.name_es}</span>
                  {format(c) && <span className={styles.certFormat}>{format(c)}</span>}
                  {!format(c) && c.guideUrl && (
                    <a className={styles.certGuide} href={c.guideUrl} target="_blank" rel="noopener noreferrer">{t('landing.certs.guide')}</a>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <p className={styles.certsNote}>{t('landing.certs.marks')}</p>
    </section>
  );
}
