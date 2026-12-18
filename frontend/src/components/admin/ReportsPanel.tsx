import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ApiError, adminModeration, clearAdminIdempotencyKey, getAdminIdempotencyKey, type AdminReportItem, type AdminReportState } from '../../services/api';
import { Pager } from './Pager';
import { Loading } from '../common/Loading';
import { Modal } from '../common/Modal';
import { Button } from '../common/Button';
import styles from './UsersPanel.module.css';
import own from './ReportsPanel.module.css';
import { useAdminForbidden } from './forbidden';

const STATES: AdminReportState[] = ['open', 'resolved'];

/**
 * Admin → Reportes (App Store 1.2: «timely responses to concerns»). Un alumno
 * reporta a otro desde un duelo o una liga y el dueño recibe un correo; aquí lo
 * lee, abre la ficha del reportado (suspenderlo es una acción de la ficha) y lo
 * marca resuelto con un motivo, que queda en el registro (`resolve_report`).
 */
export function ReportsPanel({ onOpenUser }: { onOpenUser: (userId: string) => void }) {
  const { t, i18n } = useTranslation('producto');
  const forbid = useAdminForbidden();
  const when = (iso: string) => {
    const d = new Date(iso);
    return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString(i18n.language);
  };
  const [state, setState] = useState<AdminReportState>('open');
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<AdminReportItem[] | null>(null);
  const [openCount, setOpenCount] = useState(0);
  const [total, setTotal] = useState(0);
  const [pageSize, setPageSize] = useState(20);
  const [error, setError] = useState<string | null>(null);
  const [resolving, setResolving] = useState<AdminReportItem | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [resolveError, setResolveError] = useState(false);
  const actionKey = useRef<{ identity: string; key: string } | null>(null);

  useEffect(() => {
    let cancelled = false;
    setItems(null);
    adminModeration.reports(state, page).then(
      (r) => {
        if (cancelled) return;
        setItems(r.items); setOpenCount(r.open_count); setTotal(r.total); setPageSize(r.page_size);
      },
      (err) => {
        if (cancelled) return;
        forbid(err);
        setError(err instanceof ApiError && err.message === '2fa_required' ? i18n.t('admin.users.errors.twoFactor') : t('adminPanel.reports.error'));
      },
    );
    return () => { cancelled = true; };
  }, [state, page, t, i18n, forbid]);

  async function confirm() {
    if (!resolving || !reason.trim()) return;
    setBusy(true);
    setResolveError(false);
    const identity = `${resolving.id}:${reason.trim()}`;
    try {
      const command = { reason: reason.trim() };
      const key = actionKey.current?.identity === identity
        ? actionKey.current.key
        : await getAdminIdempotencyKey('resolve_report', resolving.id, command);
      actionKey.current = { identity, key };
      await adminModeration.resolve(resolving.id, reason.trim(), key);
      actionKey.current = null;
      await clearAdminIdempotencyKey('resolve_report', resolving.id, command);
      setItems((list) => (list ?? []).filter((it) => it.id !== resolving.id));
      setOpenCount((n) => Math.max(0, n - 1));
      setTotal((n) => Math.max(0, n - 1));
      setResolving(null);
      setReason('');
    } catch (err) {
      forbid(err);
      setResolveError(true);
    } finally {
      setBusy(false);
    }
  }

  if (error) return <p className={styles.error} role="alert">{error}</p>;

  return (
    <div className={styles.panel}>
      <fieldset className={own.states}>
        <legend className={own.legend}>{t('adminPanel.reports.stateLabel')}</legend>
        {STATES.map((s) => (
          <label key={s} className={own.state}>
            <input type="radio" name="admin-report-state" value={s} checked={state === s} onChange={() => { setState(s); setPage(1); }} />
            <span>{t(`adminPanel.reports.state.${s}`)}</span>
          </label>
        ))}
        <span className={styles.muted}>{t('adminPanel.reports.openCount', { count: openCount })}</span>
      </fieldset>

      {items === null ? (
        <Loading label={i18n.t('admin.users.loading')} shape="list" />
      ) : items.length === 0 ? (
        <p className={styles.hint}>{t(state === 'open' ? 'adminPanel.reports.empty' : 'adminPanel.reports.emptyResolved')}</p>
      ) : (
        <ul className={styles.list} aria-label={t('adminPanel.reports.title')}>
          {items.map((it) => (
            <li key={it.id} className={own.item}>
              <span className={styles.muted}>{when(it.created_at)}</span>
              <span className={styles.username}>
                {t(`moderation.reasons.${it.reason}`)} · {t(`adminPanel.reports.contexts.${it.context}`)}
              </span>
              <span>{it.reporter.username} → {it.reported.display_name} (@{it.reported.username})</span>
              <span className={styles.muted}>
                {t('adminPanel.reports.openReports', { count: it.reported.open_reports })}
                {(it.reported.status === 'suspended' || it.reported.status === 'suspended_deletion_pending') && ` · ${t('adminPanel.reports.suspended')}`}
                {it.resolved_at && ` · ${t('adminPanel.reports.resolvedAt', { date: when(it.resolved_at) })}`}
              </span>
              <div className={styles.actions}>
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  aria-label={t('adminPanel.reports.openUser', { username: it.reported.username })}
                  onClick={() => onOpenUser(it.reported.id)}
                >
                  {t('adminPanel.reports.openUserText')}
                </Button>
                {it.resolved_at === null && (
                  <Button type="button" size="sm" onClick={() => { setResolving(it); setReason(''); setResolveError(false); }}>
                    {t('adminPanel.reports.resolve')}
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      <Pager page={page} total={total} pageSize={pageSize} onPage={setPage} />

      <Modal
        open={resolving !== null}
        onClose={() => { setResolving(null); setReason(''); }}
        title={t('adminPanel.reports.resolve')}
        footer={
          <Button type="button" onClick={() => void confirm()} disabled={busy || !reason.trim()}>
            {t('adminPanel.reports.confirm')}
          </Button>
        }
      >
        <label className={styles.label} htmlFor="admin-report-reason">{t('adminPanel.reports.reasonLabel')}</label>
        <textarea
          id="admin-report-reason"
          className={styles.control}
          rows={3}
          maxLength={500}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        {resolveError && <p className={styles.error} role="alert">{t('adminPanel.reports.resolveError')}</p>}
      </Modal>
    </div>
  );
}
