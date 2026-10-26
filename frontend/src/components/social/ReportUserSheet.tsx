import { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { moderation, type UserReportContext, type UserReportReason } from '../../services/api';
import { Button } from '../common/Button';
import { Sheet } from '../common/Sheet';
import styles from './ReportUserSheet.module.css';

const REASONS: UserReportReason[] = ['inappropriate_name', 'harassment', 'spam', 'other'];

type Status = 'idle' | 'sending' | 'reported' | 'blocked' | 'reportError' | 'blockError';

/**
 * App Store 1.2: reportar o bloquear a otro alumno, desde un duelo o una liga.
 * Apple pide las dos cosas («a mechanism to report offensive content» y «the
 * ability to block abusive users»); el backend las tenía desde 19.11 sin
 * pantalla. Un reporte avisa al dueño por correo; bloquear oculta a los dos en
 * duelos y ligas, y se deshace desde el perfil.
 */
export function ReportUserSheet({
  open,
  user,
  context,
  onClose,
  onBlocked,
}: {
  open: boolean;
  user: { id: string; name: string };
  context: UserReportContext;
  onClose: () => void;
  onBlocked?: (userId: string) => void;
}) {
  const { t } = useTranslation('producto');
  const [reason, setReason] = useState<UserReportReason>('inappropriate_name');
  const [status, setStatus] = useState<Status>('idle');
  const formId = useId();

  async function report(e: React.FormEvent) {
    e.preventDefault();
    setStatus('sending');
    try {
      await moderation.report(user.id, reason, context);
      setStatus('reported');
    } catch {
      setStatus('reportError');
    }
  }

  async function block() {
    setStatus('sending');
    try {
      await moderation.block(user.id);
      setStatus('blocked');
      onBlocked?.(user.id);
    } catch {
      setStatus('blockError');
    }
  }

  return (
    <Sheet open={open} onClose={onClose} title={t('moderation.title', { name: user.name })}>
      <div className={styles.body}>
        {status === 'blocked' ? (
          <p className={styles.done} role="status">{t('moderation.blocked', { name: user.name })}</p>
        ) : (
          <>
            {/* Tras reportar se sigue ofreciendo bloquear: es lo normal hacer las dos. */}
            {status === 'reported' ? (
              <p className={styles.done} role="status">{t('moderation.sent')}</p>
            ) : (
            <form id={formId} className={styles.form} onSubmit={report}>
              <fieldset className={styles.fieldset}>
                <legend className={styles.legend}>{t('moderation.reasonsLegend')}</legend>
                {REASONS.map((r) => (
                  <label key={r} className={styles.option}>
                    <input type="radio" name={`${formId}-reason`} value={r} checked={reason === r} onChange={() => setReason(r)} />
                    <span>{t(`moderation.reasons.${r}`)}</span>
                  </label>
                ))}
              </fieldset>
              {status === 'reportError' && <p className={styles.error} role="alert">{t('moderation.error')}</p>}
              <Button type="submit" full disabled={status === 'sending'}>{t('moderation.send')}</Button>
            </form>
            )}
            <div className={styles.blockBox}>
              <p className={styles.hint}>{t('moderation.blockHint')}</p>
              {status === 'blockError' && <p className={styles.error} role="alert">{t('moderation.blockError')}</p>}
              <Button type="button" variant="danger" full disabled={status === 'sending'} onClick={() => { void block(); }}>
                {t('moderation.block', { name: user.name })}
              </Button>
            </div>
          </>
        )}
        <Button type="button" variant="ghost" full onClick={onClose}>{t('moderation.close')}</Button>
      </div>
    </Sheet>
  );
}
