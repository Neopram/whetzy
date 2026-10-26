import { useTranslation } from 'react-i18next';
import styles from './BlockedUsers.module.css';

const SUPPORT = 'support@whetzy.com';

/** Ayuda y contacto dentro de la app (App Store 1.2: «Published contact information»). */
export function HelpContact() {
  const { t } = useTranslation('producto');
  return (
    <section className={styles.section} aria-labelledby="help-contact-title">
      <h3 id="help-contact-title" className={styles.title}>{t('moderation.contact.title')}</h3>
      <p className={styles.muted}>
        {t('moderation.contact.body')} <a className={styles.link} href={`mailto:${SUPPORT}`}>{SUPPORT}</a>
      </p>
    </section>
  );
}
