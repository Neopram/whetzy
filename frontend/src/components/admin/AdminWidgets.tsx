import type { ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { AdminKpi } from '../../services/api';
import { ProgressBar } from '../common/ProgressBar';
import styles from './AdminWidgets.module.css';

/** 47.9: piezas del panel del dueño. Ninguna inventa un valor: lo que el
 *  backend no tiene se dice («sin dato») y las listas vacías lo dicen también. */

export function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <section className={styles.section}>
      <h2 className={styles.sectionTitle}>{title}</h2>
      {note && <p className={styles.note}>{note}</p>}
      {children}
    </section>
  );
}

export function Grid({ children }: { children: ReactNode }) {
  return <div className={styles.grid}>{children}</div>;
}

export function Stat({ label, value, hint, tone }: { label: string; value: ReactNode; hint?: string; tone?: 'good' | 'warn' | 'bad' }) {
  return (
    <div className={styles.stat} data-tone={tone}>
      <span className={styles.statLabel}>{label}</span>
      <span className={styles.statValue}>{value}</span>
      {hint && <span className={styles.statHint}>{hint}</span>}
    </div>
  );
}

export function useFmt() {
  const { t, i18n } = useTranslation();
  const nf = new Intl.NumberFormat(i18n.language === 'en' ? 'en-US' : 'es-ES', { maximumFractionDigits: 2 });
  const noData = t('producto:adminPanel.noData');
  // Una fracción pequeña (un K de 3/1000) no puede leerse como «0» medido: por
  // debajo de 1 se dan dos cifras significativas (verificador §7, ronda 7).
  const small = new Intl.NumberFormat(i18n.language === 'en' ? 'en-US' : 'es-ES', { maximumSignificantDigits: 2 });
  const fmt = (v: number) => (v !== 0 && Math.abs(v) < 1 ? small.format(v) : nf.format(v));
  const num = (v: number | null | undefined) => (v === null || v === undefined ? noData : fmt(v));
  const pct = (v: number | null | undefined) => (v === null || v === undefined ? noData : `${fmt(v)} %`);
  // Las tasas que el backend da como fracción (0–1) se pintan en %.
  const frac = (v: number | null | undefined) => (v === null || v === undefined ? noData : pct(v * 100));
  // Un valor del backend (estado, origen, acción) se traduce; si no hay clave, se
  // enseña tal cual antes que inventarle un nombre.
  const label = (group: string, raw: string | null | undefined) =>
    raw === null || raw === undefined || raw === '' ? noData : t(`producto:adminPanel.enum.${group}.${raw}`, { defaultValue: raw });
  const money = (v: number | null | undefined) =>
    v === null || v === undefined ? t('producto:adminPanel.noData') : `${nf.format(v)} USD`;
  // Una fecha que no se puede leer no se pinta como «Invalid Date».
  const date = (iso: string | null | undefined) => {
    const d = iso ? new Date(iso) : null;
    return d && !Number.isNaN(d.getTime()) ? d.toLocaleString(i18n.language === 'en' ? 'en-US' : 'es-ES') : '—';
  };
  return { num, pct, frac, label, money, date };
}

/** Un KPI con sus objetivos M3/M6/M12 (ADR-32): el valor, el siguiente objetivo
 *  y cuánto falta, en barra. Sin dato, lo dice y no pinta barra. */
export function KpiCard({ label, kpi, unit }: { label: string; kpi: AdminKpi; unit?: '%' | 'USD' }) {
  const { t } = useTranslation();
  const { num } = useFmt();
  const v = kpi.value;
  const goals = (['m3', 'm6', 'm12'] as const)
    .map((m) => ({ m, goal: kpi.objectives[m] }))
    .filter((g): g is { m: 'm3' | 'm6' | 'm12'; goal: number } => typeof g.goal === 'number');
  const next = typeof v === 'number' ? goals.find((g) => v < g.goal) : undefined;
  const shown = typeof v === 'number' ? `${num(v)}${unit ? ` ${unit}` : ''}` : num(v);
  return (
    <div className={styles.kpi} data-testid={`kpi-${label}`}>
      <span className={styles.statLabel}>{label}</span>
      <span className={styles.statValue}>{shown}</span>
      {typeof v === 'number' && next && (
        <>
          <ProgressBar value={v} max={next.goal} label={t('producto:adminPanel.kpi.progress', { name: label })} height={8} color="var(--le-brand)" />
          <span className={styles.statHint}>
            {t('producto:adminPanel.kpi.next', { value: `${num(next.goal)}${unit ? ` ${unit}` : ''}`, milestone: next.m.toUpperCase() })}
          </span>
        </>
      )}
      {typeof v === 'number' && goals.length > 0 && !next && (
        <span className={styles.statHint} data-tone="good">{t('producto:adminPanel.kpi.reached')}</span>
      )}
      {goals.length === 0 && <span className={styles.statHint}>{t('producto:adminPanel.kpi.noGoal')}</span>}
    </div>
  );
}

/** Barras horizontales, cada una a escala de la mayor; el número va escrito. */
/** Barras horizontales. Con `signed`, la barra mide el valor absoluto y la cifra
 *  lleva su signo (+ entra, − sale): un mismo listado mezcla grifos y sumideros. */
export function BarList({ items, label, format, signed = false }: { items: { key: string; label: string; value: number }[]; label: string; format?: (v: number) => string; signed?: boolean }) {
  const { t } = useTranslation();
  const max = Math.max(1, ...items.map((i) => Math.abs(i.value)));
  const shown = (v: number) => {
    const text = format ? format(signed ? Math.abs(v) : v) : String(signed ? Math.abs(v) : v);
    return signed && v !== 0 ? `${v < 0 ? '−' : '+'}${text}` : text;
  };
  if (items.length === 0) return <Empty />;
  return (
    <ul className={styles.bars} aria-label={label}>
      {items.map((i) => (
        <li key={i.key} className={styles.barRow}>
          <span className={styles.barLabel}>{i.label}</span>
          <span className={styles.barTrack} aria-hidden="true">
            <span className={styles.barFill} style={{ width: `${(Math.abs(i.value) / max) * 100}%` }} />
          </span>
          <span className={styles.barValue}>{shown(i.value)}</span>
        </li>
      ))}
      <li className={styles.srOnly}>{t('producto:adminPanel.barsNote')}</li>
    </ul>
  );
}

/** Las `n` fechas (UTC, AAAA-MM-DD) que acaban hoy, de la más vieja a hoy. */
function lastDays(n: number): string[] {
  const today = Date.UTC(new Date().getUTCFullYear(), new Date().getUTCMonth(), new Date().getUTCDate());
  return Array.from({ length: n }, (_, i) => new Date(today - (n - 1 - i) * 86_400_000).toISOString().slice(0, 10));
}

/** Serie diaria en barras verticales (SVG), una por día del periodo: el backend
 *  solo manda los días con uso, y sin rellenar los huecos las barras quedaban
 *  juntas y el lector oía «en 4 días» de un periodo de 30 (ronda 11). */
export function DayBars({ days: data, windowDays, label }: { days: { day: string; total: number }[]; windowDays: number; label: string }) {
  const { t } = useTranslation();
  if (data.length === 0) return <Empty />;
  const byDay = new Map(data.map((d) => [d.day, d.total]));
  const days = lastDays(windowDays).map((day) => ({ day, total: byDay.get(day) ?? 0 }));
  const max = Math.max(1, ...days.map((d) => d.total));
  const w = 12;
  const gap = 4;
  const h = 80;
  const total = days.reduce((s, d) => s + d.total, 0);
  const active = days.filter((d) => d.total > 0).length;
  return (
    <svg
      className={styles.dayBars}
      viewBox={`0 0 ${days.length * (w + gap)} ${h}`}
      role="img"
      aria-label={t('producto:adminPanel.dayBars', { label, total, days: windowDays, active })}
      preserveAspectRatio="none"
    >
      {days.map((d, i) => {
        const bh = d.total === 0 ? 0 : Math.max(1, (d.total / max) * (h - 4));
        return (
          <rect key={d.day} x={i * (w + gap)} y={h - bh} width={w} height={bh} rx={2}>
            <title>{`${d.day}: ${d.total}`}</title>
          </rect>
        );
      })}
    </svg>
  );
}

export function DataTable({ caption, columns, rows }: {
  caption: string;
  columns: { key: string; label: string; numeric?: boolean }[];
  rows: Record<string, ReactNode>[];
}) {
  if (rows.length === 0) return <Empty />;
  return (
    // Región con foco: a 390 px la tabla se desliza dentro y la página no.
    <div className={styles.tableWrap} role="region" aria-label={caption} tabIndex={0}>
      <table className={styles.table}>
        <caption className={styles.srOnly}>{caption}</caption>
        <thead>
          <tr>{columns.map((c) => <th key={c.key} scope="col" data-numeric={c.numeric || undefined}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{columns.map((c) => <td key={c.key} data-numeric={c.numeric || undefined}>{r[c.key]}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Empty() {
  const { t } = useTranslation();
  return <p className={styles.empty}>{t('producto:adminPanel.empty')}</p>;
}

export function Chip({ tone, children }: { tone?: 'good' | 'warn' | 'bad'; children: ReactNode }) {
  return <span className={styles.chip} data-tone={tone}>{children}</span>;
}
