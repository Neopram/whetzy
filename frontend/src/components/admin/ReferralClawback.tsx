import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { adminEconomy, clearAdminIdempotencyKey, getAdminIdempotencyKey, type AdminReferral, type ClawbackReason, type AdminSegment } from '../../services/api';
import styles from './ReferralClawback.module.css';
import { Button } from '../common/Button';
import { useAdminForbidden } from './forbidden';
import { Pager } from './Pager';

const REASONS: ClawbackReason[] = ['fraud', 'refund', 'ban'];
// Solo estos admiten clawback. Los pide al servidor: filtrar aquí los 100 últimos de
// cualquier estado dejaba fuera a los antiguos (44.3, verificador de 47.9).
const CLAWBACKABLE: AdminReferral['status'][] = ['activated', 'credited'];
const PAGE_SIZE = 20;

/**
 * Admin → Economía: referidos activados o abonados y su clawback (ECONOMIA
 * §3.5). Hasta el 2026-10-02 no había forma de deshacer un referido: ni
 * endpoint ni pantalla. El clawback recupera lo que quede de los 300 créditos
 * (nunca deja saldo negativo) y retira el premio del hito si se baja de él.
 */
export function ReferralClawback({ segment = 'all' }: { segment?: AdminSegment } = {}) {
  const { t } = useTranslation();
  const forbid = useAdminForbidden();
  const [rows, setRows] = useState<AdminReferral[] | null>(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [reason, setReason] = useState<Record<string, ClawbackReason>>({});
  const [confirming, setConfirming] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const actionKeys = useRef(new Map<string, string>());

  async function load(at: number) {
    try {
      const res = await adminEconomy.referrals(CLAWBACKABLE, { limit: PAGE_SIZE, offset: (at - 1) * PAGE_SIZE, segment });
      // Un clawback saca su fila del filtro: si la última página se queda vacía, a la anterior.
      if (res.referrals.length === 0 && at > 1) return load(at - 1);
      setRows(res.referrals);
      setTotal(res.total);
      setPage(at);
    } catch (err) {
      forbid(err);
      setError(t('admin.referrals.loadError'));
    }
  }
  // Otro idioma es otra lista: vuelve a la página 1.
  useEffect(() => { void load(1); }, [segment]); // eslint-disable-line react-hooks/exhaustive-deps

  async function run(id: string) {
    setBusy(true);
    setError(null);
    const selectedReason = reason[id] ?? 'fraud';
    const actionIdentity = `${id}:${selectedReason}`;
    try {
      const command = { reason: selectedReason };
      const actionKey = actionKeys.current.get(actionIdentity)
        ?? await getAdminIdempotencyKey('referral_clawback', id, command);
      actionKeys.current.set(actionIdentity, actionKey);
      const res = await adminEconomy.clawback(id, selectedReason, actionKey);
      actionKeys.current.delete(actionIdentity);
      await clearAdminIdempotencyKey('referral_clawback', id, command);
      setMessage(
        t('admin.referrals.done', { recovered: res.recovered_credits, unrecovered: res.unrecovered_credits })
        + (res.milestone_revoked ? ` ${t('admin.referrals.milestoneRevoked', { milestone: res.milestone_revoked })}` : ''),
      );
      setConfirming(null);
      await load(page);
    } catch (err) {
      forbid(err);
      setError(t('admin.referrals.error'));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={styles.block} aria-labelledby="admin-referrals">
      <h3 id="admin-referrals">{t('admin.referrals.title')}</h3>
      <p className={styles.hint}>{t('admin.referrals.hint')}</p>
      {message && <p className={styles.done} role="status">{message}</p>}
      {error && <p className={styles.error} role="alert">{error}</p>}
      {rows === null ? null : rows.length === 0 ? (
        <p>{t('admin.referrals.empty')}</p>
      ) : (
        <ul className={styles.list}>
          {rows.map((r) => (
            <li key={r.id} className={styles.item}>
              <span className={styles.meta}>
                <code>{r.referrer_id.slice(0, 8)}</code> → <code>{r.referred_id.slice(0, 8)}</code> ·{' '}
                {t(`admin.referrals.status.${r.status}`)}
              </span>
              <label className={styles.field}>
                <span>{t('admin.referrals.reason')}</span>
                <select
                  value={reason[r.id] ?? 'fraud'}
                  onChange={(e) => setReason({ ...reason, [r.id]: e.target.value as ClawbackReason })}
                >
                  {REASONS.map((x) => <option key={x} value={x}>{t(`admin.referrals.reasons.${x}`)}</option>)}
                </select>
              </label>
              {confirming === r.id ? (
                <span className={styles.actions}>
                  <Button type="button" variant="danger" disabled={busy} onClick={() => void run(r.id)}>
                    {t('admin.referrals.confirm')}
                  </Button>
                  <Button type="button" variant="ghost" onClick={() => setConfirming(null)}>
                    {t('admin.referrals.cancel')}
                  </Button>
                </span>
              ) : (
                <Button type="button" variant="ghost" onClick={() => setConfirming(r.id)}>
                  {t('admin.referrals.clawback')}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <Pager page={page} total={total} pageSize={PAGE_SIZE} onPage={(p) => void load(p)} />
    </section>
  );
}
