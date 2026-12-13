import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Loading } from '../common/Loading';
import { ErrorState } from '../common/ErrorState';
import { Button } from '../common/Button';
import { Modal } from '../common/Modal';
import { ReferralClawback } from './ReferralClawback';
import { UsersPanel } from './UsersPanel';
import { ActionLogPanel } from './ActionLogPanel';
import { ContentStudio } from './ContentStudio';
import { AcademicIntelligence } from './AcademicIntelligence';
import { ReportsPanel } from './ReportsPanel';
import { BarList, Chip, DataTable, DayBars, Empty, Grid, KpiCard, Section, Stat, useFmt } from './AdminWidgets';
import { useApi } from '../../hooks/useApi';
import { ApiError, adminData, clearAdminIdempotencyKey, getAdminIdempotencyKey, type AdminBillingProviderEvent, type AdminRange, type AdminSegment } from '../../services/api';
import { useAdminForbidden } from './forbidden';
import styles from './AdminTabs.module.css';
import form from './UsersPanel.module.css';

// 47.9: pestañas por la decisión que ayudan a tomar, no por tabla del backend.
export type Tab = 'summary' | 'growth' | 'revenue' | 'economy' | 'content' | 'ops' | 'security' | 'gdpr' | 'users' | 'reports' | 'log' | 'studio' | 'academic';
export const TABS: Tab[] = ['summary', 'growth', 'revenue', 'economy', 'content', 'ops', 'security', 'gdpr', 'users', 'reports', 'log', 'studio', 'academic'];
export const RANGES: AdminRange[] = [7, 30, 90];
export const SEGMENTS: AdminSegment[] = ['all', 'es', 'en'];
export const FILTERS: Record<Tab, ('segment' | 'range')[]> = {
  summary: ['segment'], growth: ['segment', 'range'], revenue: ['segment', 'range'], economy: ['segment', 'range'],
  content: ['segment', 'range'], ops: ['range'], security: [], gdpr: [], users: [], reports: [], log: [], studio: [], academic: [],
};

export interface TabProps { range: AdminRange; segment: AdminSegment; guard: <T>(p: Promise<T>) => Promise<T> }

export interface WorkspaceBodyProps extends TabProps {
  /** Pestañas de este espacio de trabajo; con una sola no se pinta la barra. */
  tabs: Tab[];
  tab: Tab;
  onTab: (tab: Tab) => void;
  onRange: (range: AdminRange) => void;
  onSegment: (segment: AdminSegment) => void;
  /** Nombre accesible de la barra de pestañas (el del espacio). */
  label: string;
  /** «Ver ficha» desde Reportes (App Store 1.2): Usuarios la abre al montarse. */
  userToOpen: string | null;
  onOpenUser: (userId: string) => void;
}

/**
 * Lo que va dentro de una ventana del Command Center: sus pestañas, los filtros
 * que usa la pestaña activa y su panel. Es el cuerpo de la antigua `AdminScreen`,
 * sin cambiar su lógica: cada pestaña pide sus datos a los mismos endpoints.
 */
export function WorkspaceBody({
  tabs, tab, onTab, range, onRange, segment, onSegment, guard, label, userToOpen, onOpenUser,
}: WorkspaceBodyProps) {
  const { t } = useTranslation();
  // 47.9 (ronda 7): cada pestaña enseña solo los filtros que de verdad usa.
  const uses = FILTERS[tab];
  const props: TabProps = { range, segment, guard };
  return (
    <>
      {tabs.length > 1 && (
        <div className={styles.tabs} role="tablist" aria-label={label}>
          {tabs.map((id) => (
            <button
              key={id}
              type="button"
              role="tab"
              aria-selected={tab === id}
              className={`${styles.tab} ${tab === id ? styles.active : ''}`}
              onClick={() => onTab(id)}
            >
              {t(`producto:adminPanel.tabs.${id}`)}
            </button>
          ))}
        </div>
      )}

      {uses.length > 0 && (
        <div className={styles.filters}>
          {uses.includes('segment') && <Segmented
            label={t('producto:adminPanel.filters.segment')}
            options={SEGMENTS.map((s) => ({ id: s, label: t(`producto:adminPanel.filters.${s}`) }))}
            value={segment}
            onChange={onSegment}
          />}
          {uses.includes('range') && <Segmented
            label={t('producto:adminPanel.filters.range')}
            options={RANGES.map((r) => ({ id: r, label: t('producto:adminPanel.filters.days', { count: r }) }))}
            value={range}
            onChange={onRange}
          />}
        </div>
      )}

      {/* La clave remonta la pestaña al cambiar filtro: sin ella, useApi dejaba
          las cifras del filtro anterior en pantalla mientras cargaban las nuevas. */}
      <div className={styles.content} role="tabpanel" key={`${tab}-${range}-${segment}`}>
        {tab === 'summary' && <SummaryTab {...props} />}
        {tab === 'growth' && <GrowthTab {...props} />}
        {tab === 'revenue' && <RevenueTab {...props} />}
        {tab === 'economy' && <EconomyTab {...props} />}
        {tab === 'content' && <ContentTab {...props} />}
        {tab === 'studio' && <ContentStudio guard={guard} />}
        {tab === 'academic' && <AcademicIntelligence guard={guard} />}
        {tab === 'ops' && <OpsTab {...props} />}
        {tab === 'security' && <SecurityTab {...props} />}
        {tab === 'gdpr' && <GdprTab {...props} />}
        {tab === 'users' && (
          <div className={styles.panel}>
            <h2>{t('admin.panel.users')}</h2>
            <UsersPanel initialUserId={userToOpen ?? undefined} />
          </div>
        )}
        {tab === 'reports' && (
          <div className={styles.panel}>
            <h2>{t('producto:adminPanel.reports.title')}</h2>
            <ReportsPanel onOpenUser={onOpenUser} />
          </div>
        )}
        {tab === 'log' && (
          <div className={styles.panel}>
            <h2>{t('admin.panel.log')}</h2>
            <ActionLogPanel />
          </div>
        )}
      </div>
    </>
  );
}

function Segmented<T extends string | number>({ label, options, value, onChange }: {
  label: string; options: { id: T; label: string }[]; value: T; onChange: (v: T) => void;
}) {
  return (
    <div className={styles.segGroup} role="group" aria-label={label}>
      <span className={styles.segLabel}>{label}</span>
      <div className={styles.segRow}>
        {options.map((o) => (
          <button key={o.id} type="button" className={styles.seg} aria-pressed={value === o.id} onClick={() => onChange(o.id)}>
            {o.label}
          </button>
        ))}
      </div>
    </div>
  );
}

/** Carga varios endpoints a la vez para una pestaña; un error se reintenta entero. */
function useTab<T>(load: () => Promise<T>, deps: unknown[]) {
  return useApi(load, deps);
}

function Pending({ state }: { state: { loading: boolean; error: string | null; reload: () => void } }) {
  const { t } = useTranslation();
  if (state.loading) return <Loading label={t('admin.loading')} shape="list" />;
  if (state.error) return <ErrorState message={t('admin.errors.fetchFailed')} onRetry={state.reload} />;
  return null;
}

// ── Resumen: ¿vamos hacia los objetivos de M3/M6/M12? ─────────────────────────
function SummaryTab({ segment, guard }: TabProps) {
  const { t } = useTranslation();
  const { num, pct, date } = useFmt();
  const s = useTab(() => guard(Promise.all([adminData.kpi(segment), adminData.funnel(segment)])), [segment]);
  if (!s.data) return <Pending state={s} />;
  const [kpi, funnel] = s.data;
  const k = kpi.kpis;
  return (
    <>
      <Section title={t('producto:adminPanel.summary.kpis')} note={`${t('producto:adminPanel.updated', { when: date(kpi.generated_at) })} ${t('producto:adminPanel.summary.kpisNote')}`}>
        <Grid>
          <KpiCard label={t('producto:adminPanel.kpi.registered')} kpi={k.registered} />
          <KpiCard label={t('producto:adminPanel.kpi.paying')} kpi={k.paying} />
          <KpiCard label={t('producto:adminPanel.kpi.mrr_usd')} kpi={k.mrr_usd} unit="USD" />
          <KpiCard label={t('producto:adminPanel.kpi.retention_d30')} kpi={k.retention_d30} unit="%" />
          <KpiCard label={t('producto:adminPanel.kpi.k_factor')} kpi={k.k_factor} />
          <KpiCard label={t('producto:adminPanel.kpi.referral_pct')} kpi={k.referral_pct} unit="%" />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.funnel.title')} note={t('producto:adminPanel.funnel.retention', { d1: pct(funnel.retention_d1), d7: pct(funnel.retention_d7) })}>
        <BarList
          label={t('producto:adminPanel.funnel.title')}
          format={(v) => num(v)}
          items={[
            { key: 'total', label: t('producto:adminPanel.funnel.total'), value: funnel.total_users },
            { key: 'a7', label: t('producto:adminPanel.funnel.active7'), value: funnel.active_7d },
            { key: 'a1', label: t('producto:adminPanel.funnel.active1'), value: funnel.active_1d },
          ]}
        />
      </Section>
    </>
  );
}

// ── Crecimiento: ¿vuelven y practican? ────────────────────────────────────────
function GrowthTab({ range, segment, guard }: TabProps) {
  const { t, i18n } = useTranslation();
  const { num, pct } = useFmt();
  const s = useTab(
    () => guard(Promise.all([adminData.users(range, segment), adminData.ttfq(segment), adminData.engagement(range, segment)])),
    [range, segment],
  );
  if (!s.data) return <Pending state={s} />;
  const [users, ttfq, eng] = s.data;
  // Sin alumnos suficientes el backend manda null (p50 sin ninguno, p90 con menos de 10).
  const secs = (v: number | null) => (v === null ? t('producto:adminPanel.noData') : t('producto:adminPanel.growth.seconds', { value: num(v) }));
  return (
    <>
      <Section title={t('producto:adminPanel.growth.activity')} note={t('producto:adminPanel.growth.activityNote')}>
        <Grid>
          <Stat label={t('admin.metrics.dau')} value={num(users.dau)} />
          <Stat label={t('admin.metrics.wau')} value={num(users.wau)} />
          <Stat label={t('admin.metrics.mau')} value={num(users.mau)} />
          <Stat label={t('producto:adminPanel.growth.activeRange', { count: range })} value={num(users.active_range)} />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.growth.ttfq')} note={t('producto:adminPanel.growth.ttfqNote', { count: ttfq.count })}>
        <Grid>
          <Stat label={t('producto:adminPanel.growth.p50')} value={secs(ttfq.p50)} />
          <Stat label={t('producto:adminPanel.growth.p90')} value={secs(ttfq.p90)} />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.growth.engagement', { count: range })} note={t('producto:adminPanel.growth.engagementNote')}>
        <Grid>
          <Stat label={t('producto:adminPanel.growth.sessions')} value={num(eng.quiz_sessions)} />
          <Stat label={t('producto:adminPanel.growth.responses')} value={num(eng.total_responses)} />
          <Stat label={t('producto:adminPanel.growth.accuracy')} value={pct(eng.accuracy_pct)} />
          <Stat label={t('producto:adminPanel.growth.retentionD30')} value={pct(eng.retention_d30)} />
          <Stat label={t('producto:adminPanel.growth.duels')} value={`${num(eng.duels_completed)} / ${num(eng.duels_total)}`} />
        </Grid>
        <h3 className={styles.subTitle}>{t('producto:adminPanel.growth.topSkills')}</h3>
        <BarList
          label={t('producto:adminPanel.growth.topSkills')}
          items={eng.top_skills.map((sk) => ({ key: sk.skill_id, label: (i18n.language === 'en' ? sk.name_en : sk.name_es) || sk.skill_id, value: sk.attempts }))}
          format={(v) => num(v)}
        />
      </Section>
    </>
  );
}

// ── Ingresos: ¿cuánto entra y cuánto se va? ──────────────────────────────────
function RevenueTab({ range, segment, guard }: TabProps) {
  const { t } = useTranslation();
  const { num, frac, label, money } = useFmt();
  const s = useTab(
    () => guard(Promise.all([adminData.mrr(segment), adminData.conversions(range, segment), adminData.churn(range, segment)])),
    [range, segment],
  );
  if (!s.data) return <Pending state={s} />;
  const [mrr, conv, churn] = s.data;
  return (
    <>
      <Section title={t('producto:adminPanel.revenue.mrr', { month: mrr.month })} note={t('producto:adminPanel.revenue.source', { source: label('source', mrr.source), trialing: mrr.trialing_subscriptions, mode: label('billingMode', mrr.billing_mode), status: label('billing', mrr.status) })}>
        <Grid>
          <Stat label={t('admin.metrics.mrr')} value={money(mrr.mrr)} />
          <Stat label={t('producto:adminPanel.revenue.subs')} value={num(mrr.active_subscriptions)} />
        </Grid>
        <h3 className={styles.subTitle}>{t('producto:adminPanel.revenue.byTier')}</h3>
        <BarList
          label={t('producto:adminPanel.revenue.byTier')}
          items={Object.entries(mrr.by_tier).map(([tier, n]) => ({ key: tier, label: label('tier', tier), value: n }))}
          format={(v) => num(v)}
        />
      </Section>
      <Section title={t('producto:adminPanel.revenue.conversions', { count: range })}>
        <Grid>
          <Stat label={t('producto:adminPanel.revenue.registered')} value={num(conv.registered)} />
          <Stat label={t('producto:adminPanel.revenue.converted')} value={num(conv.conversions)} />
          {/* El backend da fracciones (0–1), o null sin altas: se pintan en %. */}
          <Stat label={t('producto:adminPanel.revenue.conversionRate')} value={frac(conv.conversion_rate)} />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.revenue.churn', { count: range })} note={t('producto:adminPanel.revenue.churnNote')}>
        <Grid>
          <Stat label={t('producto:adminPanel.revenue.churnRate')} value={frac(churn.churn_rate)} tone={churn.churn_rate !== null && churn.churn_rate > 0.1 ? 'bad' : undefined} />
          <Stat label={t('producto:adminPanel.revenue.cancelled')} value={num(churn.cancelled_subscriptions)} />
          <Stat label={t('producto:adminPanel.revenue.subs')} value={num(churn.active_subscriptions)} />
        </Grid>
      </Section>
      <BillingReviewPanel guard={guard} />
    </>
  );
}

function BillingReviewPanel({ guard }: { guard: <T>(p: Promise<T>) => Promise<T> }) {
  const { t } = useTranslation();
  const { date } = useFmt();
  const state = useTab(() => guard(adminData.providerEvents()), []);
  const [selected, setSelected] = useState<AdminBillingProviderEvent | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const actionKey = useRef<{ identity: string; key: string } | null>(null);
  const forbid = useAdminForbidden();

  if (!state.data) return <Pending state={state} />;
  const close = () => { setSelected(null); setReason(''); actionKey.current = null; };
  const save = async () => {
    if (!selected || !reason.trim()) return;
    setBusy(true);
    const identity = `${selected.id}:${reason.trim()}`;
    try {
      const command = { reason: reason.trim() };
      const key = actionKey.current?.identity === identity
        ? actionKey.current.key
        : await getAdminIdempotencyKey('review_billing_provider_event', selected.id, command);
      actionKey.current = { identity, key };
      await guard(adminData.reviewProviderEvent(selected.id, reason.trim(), key));
      await clearAdminIdempotencyKey('review_billing_provider_event', selected.id, command);
      setMessage({ ok: true, text: t('producto:adminPanel.billingReview.saved') });
      close();
      state.reload();
    } catch (error) {
      forbid(error);
      setMessage({ ok: false, text: error instanceof ApiError && error.message === '2fa_required'
        ? t('admin.users.errors.twoFactor')
        : t('producto:adminPanel.billingReview.failed') });
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Section title={t('producto:adminPanel.billingReview.title')} note={t('producto:adminPanel.billingReview.note')}>
        {message && <p role={message.ok ? 'status' : 'alert'} className={styles.msg}>{message.text}</p>}
        {(state.data.events ?? []).length === 0 ? <Empty /> : (
          <DataTable
            caption={t('producto:adminPanel.billingReview.title')}
            columns={[
              { key: 'provider', label: t('producto:adminPanel.billingReview.provider') },
              { key: 'event', label: t('producto:adminPanel.billingReview.event') },
              { key: 'account', label: t('producto:adminPanel.cols.user') },
              { key: 'when', label: t('producto:adminPanel.cols.when') },
              { key: 'action', label: t('producto:adminPanel.cols.action') },
            ]}
            rows={(state.data.events ?? []).map((event) => ({
              provider: event.provider,
              event: <code title={event.event_id}>{event.event_type}</code>,
              account: <code>{event.user_id}</code>,
              when: date(event.occurred_at),
              action: <Button type="button" size="sm" variant="ghost" onClick={() => setSelected(event)}>
                {t('producto:adminPanel.billingReview.review')}
              </Button>,
            }))}
          />
        )}
      </Section>
      <Modal
        open={selected !== null}
        onClose={close}
        title={t('producto:adminPanel.billingReview.review')}
        footer={<Button type="button" onClick={() => void save()} disabled={busy || !reason.trim()}>
          {t('producto:adminPanel.billingReview.confirm')}
        </Button>}
      >
        <p>{selected?.provider} · {selected?.event_type}</p>
        <p><code>{selected?.event_id}</code></p>
        <label className={form.label} htmlFor="admin-billing-review-reason">
          {t('producto:adminPanel.billingReview.reasonLabel')}
        </label>
        <textarea
          id="admin-billing-review-reason"
          className={form.control}
          rows={3}
          maxLength={500}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
        <p className={styles.subNote}>{t('producto:adminPanel.billingReview.noFinancialAction')}</p>
      </Modal>
    </>
  );
}

// ── Economía: ¿los créditos y los referidos están sanos? ─────────────────────
function EconomyTab({ range, segment, guard }: TabProps) {
  const { t } = useTranslation();
  const { num, date, label } = useFmt();
  const s = useTab(
    () => guard(Promise.all([adminData.kFactor(segment), adminData.scorecard(range, segment), adminData.credits(range, segment)])),
    [range, segment],
  );
  if (!s.data) return <Pending state={s} />;
  const [kf, card, credits] = s.data;
  // «no_data» va sin color: ni verde ni rojo sin nada medido.
  const tone = { green: 'good', yellow: 'warn', red: 'bad', no_data: undefined } as const;
  return (
    <>
      <Section title={t('producto:adminPanel.economy.scorecard', { count: range })}>
        <DataTable
          caption={t('producto:adminPanel.economy.scorecard', { count: range })}
          columns={[
            { key: 'metric', label: t('producto:adminPanel.economy.metric') },
            { key: 'value', label: t('producto:adminPanel.economy.value'), numeric: true },
            { key: 'goal', label: t('producto:adminPanel.economy.goal'), numeric: true },
            { key: 'status', label: t('producto:adminPanel.economy.status') },
          ]}
          rows={card.metrics.map((m) => ({
            metric: t(`producto:adminPanel.economy.metrics.${m.key}`, { defaultValue: m.key }),
            value: m.value === null ? num(null) : `${num(m.value)}${m.unit ? ` ${m.unit}` : ''}`,
            goal: card.targets[m.key] ? `${num(card.targets[m.key].m3)}${m.unit ? ` ${m.unit}` : ''}` : '—',
            status: <Chip tone={tone[m.status]}>{t(`producto:adminPanel.economy.statuses.${m.status}`)}</Chip>,
          }))}
        />
      </Section>
      <Section
        title={t('producto:adminPanel.economy.referrals')}
        note={t('producto:adminPanel.economy.referralsNote')}
      >
        <Grid>
          <Stat label={t('admin.metrics.kFactor')} value={num(kf.k_factor)} />
          <Stat label={t('producto:adminPanel.economy.credited')} value={num(kf.successful_referrals)} />
          <Stat label={t('admin.metrics.totalUsers')} value={num(kf.total_users)} />
        </Grid>
        <ReferralClawback segment={segment} />
      </Section>
      <Section title={t('producto:adminPanel.economy.credits', { count: range })}>
        <Grid>
          <Stat label={t('producto:adminPanel.economy.emitted')} value={num(credits.summary.emitted)} />
          <Stat label={t('producto:adminPanel.economy.spent')} value={num(credits.summary.spent)} />
          <Stat label={t('producto:adminPanel.economy.expired')} value={num(credits.summary.expired)} />
          <Stat label={t('producto:adminPanel.economy.net')} value={num(credits.summary.net)} />
          <Stat
            label={t('producto:adminPanel.economy.ratio')}
            value={num(credits.summary.sink_source_ratio)}
            tone={credits.summary.inflation_alert ? 'bad' : undefined}
            hint={credits.summary.inflation_alert ? t('producto:adminPanel.economy.inflation') : undefined}
          />
        </Grid>
        <h3 className={styles.subTitle}>{t('producto:adminPanel.economy.byReason')}</h3>
        <BarList
          label={t('producto:adminPanel.economy.byReason')}
          items={Object.entries(credits.summary.by_reason).map(([r, n]) => ({ key: r, label: label('creditReason', r), value: n }))}
          format={(v) => num(v)}
          signed
        />
        <h3 className={styles.subTitle}>{t('producto:adminPanel.economy.entries')}</h3>
        <DataTable
          caption={t('producto:adminPanel.economy.entries')}
          columns={[
            { key: 'when', label: t('producto:adminPanel.cols.when') },
            { key: 'reason', label: t('producto:adminPanel.cols.reason') },
            { key: 'amount', label: t('producto:adminPanel.cols.amount'), numeric: true },
          ]}
          rows={credits.entries.map((e) => ({ when: date(e.created_at), reason: label('creditReason', e.reason), amount: num(e.amount) }))}
        />
      </Section>
    </>
  );
}

// ── Contenido: ¿dónde faltan preguntas y qué se reporta? ─────────────────────
function ContentTab({ range, segment, guard }: TabProps) {
  const { t, i18n } = useTranslation();
  const { num, pct, date } = useFmt();
  const lang = i18n.language === 'en' ? 'en' : 'es';
  const s = useTab(
    () => guard(Promise.all([adminData.parity(), adminData.gaps(lang), adminData.reportsSummary(range, segment), adminData.recentReports()])),
    [range, segment, lang],
  );
  if (!s.data) return <Pending state={s} />;
  const [parity, gaps, reports, recent] = s.data;
  const skills = Object.entries(gaps.coverage).map(([id, c]) => ({ id, name: lang === 'en' ? c.name_en : c.name_es, n: c.question_count }));
  const empty = skills.filter((x) => x.n === 0).length;
  const thinnest = [...skills].sort((a, b) => a.n - b.n).slice(0, 12);
  return (
    <>
      <Section title={t('producto:adminPanel.content.parity')} note={t('producto:adminPanel.content.parityNote')}>
        <Grid>
          <Stat label={t('admin.metrics.esCount')} value={num(parity.es_count)} />
          <Stat label={t('admin.metrics.enCount')} value={num(parity.en_count)} />
          <Stat
            label={t('producto:adminPanel.content.parityPct')}
            value={pct(parity.parity_percent)}
            tone={parity.parity_percent === null ? undefined : parity.parity_percent < 100 ? 'warn' : 'good'}
          />
        </Grid>
      </Section>
      <Section
        title={t('producto:adminPanel.content.gaps')}
        note={t('producto:adminPanel.content.gapsNote', { empty, total: gaps.total_skills })}
      >
        <DataTable
          caption={t('producto:adminPanel.content.gaps')}
          columns={[
            { key: 'skill', label: t('producto:adminPanel.cols.skill') },
            { key: 'n', label: t('producto:adminPanel.cols.questions'), numeric: true },
          ]}
          rows={thinnest.map((x) => ({ skill: x.name || x.id, n: num(x.n) }))}
        />
      </Section>
      <Section title={t('producto:adminPanel.content.reports', { count: range })} note={t('producto:adminPanel.content.reportsTotal', { count: reports.total_reports })}>
        <BarList
          label={t('producto:adminPanel.content.byReason')}
          items={Object.entries(reports.by_reason).map(([r, n]) => ({ key: r, label: t(`admin.reports.reasons.${r}`, { defaultValue: r }), value: n }))}
          format={(v) => num(v)}
        />
        <h3 className={styles.subTitle}>{t('admin.reports.title')}</h3>
        <p className={styles.subNote}>{t('producto:adminPanel.content.recentNote')}</p>
        <DataTable
          caption={t('admin.reports.title')}
          columns={[
            { key: 'when', label: t('producto:adminPanel.cols.when') },
            { key: 'q', label: t('producto:adminPanel.cols.question') },
            { key: 'reason', label: t('producto:adminPanel.cols.reason') },
            { key: 'notes', label: t('producto:adminPanel.cols.notes') },
          ]}
          rows={recent.reports.map((r) => ({
            when: date(r.created_at),
            q: <code>{r.question_id}</code>,
            reason: t(`admin.reports.reasons.${r.reason}`, { defaultValue: r.reason }),
            notes: r.notes ?? '—',
          }))}
        />
      </Section>
    </>
  );
}

// ── Operación: ¿está todo en pie y qué cuesta el tutor? ──────────────────────
function OpsTab({ range, guard }: TabProps) {
  const { t } = useTranslation();
  const { num, date, label } = useFmt();
  const s = useTab(
    () => guard(Promise.all([adminData.health(), adminData.database(), adminData.tutorUsage(range), adminData.deployInfo()])),
    [range],
  );
  if (!s.data) return <Pending state={s} />;
  const [health, db, tutor, deploy] = s.data;
  const ok = health.status === 'healthy' || health.status === 'ok';
  return (
    <>
      {/* Ronda 10: la tarjeta de errores no tenía fuente (la base no guarda
          errores; están en Sentry) y siempre decía «sin dato». Fuera. */}
      <Section title={t('producto:adminPanel.ops.health')} note={`${t('producto:adminPanel.updated', { when: date(health.timestamp) })} ${t('producto:adminPanel.ops.errorsNote')}`}>
        <Grid>
          <Stat label={t('admin.metrics.status')} value={label('health', health.status)} tone={ok ? 'good' : 'bad'} />
          <Stat label={t('admin.metrics.database')} value={label('db', health.database)} />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.ops.tables')} note={t('producto:adminPanel.ops.tablesNote')}>
        <Grid>
          <Stat label={t('admin.metrics.totalUsers')} value={num(db.tables.users)} />
          <Stat label={t('producto:adminPanel.ops.sessions')} value={num(db.tables.study_sessions)} />
          <Stat label={t('producto:adminPanel.ops.responses')} value={num(db.tables.responses)} />
        </Grid>
      </Section>
      <Section title={t('producto:adminPanel.ops.tutor', { count: range })}>
        <DayBars label={t('producto:adminPanel.ops.tutorPerDay')} days={tutor.per_day} windowDays={tutor.days} />
        <DataTable
          caption={t('producto:adminPanel.ops.tutorPerUser')}
          columns={[
            { key: 'email', label: t('producto:adminPanel.cols.user') },
            { key: 'tier', label: t('producto:adminPanel.cols.tier') },
            { key: 'n', label: t('producto:adminPanel.cols.explanations'), numeric: true },
            { key: 'days', label: t('producto:adminPanel.cols.activeDays'), numeric: true },
          ]}
          rows={tutor.per_user.map((u) => ({ email: u.email, tier: label('tier', u.tier ?? 'free'), n: num(u.total_explanations), days: num(u.active_days) }))}
        />
      </Section>
      <Section title={t('producto:adminPanel.ops.deploy')}>
        <Grid>
          <Stat label={t('producto:adminPanel.ops.alembic')} value={deploy.alembic_head ?? t('producto:adminPanel.noData')} />
        </Grid>
      </Section>
    </>
  );
}

// ── Seguridad: ¿alguien está intentando entrar? ──────────────────────────────
function SecurityTab({ guard }: TabProps) {
  const { t } = useTranslation();
  const { num, date, label } = useFmt();
  const s = useTab(() => guard(Promise.all([adminData.authEvents(), adminData.lockouts()])), []);
  if (!s.data) return <Pending state={s} />;
  const [events, locks] = s.data;
  return (
    <>
      <Section title={t('producto:adminPanel.security.lockouts')} note={t('producto:adminPanel.security.lockoutsNote')}>
        <DataTable
          caption={t('producto:adminPanel.security.lockouts')}
          columns={[
            { key: 'email', label: t('producto:adminPanel.cols.email') },
            { key: 'n', label: t('producto:adminPanel.cols.failedAttempts'), numeric: true },
          ]}
          rows={locks.lockouts.map((l) => ({ email: l.email, n: num(l.failed_attempts) }))}
        />
      </Section>
      <Section title={t('producto:adminPanel.security.events')} note={t('producto:adminPanel.security.eventsNote')}>
        <DataTable
          caption={t('producto:adminPanel.security.events')}
          columns={[
            { key: 'when', label: t('producto:adminPanel.cols.when') },
            { key: 'action', label: t('producto:adminPanel.cols.action') },
            { key: 'result', label: t('producto:adminPanel.cols.result') },
            { key: 'ip', label: t('producto:adminPanel.cols.ip') },
          ]}
          rows={events.events.map((e) => ({ when: date(e.timestamp), action: label('authAction', e.action), result: label('authResult', e.result), ip: e.ip ?? '—' }))}
        />
      </Section>
    </>
  );
}

// ── RGPD: ¿hay solicitudes esperando? ────────────────────────────────────────
function GdprTab({ guard }: TabProps) {
  const { t } = useTranslation();
  const { date } = useFmt();
  const s = useTab(() => guard(adminData.deletions()), []);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  // P0-A (2026-11-01): cancelar una baja que pidió el alumno exige un motivo,
  // que queda en el registro (`cancel_deletion`).
  const [cancelling, setCancelling] = useState<string | null>(null);
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const actionKey = useRef<{ identity: string; key: string } | null>(null);
  const forbid = useAdminForbidden();
  if (!s.data) return <Pending state={s} />;
  const deletions = s.data;
  const close = () => { setCancelling(null); setReason(''); actionKey.current = null; };
  const cancel = async () => {
    if (!cancelling || !reason.trim()) return;
    setBusy(true);
    const identity = `${cancelling}:${reason.trim()}`;
    try {
      const command = { reason: reason.trim() };
      const key = actionKey.current?.identity === identity
        ? actionKey.current.key
        : await getAdminIdempotencyKey('cancel_deletion', cancelling, command);
      actionKey.current = { identity, key };
      await adminData.cancelDeletion(cancelling, reason.trim(), key);
      await clearAdminIdempotencyKey('cancel_deletion', cancelling, command);
      setMsg({ ok: true, text: t('producto:adminPanel.gdpr.cancelled') });
      close();
      s.reload();
    } catch (err) {
      forbid(err);
      const twoFactor = err instanceof ApiError && err.message === '2fa_required';
      setMsg({ ok: false, text: twoFactor ? t('admin.users.errors.twoFactor') : t('producto:adminPanel.gdpr.cancelError') });
    } finally {
      setBusy(false);
    }
  };
  return (
    <>
      {/* 47.9 (ronda 7): la exportación es inmediata (export.py) y no deja
          solicitudes, así que no hay tabla de exportaciones; la nota lo dice aquí
          (ronda 11: una sección sin cuerpo estaba de más). */}
      <Section title={t('producto:adminPanel.gdpr.deletions')} note={t('producto:adminPanel.gdpr.exportsNote')}>
        {msg && <p role={msg.ok ? 'status' : 'alert'} className={styles.msg}>{msg.text}</p>}
        {deletions.deletions.length === 0 ? <Empty /> : (
          <DataTable
            caption={t('producto:adminPanel.gdpr.deletions')}
            columns={[
              { key: 'user', label: t('producto:adminPanel.cols.user') },
              { key: 'when', label: t('producto:adminPanel.cols.when') },
              { key: 'act', label: t('producto:adminPanel.cols.action') },
            ]}
            rows={deletions.deletions.map((d) => ({
              user: <code>{d.user_id}</code>,
              when: date(d.created_at),
              act: <Button type="button" size="sm" variant="ghost" onClick={() => setCancelling(d.user_id)}>{t('producto:adminPanel.gdpr.cancel')}</Button>,
            }))}
          />
        )}
      </Section>
      <Modal
        open={cancelling !== null}
        onClose={close}
        title={t('producto:adminPanel.gdpr.cancel')}
        footer={
          <Button type="button" onClick={() => void cancel()} disabled={busy || !reason.trim()}>
            {t('producto:adminPanel.gdpr.confirm')}
          </Button>
        }
      >
        <label className={form.label} htmlFor="admin-gdpr-reason">{t('producto:adminPanel.gdpr.reasonLabel')}</label>
        <textarea
          id="admin-gdpr-reason"
          className={form.control}
          rows={3}
          maxLength={500}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </Modal>
    </>
  );
}
