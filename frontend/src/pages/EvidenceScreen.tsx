import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './EvidenceScreen.module.css';

// Evidence describes what can be substantiated publicly. Catalog bank-size
// counters are intentionally omitted for Free/public visitors (ADR-98).
//

import { BrandMark } from '../components/common/BrandMark';
import { DecorPiece } from '../components/common/NeonArt';

// 53.21 (ADR-94): esta página cuenta qué mide Whetzy y qué no puede concluir. No publica la receta
// del motor (algoritmos, parámetros, calibración ni benchmarks): se vende el resultado.
const MEASURE_KEYS = ['answers', 'coverage', 'state', 'reviews'] as const;
const LIMIT_KEYS = ['noScore', 'fewAnswers', 'hitIsNotMastery', 'notTheProvider'] as const;
const BEHIND_KEYS = ['catalogBreadth', 'videoContent', 'community', 'mobileNative'] as const;

export function EvidenceScreen() {
  const { t } = useTranslation();
  const [buildMeta, setBuildMeta] = useState<{
    code: string | null;
    contentTree: string | null;
    contentUpdatedAt: string | null;
  }>({ code: null, contentTree: null, contentUpdatedAt: null });

  useEffect(() => {
    document.title = t('evidence.pageTitle');
    const readMeta = (name: string): string | null => {
      const value = document.querySelector<HTMLMetaElement>(`meta[name="${name}"]`)?.content?.trim();
      return value || null;
    };
    setBuildMeta({
      code: readMeta('whetzy-build'),
      contentTree: readMeta('whetzy-content-tree'),
      contentUpdatedAt: readMeta('whetzy-content-updated-at'),
    });
  }, [t]);

  return (
    <div className={styles.page}>
      <header className={styles.hero}>
        <div className={styles.heroInner}>
          {/* 53.18 (lenguaje neón): la pieza 3D de la cabecera, arriba a la derecha. */}
          <DecorPiece name="grafico" size={128} className={styles.heroPiece} />
          <div className={styles.heroLogo}>
            <BrandMark height={32} />
            <span className={styles.heroLogoName}>Whetzy</span>
          </div>
          <h1 className={styles.heroTitle}>{t('evidence.heroTitle')}</h1>
          <p className={styles.heroSub}>{t('evidence.heroSub')}</p>
          <p className={styles.captureDate} role="note" data-testid="evidence-snapshot-status">
            {t('evidence.snapshotStatus')}
          </p>
          <dl className={styles.captureDate} data-testid="evidence-build-meta">
            <dt>{t('evidence.codeBuildLabel')}</dt>
            <dd><code>{buildMeta.code ?? t('evidence.buildUnavailable')}</code></dd>
            <dt>{t('evidence.contentSnapshotLabel')}</dt>
            <dd><code>{buildMeta.contentTree ?? t('evidence.buildUnavailable')}</code></dd>
            <dt>{t('evidence.contentUpdatedLabel')}</dt>
            <dd>{buildMeta.contentUpdatedAt ?? t('evidence.buildUnavailable')}</dd>
          </dl>
        </div>
      </header>

      <main className={styles.main}>
        <section className={styles.section} data-testid="evidence-measure">
          <h2 className={styles.h2}>{t('evidence.s1Title')}</h2>
          <p className={styles.lead}>{t('evidence.s1Lead')}</p>
          <div className={styles.engineGrid}>
            {MEASURE_KEYS.map((k) => (
              <div key={k} className={styles.engineCard}>
                <span className={styles.engineName}>{t(`evidence.measure.${k}.title`)}</span>
                <p className={styles.engineDesc}>{t(`evidence.measure.${k}.text`)}</p>
              </div>
            ))}
          </div>
        </section>

        <section className={styles.section} data-testid="evidence-limits">
          <h2 className={styles.h2}>{t('evidence.s2Title')}</h2>
          <p className={styles.lead}>{t('evidence.s2Lead')}</p>
          <ul className={styles.behindList}>
            {LIMIT_KEYS.map((k) => <li key={k}>{t(`evidence.limits.${k}`)}</li>)}
          </ul>
        </section>

        <section className={styles.section}>
          <h2 className={styles.h2}>{t('evidence.s3Title')}</h2>
          <p className={styles.lead}>{t('evidence.s3Lead')}</p>
        </section>

        <section className={styles.section}>
          <h2 className={styles.h2}>{t('evidence.s4Title')}</h2>
          <ul className={styles.behindList}>
            {BEHIND_KEYS.map((k) => (
              <li key={k}>
                <strong>{t(`evidence.behind.${k}.label`)}</strong>{' '}
                {t(`evidence.behind.${k}.text`)}
              </li>
            ))}
          </ul>
        </section>
      </main>

      <footer className={styles.footer}>
        <p>{t('evidence.footer')} · <a href="/" className={styles.link}>{t('evidence.backToApp')}</a> · {t('evidence.engineLicense')} · {t('evidence.contentLicense')}</p>
      </footer>
    </div>
  );
}
