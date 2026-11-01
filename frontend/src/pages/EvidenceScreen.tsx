import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './EvidenceScreen.module.css';

const CAPTURE_DATE = '2026-11-01';

// Catálogo real, y la única copia de estos números en esta página.
//
// Estaban escritos a mano dentro de dos cadenas y se quedaron en «8 tracks
// 3 419 Q» mientras el banco crecía a 11 tracks y 4.724 preguntas: la página
// que existe para publicar evidencia reproducible publicaba dos cifras falsas.
// `scripts/check_docs.py` (sección 4) los compara contra
// `content/curriculum/tracks.json` y `content/questions/` y FALLA si mienten,
// así que la próxima vez que el banco crezca el guardia avisa en vez de que
// nadie se entere. Si cambias uno a mano sin que el contenido lo respalde,
// CI se pone en rojo — que es la idea.
import { CATALOG_COURSES, CATALOG_TRACKS } from '../lib/catalog';
import { BrandMark } from '../components/common/BrandMark';
import { DecorPiece } from '../components/common/NeonArt';

// 53.21 (ADR-94): esta página cuenta qué mide Whetzy y qué no puede concluir. No publica la receta
// del motor (algoritmos, parámetros, calibración ni benchmarks): se vende el resultado.
const MEASURE_KEYS = ['answers', 'coverage', 'state', 'reviews'] as const;
const LIMIT_KEYS = ['noScore', 'fewAnswers', 'hitIsNotMastery', 'notTheProvider'] as const;
const BEHIND_KEYS = ['catalogBreadth', 'videoContent', 'community', 'mobileNative'] as const;

export function EvidenceScreen() {
  const { t } = useTranslation();

  useEffect(() => {
    document.title = t('evidence.pageTitle');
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
          <p className={styles.captureDate}>
            {t('evidence.capturedLabel')}: {CAPTURE_DATE}
          </p>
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
                {t(`evidence.behind.${k}.text`, { tracks: CATALOG_TRACKS, courses: CATALOG_COURSES })}
              </li>
            ))}
          </ul>
        </section>
      </main>

      <footer className={styles.footer}>
        <p>{t('evidence.footer')} · <a href="/" className={styles.link}>{t('evidence.backToApp')}</a> · {t('evidence.engineLicense')} · {t('evidence.contentPsf')}</p>
      </footer>
    </div>
  );
}
