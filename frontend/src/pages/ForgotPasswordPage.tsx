import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { auth } from '../services/api';
import { Button } from '../components/common/Button';
import styles from './AuthScreen.module.css';
import { DecorPiece } from '../components/common/NeonArt';
import { FormError } from '../components/common/FormError';
import { DrawnCheck } from '../components/common/DrawnCheck';

interface Props {
  onBack: () => void;
}

export function ForgotPasswordPage({ onBack }: Props) {
  const { t } = useTranslation();
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setError(t('auth.errEmail'));
    setLoading(true);
    try {
      await auth.requestPasswordReset(email.trim());
      setSubmitted(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : t('auth.errGeneric');
      setError(msg === 'email_not_configured' ? t('forgotPassword.emailNotConfigured') : msg);
    } finally {
      setLoading(false);
    }
  }

  if (submitted) {
    return (
      <div className={styles.screen}>
        <Button type="button" variant="text" className={styles.otherOptions} onClick={onBack}><span aria-hidden="true">‹ </span>{t('forgotPassword.back')}</Button>
        {/* 53.18 (lámina D1): la nube con el libro. 46.15 A: el check dibujado, junto al rótulo. */}
        <div className={`${styles.center} ${styles.brand}`}>
          <span className={styles.centerArt} aria-hidden="true">
            <DecorPiece name="nube_libro" size={190} className={styles.centerPiece} />
          </span>
          <p className={styles.eyebrow}><DrawnCheck />{t('forgotPassword.sentEyebrow')}</p>
          <h1 className={styles.centerTitle}>{t('forgotPassword.checkEmailTitle')}</h1>
          <p className={styles.heroText}>{t('forgotPassword.checkEmailBody', { email })}</p>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.screen}>
      <Button type="button" variant="text" className={styles.otherOptions} onClick={onBack}><span aria-hidden="true">‹ </span>{t('forgotPassword.back')}</Button>
      {/* 53.18 (lámina D1): la tarjeta destacada con el candado. */}
      <section className={styles.hero}>
        <DecorPiece name="candado_medalla" size={140} className={styles.heroPiece} />
        <p className={styles.eyebrow}>{t('forgotPassword.eyebrow')}</p>
        <h1 className={styles.heroTitle}>{t('forgotPassword.title')}</h1>
        <p className={styles.heroText}>{t('forgotPassword.tagline')}</p>
      </section>

      <form className={styles.form} onSubmit={handleSubmit}>
        <label className={styles.field}>
          <span className={styles.label}>{t('auth.emailLabel')}</span>
          <input
            className={styles.input}
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder={t('forgotPassword.emailPlaceholder')}
            autoComplete="email"
            inputMode="email"
          />
        </label>
        {error && <FormError className={styles.error} message={error}>⚠️ {error}</FormError>}
        <Button type="submit" size="lg" full disabled={loading} className={styles.submit}>{loading ? t('auth.loading') : t('forgotPassword.submit')}</Button>
      </form>
    </div>
  );
}
