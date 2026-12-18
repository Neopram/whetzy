import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  ApiError,
  adminUsers,
  type AdminUserAction,
  type AdminUserDetail,
  type AdminUserListItem,
} from '../../services/api';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import styles from './UsersPanel.module.css';
import { useAdminForbidden } from './forbidden';
import { useFmt } from './AdminWidgets';
import { Pager } from './Pager';

/**
 * Admin → Usuarios (44.3, docs/PLAN_BACKOFFICE.md B2–B4): buscar, abrir la
 * ficha y actuar sobre la cuenta. Cada acción pide un motivo y queda en el
 * registro (pestaña «Registro»). Sin la verificación en dos pasos el backend
 * responde `2fa_required` y aquí se explica qué hacer.
 */

const ACTIONS: AdminUserAction[] = ['resend_verification', 'close_sessions', 'unlock', 'grant_plan', 'suspend', 'reactivate'];

type AdminActionAttempt = {
  idempotencyKey: string;
  targetUserId: string;
  action: AdminUserAction;
  body: { reason: string; tier?: 'plus' | 'pro'; days?: number };
  state: 'submitted' | 'acknowledged';
};

const ACTION_ATTEMPT_STORAGE_KEY = 'whetzy.admin.pending-account-action.v1';
const ALL_ADMIN_ACTIONS: readonly AdminUserAction[] = [
  'resend_verification', 'close_sessions', 'unlock', 'grant_plan',
  'suspend', 'reactivate', 'mark_internal', 'unmark_internal',
];
const UUID_V4_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function saveAdminActionAttempt(attempt: AdminActionAttempt): void {
  try {
    window.sessionStorage.setItem(ACTION_ATTEMPT_STORAGE_KEY, JSON.stringify(attempt));
  } catch {
    // Storage may be disabled. The in-memory key still protects same-page retries.
  }
}

function clearAdminActionAttempt(): void {
  try {
    window.sessionStorage.removeItem(ACTION_ATTEMPT_STORAGE_KEY);
  } catch {
    // A blocked storage API must not break the current action lifecycle.
  }
}

function readAdminActionAttempt(): AdminActionAttempt | null {
  try {
    const raw = window.sessionStorage.getItem(ACTION_ATTEMPT_STORAGE_KEY);
    if (!raw) return null;
    const value: unknown = JSON.parse(raw);
    if (!value || typeof value !== 'object') return null;
    const candidate = value as Record<string, unknown>;
    const body = candidate.body as Record<string, unknown> | null;
    if (
      typeof candidate.idempotencyKey !== 'string' ||
      !UUID_V4_PATTERN.test(candidate.idempotencyKey) ||
      typeof candidate.targetUserId !== 'string' ||
      !candidate.targetUserId ||
      typeof candidate.action !== 'string' ||
      !ALL_ADMIN_ACTIONS.includes(candidate.action as AdminUserAction) ||
      !body ||
      typeof body.reason !== 'string' ||
      !body.reason.trim() ||
      (candidate.state !== 'submitted' && candidate.state !== 'acknowledged')
    ) return null;
    if (candidate.action === 'grant_plan') {
      if (
        (body.tier !== 'plus' && body.tier !== 'pro') ||
        typeof body.days !== 'number' ||
        !Number.isInteger(body.days) ||
        body.days < 1 ||
        body.days > 90
      ) return null;
    }
    return {
      idempotencyKey: candidate.idempotencyKey,
      targetUserId: candidate.targetUserId,
      action: candidate.action as AdminUserAction,
      body: {
        reason: body.reason,
        ...(body.tier === 'plus' || body.tier === 'pro' ? { tier: body.tier } : {}),
        ...(typeof body.days === 'number' ? { days: body.days } : {}),
      },
      state: candidate.state,
    };
  } catch {
    return null;
  }
}

function errorKey(err: unknown): string {
  if (err instanceof ApiError && err.message === '2fa_required') return 'admin.users.errors.twoFactor';
  if (err instanceof ApiError && err.status === 404) return 'admin.users.errors.notFound';
  return 'admin.users.errors.generic';
}

export function UsersPanel({ initialUserId }: { initialUserId?: string } = {}) {
  const { t, i18n } = useTranslation();
  const forbid = useAdminForbidden();
  const [q, setQ] = useState('');
  const [results, setResults] = useState<AdminUserListItem[] | null>(null);
  const [total, setTotal] = useState(0);
  // La búsqueda que se hizo, no lo que hay en el cuadro: es la que se pagina (44.3).
  const [submitted, setSubmitted] = useState('');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(20);
  const [detail, setDetail] = useState<AdminUserDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<AdminUserAction | null>(null);
  const [reason, setReason] = useState('');
  const [actionAttempt, setActionAttempt] = useState<AdminActionAttempt | null>(null);
  const [restoredActionAttempt, setRestoredActionAttempt] = useState(false);
  const [tier, setTier] = useState<'plus' | 'pro'>('pro');
  const [days, setDays] = useState(30);

  const { label } = useFmt();
  // 47.9 (verificador §7, ronda 3): una fecha ilegible es «—», no «Invalid Date».
  const date = (iso: string | null) => {
    const d = iso ? new Date(iso) : null;
    return d && !Number.isNaN(d.getTime()) ? d.toLocaleDateString(i18n.language) : '—';
  };

  async function search(e: React.FormEvent) {
    e.preventDefault();
    if (q.trim().length < 3) return;
    await runSearch(q.trim(), 1);
  }

  async function runSearch(query: string, at: number) {
    setBusy(true);
    setError(null);
    setDetail(null);
    try {
      const res = await adminUsers.search(query, at);
      setResults(res.items);
      setTotal(res.total);
      setPageSize(res.page_size);
      setSubmitted(query);
      setPage(at);
    } catch (err) {
      forbid(err);
      setError(t(errorKey(err)));
    } finally {
      setBusy(false);
    }
  }

  async function open(id: string) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      setDetail(await adminUsers.detail(id));
    } catch (err) {
      forbid(err);
      setError(t(errorKey(err)));
    } finally {
      setBusy(false);
    }
  }

  // «Ver ficha» desde Reportes (App Store 1.2): se abre la del reportado al montar.
  useEffect(() => {
    if (initialUserId) void open(initialUserId);
  }, [initialUserId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const restored = readAdminActionAttempt();
    if (!restored) return;
    setActionAttempt(restored);
    setPending(restored.action);
    setReason(restored.body.reason);
    if (restored.body.tier) setTier(restored.body.tier);
    if (typeof restored.body.days === 'number') setDays(restored.body.days);
    setRestoredActionAttempt(true);
  }, []);

  async function confirm() {
    if (!actionAttempt && (!detail || !pending || !reason.trim())) return;
    const attempt: AdminActionAttempt = actionAttempt ?? {
      idempotencyKey: crypto.randomUUID(),
      targetUserId: detail!.id,
      action: pending!,
      body: {
        reason: reason.trim(),
        ...(pending === 'grant_plan' ? { tier, days } : {}),
      },
      state: 'submitted',
    };
    if (!actionAttempt) {
      setActionAttempt(attempt);
      saveAdminActionAttempt(attempt);
    }
    setBusy(true);
    setError(null);
    let mutationAccepted = attempt.state === 'acknowledged';
    try {
      // After a page reload, first reconcile the server record. A read-only
      // status lookup can prove success/failure without repeating the action.
      if (restoredActionAttempt || attempt.state === 'acknowledged') {
        let knownStatus: Awaited<ReturnType<typeof adminUsers.actionStatus>> | null = null;
        try {
          knownStatus = await adminUsers.actionStatus(
            attempt.targetUserId,
            attempt.action,
            attempt.idempotencyKey,
          );
        } catch (statusError) {
          const keyNotFound =
            statusError instanceof ApiError &&
            statusError.status === 404 &&
            statusError.message === 'idempotency_action_not_found';
          if (!keyNotFound || attempt.state === 'acknowledged') throw statusError;
        }

        if (knownStatus?.status === 'success') {
          mutationAccepted = true;
        } else if (knownStatus?.status === 'failed') {
          setActionAttempt(null);
          setRestoredActionAttempt(false);
          clearAdminActionAttempt();
          setError(t(errorKey(new ApiError('action_previously_failed', 409))));
          return;
        } else if (knownStatus?.status === 'pending') {
          // A pending row can represent an external side effect with an
          // uncertain delivery result. Never issue another key automatically.
          setError(t(errorKey(new ApiError('action_outcome_unknown', 409))));
          return;
        }
      }

      if (!mutationAccepted) {
        await adminUsers.act(
          attempt.targetUserId,
          attempt.action,
          attempt.body,
          attempt.idempotencyKey,
        );
        mutationAccepted = true;
      }

      const acknowledged: AdminActionAttempt = { ...attempt, state: 'acknowledged' };
      setActionAttempt(acknowledged);
      saveAdminActionAttempt(acknowledged);
      setRestoredActionAttempt(false);
      setNotice(t('admin.users.done', { action: t(\`admin.users.actions.\${attempt.action}\`) }));

      // Keep the acknowledged key until the follow-up read succeeds. If the
      // browser reloads or this GET fails, the status endpoint reconciles the
      // committed action without repeating it.
      const refreshedDetail = await adminUsers.detail(attempt.targetUserId);
      setDetail(refreshedDetail);
      setPending(null);
      setReason('');
      setActionAttempt(null);
      clearAdminActionAttempt();
    } catch (err) {
      // Known 4xx rejections are safe to abandon. Network, 5xx, pending outcome
      // or key/session conflicts keep the same key/body for explicit reconcile.
      const definitiveFailure =
        !mutationAccepted &&
        err instanceof ApiError &&
        err.status !== null &&
        err.status < 500 &&
        err.status !== 408 &&
        err.message !== 'action_outcome_unknown' &&
        err.message !== 'idempotency_key_reused';
      if (definitiveFailure) {
        setActionAttempt(null);
        setRestoredActionAttempt(false);
        clearAdminActionAttempt();
      }
      forbid(err);
      setError(t(errorKey(err)));
    } finally {
      setBusy(false);
    }
  }

  const copyEmail = () => {
    if (detail) void navigator.clipboard?.writeText(detail.account.email).catch(() => {});
  };

  return (
    <div className={styles.panel}>
      <form className={styles.search} onSubmit={search} role="search">
        <label htmlFor="admin-user-q" className={styles.label}>{t('admin.users.searchLabel')}</label>
        <div className={styles.searchRow}>
          <input
            id="admin-user-q"
            className={styles.input}
            value={q}
            onChange={(e) => setQ(e.target.value)}
            minLength={3}
            placeholder={t('admin.users.searchPlaceholder')}
          />
          <Button type="submit" disabled={busy || q.trim().length < 3}>{t('admin.users.search')}</Button>
        </div>
        <p className={styles.hint}>{t('admin.users.searchHint')}</p>
      </form>

      {error && <p className={styles.error} role="alert">{error}</p>}
      {notice && <p className={styles.notice} role="status">{notice}</p>}

      {results && !detail && (
        <section aria-label={t('admin.users.results', { count: total })}>
          <h3 className={styles.h3}>{t('admin.users.results', { count: total })}</h3>
          {results.length === 0 ? (
            <p className={styles.hint}>{t('admin.users.empty')}</p>
          ) : (
            <ul className={styles.list}>
              {results.map((u) => (
                <li key={u.id}>
                  <button type="button" className={styles.row} onClick={() => void open(u.id)}>
                    <span className={styles.username}>{u.username}</span>
                    <span className={styles.muted}>{u.email_masked}</span>
                    <span className={styles.muted}>{date(u.created_at)}</span>
                    <span className={u.status === 'active' ? styles.ok : styles.warn}>{t(`admin.users.status.${u.status}`)}</span>
                  </button>
                </li>
              ))}
            </ul>
          )}
          <Pager page={page} total={total} pageSize={pageSize} onPage={(p) => void runSearch(submitted, p)} />
        </section>
      )}

      {detail && (
        <article className={styles.detail} aria-label={t('admin.users.detailTitle', { username: detail.account.username })}>
          <div className={styles.detailHead}>
            <h3 className={styles.h3}>{t('admin.users.detailTitle', { username: detail.account.username })}</h3>
            <Button type="button" variant="ghost" size="sm" onClick={() => { if (!actionAttempt) setDetail(null); }} disabled={busy || actionAttempt !== null}>{t('admin.users.back')}</Button>
          </div>

          <dl className={styles.grid}>
            <dt>{t('admin.users.fields.email')}</dt>
            <dd className={styles.email}>
              <span>{detail.account.email}</span>
              <Button type="button" variant="text" onClick={copyEmail}>{t('admin.users.copyEmail')}</Button>
            </dd>
            <dt>{t('admin.users.fields.status')}</dt><dd>{t(`admin.users.status.${detail.account.status}`)}</dd>
            <dt>{t('admin.users.fields.verified')}</dt><dd>{detail.account.email_verified ? t('admin.users.yes') : t('admin.users.no')}</dd>
            <dt>{t('admin.users.fields.created')}</dt><dd>{date(detail.account.created_at)}</dd>
            <dt>{t('admin.users.fields.lastActive')}</dt><dd>{date(detail.account.last_active)}</dd>
            <dt>{t('admin.users.fields.plan')}</dt>
            <dd>{label('tier', detail.plan.subscription_tier ?? 'free')}{detail.plan.granted_tier && ` · ${t('admin.users.granted', { tier: label('tier', detail.plan.granted_tier), until: date(detail.plan.granted_tier_expires_at) })}`}</dd>
            <dt>{t('admin.users.fields.progress')}</dt>
            <dd>{t('admin.users.progress', { skills: detail.progress.skills_practiced, answers: detail.progress.answers })}</dd>
            <dt>{t('admin.users.fields.gdpr')}</dt>
            <dd>{detail.gdpr.pending.length ? detail.gdpr.pending.map((g) => label('gdprType', g.type)).join(', ') : '—'}</dd>
          </dl>

          {detail.security.recent_events.length > 0 && (
            <>
              <h4 className={styles.h4}>{t('admin.users.fields.security')}</h4>
              <ul className={styles.events}>
                {detail.security.recent_events.map((e, i) => (
                  <li key={i}>{date(e.timestamp)} · {label('authAction', e.action)} · {label('authResult', e.result)}</li>
                ))}
              </ul>
            </>
          )}

          <h4 className={styles.h4}>{t('admin.users.actionsTitle')}</h4>
          <div className={styles.actions}>
            {[...ACTIONS, detail.account.is_internal ? 'unmark_internal' as const : 'mark_internal' as const].map((a) => (
              <Button key={a} type="button" variant={a === 'suspend' ? 'danger' : 'secondary'} size="sm" onClick={() => { setPending(a); setReason(''); setActionAttempt(null); setRestoredActionAttempt(false); clearAdminActionAttempt(); }} disabled={busy || actionAttempt !== null}>
                {t(`admin.users.actions.${a}`)}
              </Button>
            ))}
          </div>
        </article>
      )}

      <Modal
        open={pending !== null}
        onClose={() => { if (!actionAttempt) { setPending(null); setReason(''); clearAdminActionAttempt(); } }}
        title={pending ? t(`admin.users.actions.${pending}`) : ''}
        footer={
          <Button type="button" onClick={() => void confirm()} disabled={busy || !reason.trim()}>
            {t('admin.users.confirm')}
          </Button>
        }
      >
        {pending === 'grant_plan' && (
          <div className={styles.grantRow}>
            <label className={styles.label}>
              {t('admin.users.tier')}
              <select className={styles.control} value={tier} disabled={actionAttempt !== null} onChange={(e) => setTier(e.target.value as 'plus' | 'pro')}>
                {/* ADR-41: el plan `plus` se vende como «Pro» y `pro` como «Pro Max». */}
                <option value="plus">{label('tier', 'plus')}</option>
                <option value="pro">{label('tier', 'pro')}</option>
              </select>
            </label>
            <label className={styles.label}>
              {t('admin.users.days')}
              <input className={styles.control} type="number" min={1} max={90} value={days} disabled={actionAttempt !== null} onChange={(e) => setDays(Number(e.target.value))} />
            </label>
          </div>
        )}
        <label className={styles.label} htmlFor="admin-action-reason">{t('admin.users.reason')}</label>
        <textarea
          id="admin-action-reason"
          className={styles.control}
          rows={3}
          maxLength={500}
          value={reason}
          disabled={actionAttempt !== null}
          onChange={(e) => setReason(e.target.value)}
        />
        <p className={styles.hint}>{t('admin.users.reasonHint')}</p>
      </Modal>
    </div>
  );
}
