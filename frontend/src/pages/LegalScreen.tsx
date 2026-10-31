import { Trans, useTranslation } from 'react-i18next';
import styles from './LegalScreen.module.css';
import { Button } from '../components/common/Button';
import { DecorPiece } from '../components/common/NeonArt';
import { LEGAL_OPERATOR_NAME } from '../lib/legalOperator';

interface Props {
  doc: 'privacy' | 'terms' | 'refund';
}

export function LegalScreen({ doc }: Props) {
  const { t } = useTranslation();
  return (
    // <main>: son rutas sueltas, fuera del <main> de la app (axe: landmark-one-main).
    <main className={styles.page}>
      <Button variant="text" className={styles.back} onClick={() => history.back()}>← {t('legal.back')}</Button>
      {doc === 'privacy' ? <PrivacyContent /> : doc === 'refund' ? <RefundContent /> : <TermsContent />}
    </main>
  );
}

/** ADR-84: quién presta Whetzy (RGPD art. 13.1.a; el vendedor que revisa Paddle). */
function Operator({ textKey, mail }: { textKey: 'operatorPrivacy' | 'operatorTerms'; mail: string }) {
  const { t } = useTranslation();
  return (
    <p data-testid="legal-operator">
      {t(`legal.${textKey}`, { name: LEGAL_OPERATOR_NAME })} <a href={`mailto:${mail}`}>{mail}</a>
    </p>
  );
}

function PrivacyContent() {
  const { t } = useTranslation();
  return (
    <article className={styles.article}>
      <DecorPiece name="candado_medalla" size={110} className={styles.piece} />
      <h1>{t('legal.privacyTitle')}</h1>
      <p className={styles.updated}>{t('legal.privacyUpdated')}</p>

      <h2>{t('legal.privacyH1')}</h2>
      <ul>
        <li>{t('legal.privacyL1')}</li>
        <li>{t('legal.privacyL2')}</li>
        <li>{t('legal.privacyL3')}</li>
        <li>{t('legal.privacyL4')}</li>
        <li>{t('legal.privacyL5')}</li>
        <li>{t('legal.privacyL13')}</li>
        <li>{t('legal.privacyL15')}</li>
        <li>{t('legal.privacyL16')}</li>
        <li>{t('legal.privacyPayments')}</li>
      </ul>

      <h2>{t('legal.privacyH2')}</h2>
      <ul>
        <li>{t('legal.privacyL6')}</li>
        <li>{t('legal.privacyL7')}</li>
        <li>{t('legal.privacyL8')}</li>
        <li>{t('legal.privacyL9')}</li>
        <li>{t('legal.privacyL14')}</li>
        <li>{t('legal.privacyL17')}</li>
        <li>{t('legal.privacyL18')}</li>
        <li>{t('legal.privacySupportAccess')}</li>
      </ul>

      <h2>{t('legal.privacyH3')}</h2>
      <p><Trans i18nKey="legal.privacyP3" components={{ 1: <strong />, 3: <strong /> }} /></p>

      <h2>{t('legal.privacyH4')}</h2>
      <p><Trans i18nKey="legal.privacyP4" components={{ 1: <strong /> }} /></p>
      <p>{t('legal.privacyRetentionSecurity')}</p>
      <p>{t('legal.privacyRetentionMilestones')}</p>

      <h2>{t('legal.privacyH5')}</h2>
      <ul>
        <li>{t('legal.privacyL10')}</li>
        <li>{t('legal.privacyL11')}</li>
        <li>{t('legal.privacyL12')}</li>
      </ul>
      <p>{t('legal.privacyGdprDesc')}</p>
      <p>{t('legal.privacyRights')} <a href="mailto:privacy@whetzy.com">privacy@whetzy.com</a></p>

      <h2>{t('legal.privacyProcessorsH')}</h2>
      <p>{t('legal.privacyProcessors')}</p>
      <p>{t('legal.privacyTransfers')}</p>

      <h2>{t('legal.privacyOtherH')}</h2>
      <p>{t('legal.privacyCookies')}</p>
      <p>{t('legal.privacyCoppaDesc')}</p>

      <h2>{t('legal.privacyH6')}</h2>
      <Operator textKey="operatorPrivacy" mail="privacy@whetzy.com" />
    </article>
  );
}

function TermsContent() {
  const { t } = useTranslation();
  return (
    <article className={styles.article}>
      <DecorPiece name="documentos_llaves" size={110} className={styles.piece} />
      <h1>{t('legal.termsTitle')}</h1>
      <p className={styles.updated}>{t('legal.termsUpdated')}</p>

      <h2>{t('legal.termsH1')}</h2>
      <p>{t('legal.termsP1')}</p>

      <h2>{t('legal.termsH2')}</h2>
      <p>{t('legal.termsP2')}</p>

      <h2>{t('legal.termsH3')}</h2>
      <p>{t('legal.termsP3plans')}</p>

      <h2>{t('legal.termsH4')}</h2>
      <p>{t('legal.termsP4payments')}</p>

      <h2>{t('legal.termsH5')}</h2>
      <p>{t('legal.termsP5withdrawal')}</p>

      <h2>{t('legal.termsH6')}</h2>
      <p>{t('legal.termsP6renewal')}</p>

      <h2>{t('legal.termsH7')}</h2>
      <ul>
        <li>{t('legal.termsL1')}</li>
        <li>{t('legal.termsL2')}</li>
        <li>{t('legal.termsL3')}</li>
        <li>{t('legal.termsL4')}</li>
        <li>{t('legal.termsL5')}</li>
        <li>{t('legal.termsL6')}</li>
      </ul>
      <p>{t('legal.termsP7moderation')}</p>

      <h2>{t('legal.termsH8')}</h2>
      <p>{t('legal.termsP8')}</p>
      <p>{t('legal.termsP8marks')}</p>

      <h2>{t('legal.termsH9')}</h2>
      <p>{t('legal.termsP9')}</p>

      <h2>{t('legal.termsH10')}</h2>
      <p>{t('legal.termsP10')}</p>

      <h2>{t('legal.termsH11')}</h2>
      <p>{t('legal.termsP11')}</p>

      <h2>{t('legal.termsH12')}</h2>
      <p>{t('legal.termsP12')}</p>

      <h2>{t('legal.termsH13')}</h2>
      <Operator textKey="operatorTerms" mail="support@whetzy.com" />
    </article>
  );
}

/** Política de reembolsos (H.29): la que exige Paddle para aprobar el dominio.
 *  El desistimiento repite el de los Términos (§5) para que no diverjan. */
function RefundContent() {
  const { t } = useTranslation();
  return (
    <article className={styles.article}>
      <DecorPiece name="escudo_medalla" size={110} className={styles.piece} />
      <h1>{t('legal.refundTitle')}</h1>
      <p className={styles.updated}>{t('legal.updated')}</p>

      <h2>{t('legal.refundH1')}</h2>
      <p>{t('legal.refundP1')}</p>

      <h2>{t('legal.refundH2')}</h2>
      <p>{t('legal.refundP2')}</p>

      <h2>{t('legal.refundH3')}</h2>
      <p>{t('legal.termsP5withdrawal')}</p>

      <h2>{t('legal.refundH4')}</h2>
      <p>{t('legal.refundP4')}</p>

      <h2>{t('legal.refundH5')}</h2>
      <p>{t('legal.refundP5')}</p>

      <Operator textKey="operatorTerms" mail="support@whetzy.com" />
    </article>
  );
}
