import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import styles from './LandingScreen.module.css';
import btn from '../components/common/Button.module.css';
import { CATALOG_QUESTIONS, CATALOG_TRACKS } from '../lib/catalog';
import { TUTOR_DAILY_LIMIT_PRO } from '../lib/plans';
import { checkoutHref } from '../lib/paddle';
import { BrandMark } from '../components/common/BrandMark';
import { GameIcon, IconV2, StateIcon } from '../components/common/AppIcon';
import { BandChip } from '../components/common/BandChip';
import { DecorPiece } from '../components/common/NeonArt';
import { LANDING_AREAS } from '../lib/landingAreas';
import { LANDING_CERTS } from '../lib/certCatalog';
import { LangFlag } from '../components/common/LangFlag';
import { landingJsonLd, serializeJsonLd } from '../lib/structuredData';
import { HeroQuizDemo } from '../components/landing/HeroQuizDemo';
import { NewsletterForm } from '../components/landing/NewsletterForm';

/**
 * 53.3 (ADR-86): el titular de la maqueta neón resalta en cian parte de la frase.
 * El texto es el de la app (ADR-86 #4), así que se resalta lo que hay: la segunda
 * frase, desde el primer «. ». Sin punto, va entero y sin resaltar.
 */
export function HeroTitle({ text, accentClass }: { text: string; accentClass: string }) {
  const corte = text.indexOf('. ');
  if (corte < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, corte + 1)} <span className={accentClass}>{text.slice(corte + 2)}</span>
    </>
  );
}

/* La landing (30.1, 2026-09-24) solo afirma lo que el producto hace hoy:
   cifras de lib/catalog.ts (vigiladas por scripts/check_docs.py), maquetas de
   la app rotuladas como ejemplo (2026-10-15). 49.3 (ADR-80 §E, 2026-10-26):
   la portada del sistema Evidencia, con una pregunta real que pinta la primera
   marca, el mapa del examen y sin comparativa (ningún competidor se nombra).
   La versión anterior
   traía testimonios con nombre, «1.2M learners», «240+ tracks», precios sin
   aprobar y copia de otro producto (idiomas). Toda la copia vive en i18n. */

type Lang = 'es' | 'en';

const FAQ_KEYS = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6'] as const;

/** ?lang=en|es manda; si no, el de i18n: lo guardado en `whetzy_lang` o, sin
 *  nada guardado, el del navegador (45.1, ADR-66 E1; antes se saltaba lo
 *  guardado). En el pre-render (sin window) sale español, que es lo que se
 *  sirve como HTML estático. */
function resolveLandingLang(current: string): Lang {
  if (typeof window === 'undefined') return 'es';
  const q = new URLSearchParams(window.location.search).get('lang');
  if (q === 'es' || q === 'en') return q;
  return current.startsWith('en') ? 'en' : 'es';
}

const ENGINE_STEPS = [
  { key: 's1', icon: 'analitica' },
  { key: 's2', icon: 'tablero' },
  { key: 's4', icon: 'auditoria' },
  { key: 's3', icon: 'crecimiento' },
] as const;
const PLAN_ART = { planFree: 'cubo', planPro: 'nube_rayo' } as const;
const CERT_BY_TRACK = new Map(LANDING_CERTS.map((c) => [c.trackId, c]));

/** 53.15 (maqueta v2, «Prepara el examen que necesitas»): las siete áreas de la maqueta,
 *  cada una con sus rutas reales y los códigos de sus certificaciones vigentes (sin logos
 *  ni MLA-C01). La octava celda es el arte, como en la maqueta. */
function CertFields({ lang }: { lang: Lang }) {
  const { t } = useTranslation();
  return (
    <section id="certs" className={styles.fieldsSection} aria-labelledby="certs-title">
      <div className={styles.sectionHeader}>
        <p className={styles.eyebrow}>{t('landing.certs.eyebrow')}</p>
        <h2 id="certs-title" className={styles.sectionHeading}>{t('landing.certs.title')}</h2>
        <p className={styles.sectionSubheading}>{t('landing.certs.body')}</p>
      </div>
      <div className={styles.fieldsGrid}>
        {LANDING_AREAS.map((a) => {
          const certs = a.certs.map((id) => CERT_BY_TRACK.get(id)!);
          return (
            <article key={a.id} className={styles.fieldCard} data-area={a.id}>
              <IconV2 name={a.icon} size={48} className={styles.fieldIcon} />
              <h3 className={styles.cardTitle}>{t(`landing.areas.${a.id}.name`)}</h3>
              <p className={styles.cardBody}>{t(`landing.areas.${a.id}.desc`)}</p>
              <p className={styles.fieldFoot}>
                <span className={styles.certCode}>{t('landing.certs.routes', { count: a.tracks.length })}</span>
                {certs.map((c) => (
                  <span key={c.code} className={styles.certCode}>
                    {' · '}{c.code}
                    <span className="visually-hidden"> ({lang === 'en' ? c.name_en : c.name_es})</span>
                  </span>
                ))}
              </p>
            </article>
          );
        })}
        <div className={styles.fieldsArt} aria-hidden="true">
          <DecorPiece name="cubos_cristal" size={170} className={styles.fieldsArtBack} />
          <DecorPiece name="grafico" size={150} className={styles.fieldsArtFront} />
        </div>
      </div>
      <p className={styles.certsNote}>{t('landing.certs.marks')}</p>
    </section>
  );
}

function Check() {
  return (
    <svg className={styles.perkCheck} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" aria-hidden="true">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

function Arrow() {
  return (
    <svg className={styles.arrow} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M5 12h14" /><path d="m13 6 6 6-6 6" />
    </svg>
  );
}

export default function LandingScreen() {
  const { t, i18n } = useTranslation();
  const [lang, setLang] = useState<Lang>('es');
  const [hasSession, setHasSession] = useState(false);

  useEffect(() => {
    const l = resolveLandingLang(i18n.language);
    setLang(l);
    if (i18n.language !== l) void i18n.changeLanguage(l);
    document.documentElement.lang = l;
    try {
      setHasSession(document.cookie.split(';').some((c) => c.trim().startsWith('whetzy_logged_in=')));
    } catch {
      setHasSession(false);
    }
  }, [i18n]);

  const handleLangChange = (newLang: Lang) => {
    setLang(newLang);
    i18n.changeLanguage(newLang);
    document.documentElement.lang = newLang;
    const url = new URL(window.location.href);
    url.searchParams.set('lang', newLang);
    window.history.replaceState({}, '', url.toString());
  };

  useEffect(() => {
    document.title = t('landing.metaTitle');
  }, [t, lang]);

  // Las CTA son enlaces, no botones con onClick: navegan aunque el JS aún no
  // haya cargado (la landing se sirve pre-renderizada) y son lo que un lector
  // de pantalla espera de algo que lleva a otra página.
  // 45.1: /auth y /login abren en el idioma de la portada (y la cuenta se crea en él).
  const ctaHref = hasSession ? '/' : `/auth?lang=${lang}`;
  const loginHref = `/login?lang=${lang}`;
  const nf = new Intl.NumberFormat(lang === 'es' ? 'es-ES' : 'en-US');
  const counts = { tracks: CATALOG_TRACKS, questions: nf.format(CATALOG_QUESTIONS) };
  const plans = (['planFree', 'planPro', 'planProMax'] as const).map((k) => ({
    key: k,
    name: t(`landing.${k}.name`),
    price: t(`landing.${k}.price`),
    note: t(`landing.${k}.note`),
    blurb: t(`landing.${k}.blurb`),
    perks: t(`landing.${k}.perks`, { returnObjects: true, ...counts, tutorLimit: TUTOR_DAILY_LIMIT_PRO }) as string[],
    cta: t(`landing.${k}.cta`),
    // 53.15: la maqueta v2 destaca Pro.
    featured: k === 'planPro',
    // Pro y Pro Max van al pago (H.29); /checkout pide sesión si no la hay.
    // Creador no se muestra: el marketplace está congelado (D-25) y su plan, oculto (D-7).
    href: k === 'planPro' ? checkoutHref('plus') : k === 'planProMax' ? checkoutHref('pro') : ctaHref,
  }));

  const ctaLabel = hasSession ? t('landing.nav.dashboard') : t('landing.heroCta');
  const half = Math.ceil(FAQ_KEYS.length / 2);

  return (
    <div className={styles.page} id="top">
      {/* schema.org para buscadores; va en el HTML pre-renderizado. */}
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: serializeJsonLd(landingJsonLd(lang)) }} />
      <header className={styles.header}>
        <nav className={styles.navContainer}>
          <a className={styles.brandGroup} href="#top">
            <span className={styles.logoBadge}><BrandMark height={24} /></span>
            <span className={styles.brandTitle}>Whetzy</span>
          </a>
          <div className={styles.navMenu}>
            <a href="#top" className={styles.navLink}>{t('landing.nav.home')}</a>
            <a href="#certs" className={styles.navLink}>{t('landing.nav.certs')}</a>
            <a href="#pricing" className={styles.navLink}>{t('landing.nav.pricing')}</a>
            <a href="#faq" className={styles.navLink}>{t('landing.footerCols.faq')}</a>
          </div>
          <div className={styles.headerActions}>
            <div className={styles.langSelector}>
              <button
                className={`${styles.langBtn} ${lang === 'es' ? styles.active : ''}`}
                onClick={() => handleLangChange('es')}
                title="Español"
                aria-label="Español"
                aria-pressed={lang === 'es'}
              >
                <LangFlag lang="es" />
              </button>
              <button
                className={`${styles.langBtn} ${lang === 'en' ? styles.active : ''}`}
                onClick={() => handleLangChange('en')}
                title="English"
                aria-label="English"
                aria-pressed={lang === 'en'}
              >
                <LangFlag lang="en" />
              </button>
            </div>
            {/* 53.15 (maqueta v2): «Entrar» en píldora con borde y «Empieza gratis» en la barra. */}
            {hasSession ? (
              <a className={`${btn.btn} ${btn.primary} ${btn.md} ${styles.headerCta}`} href="/">{t('landing.nav.dashboard')}</a>
            ) : (
              <>
                <a className={styles.loginLink} href={loginHref}>{t('landing.nav.login')}</a>
                <a className={`${btn.btn} ${btn.primary} ${btn.md} ${styles.headerCta}`} href={ctaHref}>{t('landing.nav.start')}</a>
              </>
            )}
          </div>
        </nav>
      </header>

      <section className={styles.heroSection}>
        <div className={styles.heroContainer}>
          <div className={styles.heroContent}>
            <span className={styles.streakBadge}>
              <span className={styles.badgeDot} aria-hidden="true" />
              {t('landing.badge', counts)}
            </span>

            {/* data-lcp: marcador estable para el prerender y sus guardas; la clase
                de CSS module lleva hash y no sirve de aguja. */}
            <h1 className={styles.heroHeading} data-lcp="hero">
              <HeroTitle text={t('landing.heroTitle')} accentClass={styles.heroAccent} />
            </h1>

            <p className={styles.heroDescription}>{t('landing.heroBody')}</p>

            {/* La prueba de nivel pide cuenta (placement.py:28) y la ofrece el
                onboarding: el botón no promete hacerla sin registrarse. */}
            <div className={styles.heroActions}>
              <a className={`${btn.btn} ${btn.primary} ${btn.lg} ${styles.heroCta}`} href={ctaHref}>{ctaLabel}<Arrow /></a>
              {/* 53.21 (ADR-94): el segundo paso del visitante, sin cuenta: ver qué certificaciones hay. */}
              <a className={`${btn.btn} ${btn.secondary} ${btn.lg}`} href="#certs">{t('landing.heroCtaSecondary')}</a>
            </div>
            {!hasSession && <p className={styles.heroNote}>{t('landing.heroNote')}</p>}
            <p className={styles.heroMotto}>{t('landing.motto')}</p>

            <ul className={styles.heroPoints}>
              {([['p1', 'reloj'], ['p2', 'acierto'], ['p3', 'calendario']] as const).map(([k, icon]) => (
                <li key={k}>
                  <span className={styles.heroPointIcon}><StateIcon name={icon} size={22} /></span>
                  {t(`landing.heroPoints.${k}`)}
                </li>
              ))}
            </ul>

            {/* Cifras de lib/catalog.ts. 53.21 (ADR-94): el objetivo de acierto del selector
                ya no se publica: es un umbral interno del motor, no un beneficio del alumno. */}
            <dl className={styles.heroStats}>
              <div><dt>{t('landing.stats.questions')}</dt><dd>{counts.questions}</dd></div>
              <div><dt>{t('landing.stats.tracks')}</dt><dd>{counts.tracks}</dd></div>
              <div><dt>{t('landing.stats.languages')}</dt><dd>ES · EN</dd></div>
            </dl>
          </div>

          <div className={styles.heroVisual}>
            <div className={styles.phone}>
              <HeroQuizDemo lang={lang} />
            </div>
            <div className={styles.heroArt} aria-hidden="true">
              <DecorPiece name="nube_rayo" size={190} className={styles.heroArtCloud} />
              <DecorPiece name="cubos_cristal" size={210} className={styles.heroArtCubes} />
            </div>
          </div>
        </div>
      </section>

      <section id="how" className={styles.howSection}>
        <div className={styles.howContainer}>
          <DecorPiece name="nube_cubos_escudo" size={300} className={styles.howArt} />
          <div>
            <p className={styles.eyebrowViolet}>{t('landing.howEyebrow')}</p>
            <h2 className={styles.sectionHeading}>{t('landing.howTitle')}</h2>
            <p className={styles.sectionSubheading}>{t('landing.howBody')}</p>
            <ol className={styles.stepsGrid}>
              {ENGINE_STEPS.map((s) => (
                <li key={s.key} className={styles.stepItem}>
                  <span className={styles.stepIconWrapper}><IconV2 name={s.icon} size={30} /></span>
                  <span className={styles.stepTitle}>{t(`landing.${s.key}.title`)}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>

      {/* 53.21 (ADR-94, orden del dueño): evaluación y, después, las certificaciones. */}
      <section id="assess" className={styles.assessSection} aria-labelledby="assess-title">
        <div className={styles.assessContainer}>
          <div>
            <p className={styles.eyebrow}>{t('landing.assess.eyebrow')}</p>
            <h2 id="assess-title" className={styles.sectionHeading}>{t('landing.assess.title')}</h2>
            <p className={styles.sectionSubheading}>{t('landing.assess.body')}</p>
          </div>
          <div>
            <ul className={styles.assessList}>
              {(['p1', 'p2', 'p3', 'p4'] as const).map((k) => (
                <li key={k}><Check /><span>{t(`landing.assess.${k}`)}</span></li>
              ))}
            </ul>
            {/* Los tres estados por dominio (ADR-60: bandas, no porcentaje del modelo). */}
            <p className={styles.assessBands}>
              <BandChip band="strong" /><BandChip band="developing" /><BandChip band="insufficient" />
            </p>
          </div>
        </div>
      </section>

      <CertFields lang={lang} />

      <section id="pricing" className={styles.pricingSection}>
        <div className={styles.pricingContainer}>
          <div className={styles.sectionHeaderRow}>
            <div>
              <p className={styles.eyebrow}>{t('landing.pricingEyebrow')}</p>
              <h2 className={styles.sectionHeading}>{t('landing.pricingTitle')}</h2>
            </div>
            <p className={styles.sectionAside}>{t('landing.pricingNote')}</p>
          </div>
          <div className={styles.plansGrid}>
            {plans.map((p) => (
              <article key={p.key} className={p.featured ? styles.planCardFeatured : styles.planCard}>
                <span className={styles.planArt} aria-hidden="true">
                  {p.key === 'planProMax'
                    ? <GameIcon name="corona" size={56} />
                    : <DecorPiece name={PLAN_ART[p.key]} size={64} />}
                </span>
                <h3 className={styles.planName}>{p.name}</h3>
                <p className={styles.priceRow}>
                  <span className={styles.priceAmount}>{p.price}</span>
                  {p.note && <span className={styles.priceNote}>/ {p.note}</span>}
                </p>
                <ul className={styles.perksList}>
                  {p.perks.map((perk) => (
                    <li key={perk} className={styles.perkItem}>
                      <Check />
                      <span>{perk}</span>
                    </li>
                  ))}
                </ul>
                <a className={`${btn.btn} ${btn.primary} ${btn.md} ${btn.full} ${styles.planCta}`} href={p.href}>{p.cta}</a>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Sin testimonios hasta que haya alumnos reales que los den (H.10): su hueco en
          la maqueta v2 lo ocupa lo que cualquiera puede comprobar hoy. */}
      <section className={styles.honestSection} aria-labelledby="honest-title">
        <div className={styles.honestContainer}>
          <h2 id="honest-title" className={styles.sectionHeading}>{t('landing.honest.title')}</h2>
          <p className={styles.sectionSubheading}>{t('landing.honest.body')}</p>
          <p className={styles.honestLine}>{t('landing.honest.line')}</p>
        </div>
      </section>

      <section className={styles.proofSection}>
        <div className={styles.proofContainer}>
          <div className={styles.proofIntro}>
            <p className={styles.eyebrow}>{t('landing.proofEyebrow')}</p>
            <h2 className={styles.sectionHeading}>{t('landing.proofTitle')}</h2>
            <p className={styles.sectionSubheading}>{t('landing.beta.body')}</p>
            <a className={styles.textLink} href="#newsletter">{t('landing.beta.cta')}<Arrow /></a>
          </div>
          {/* Se desliza en horizontal: región con nombre y alcanzable con el teclado (axe). */}
          <div className={styles.proofGrid} role="region" tabIndex={0} aria-label={t('landing.proofTitle')}>
            {(['proof1', 'proof2', 'proof3', 'proof4'] as const).map((k) => (
              <article key={k} className={styles.proofCard}>
                <h3 className={styles.cardTitle}>{t(`landing.${k}.title`)}</h3>
                <p className={styles.cardBody}>{t(`landing.${k}.body`)}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section id="faq" className={styles.faqSection}>
        <div className={styles.faqContainer}>
          <div className={styles.faqMain}>
            <p className={styles.eyebrow}>{t('landing.faqTitle')}</p>
            <h2 className={styles.sectionHeading}>{t('landing.faqHeading')}</h2>
            {/* <details>: abre y cierra sin JS y su texto ya está en el HTML
                pre-renderizado, que es lo que leen los buscadores. */}
            <div className={styles.faqColumns}>
              {[FAQ_KEYS.slice(0, half), FAQ_KEYS.slice(half)].map((col, i) => (
                <div key={i} className={styles.faqList}>
                  {col.map((k) => (
                    <details key={k} className={styles.faqItem}>
                      <summary className={styles.faqQuestion}>{t(`landing.faq.${k}.q`)}</summary>
                      <p className={styles.faqAnswer}>{t(`landing.faq.${k}.a`)}</p>
                    </details>
                  ))}
                </div>
              ))}
            </div>
          </div>
          {/* El cierre de la página, en la tarjeta de la maqueta v2. */}
          <div className={styles.finalCtaBox}>
            <GameIcon name="diana" size={64} />
            <h2 className={styles.finalCtaHeading}>{t('landing.finalTitle')}</h2>
            <p className={styles.finalCtaSubheading}>{t('landing.finalBody')}</p>
            <a className={`${btn.btn} ${btn.primary} ${btn.md} ${styles.finalCtaBtn}`} href={ctaHref}>{ctaLabel}</a>
          </div>
        </div>
      </section>

      <footer className={styles.footer}>
        <div className={styles.footerGrid}>
          <div className={styles.footerBrandCol}>
            <span className={styles.brandGroup}>
              <span className={styles.logoBadge}><BrandMark height={22} /></span>
              <span className={styles.footerBrand}>Whetzy</span>
            </span>
            <p className={styles.footerTagline}>{t('landing.footerCols.tagline')}</p>
          </div>
          <nav className={styles.footerNav} aria-label={t('landing.footerCols.product')}>
            <a href="#top" className={styles.navLink}>{t('landing.nav.home')}</a>
            <a href="#certs" className={styles.navLink}>{t('landing.nav.certs')}</a>
            <a href="#pricing" className={styles.navLink}>{t('landing.nav.pricing')}</a>
            <a href="#faq" className={styles.navLink}>{t('landing.footerCols.faq')}</a>
          </nav>
          <nav className={styles.footerLegal} aria-label={t('landing.footerCols.legal')}>
            <a href="/terms" className={styles.legalLink}>{t('landing.terms')}</a>
            <a href="/privacy" className={styles.legalLink}>{t('landing.privacy')}</a>
            <a href="/refund" className={styles.legalLink}>{t('landing.refund')}</a>
          </nav>
        </div>
        <div id="newsletter" className={styles.footerNewsletter}>
          <NewsletterForm />
        </div>
        <p className={styles.footerCopyright}>{t('landing.footer')}</p>
        <p className={styles.footerCopyright}>{t('landing.footerMarks')}</p>
      </footer>
    </div>
  );
}
