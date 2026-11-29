import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError, adminUsers, type AdminLogItem } from '../../services/api';
import { Pager } from './Pager';
import { Loading } from '../common/Loading';
import styles from './UsersPanel.module.css';
import { useAdminForbidden } from './forbidden';

/**
 * Admin → Registro (44.3, docs/PLAN_BACKOFFICE.md B6): quién hizo qué, con qué
 * resultado y request ID para correlacionar el evento con logs. Solo lectura.
 */
export function ActionLogPanel() {
  const { t, i18n } = useTranslation();
  const forbid = useAdminForbidden();
  // Una fecha ilegible es «—», no «Invalid Date» (verificador §7 de 47.9, ronda 3).
  const when = (iso: string) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString(i18n.language);
  };
  const [items, setItems] = useState<AdminLogItem[] | null>(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [pageSize, setPageSize] = useState(20);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    adminUsers.log(page).then(
      (p) => { if (!cancelled) { setItems(p.items); setTotal(p.total); setPageSize(p.page_size); } },
      (err) => {
        if (cancelled) return;
        forbid(err);
        setError(t(err instanceof ApiError && err.message === '2fa_required' ? 'admin.users.errors.twoFactor' : 'admin.users.errors.generic'));
      },
    );
    return () => { cancelled = true; };
  }, [page, t, forbid]);

  if (error) return <p className={styles.error} role="alert">{error}</p>;
  if (!items) return <Loading label={t('admin.users.loading')} shape="list" />;
  if (items.length === 0) return <p className={styles.hint}>{t('admin.log.empty')}</p>;

  return (
    <div className={styles.panel}>
      <ul className={styles.list} aria-label={t('admin.log.title')}>
        {items.map((it) => (
          <li key={it.id} className={`${styles.row} ${styles.static}`}>
            <span className={styles.muted}>{when(it.created_at)}</span>
            <span className={styles.username}>{t([`admin.log.actions.${it.action}`, `producto:adminPanel.logActions.${it.action}`], { defaultValue: it.action })}</span>
            <span>{it.actor_username ?? '—'} → {it.target_username ?? '—'}</span>
            <div className={styles.logMeta}>
              <span className={styles.muted}>{it.reason ?? '—'}</span>
              <span className={it.result === 'success' ? styles.ok : styles.warn}>
                {t('admin.log.result')}: {t(`admin.log.results.${it.result}`, { defaultValue: it.result })}
              </span>
              {it.request_id && (
                <span className={styles.muted}>
                  {t('admin.log.requestId')}: <code className={styles.logRequestId}>{it.request_id}</code>
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>
      <Pager page={page} total={total} pageSize={pageSize} onPage={setPage} />
    </div>
  );
}
