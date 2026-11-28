/**
 * 47.9: el cliente del panel del dueño llama justo a los endpoints del contrato
 * compartido (backend/tests/fixtures/admin_contract.json), con las mismas
 * consultas, y a ninguno más. El backend comprueba en test_admin_contract.py que
 * cada uno devuelve los campos que el panel lee; si aquí aparece un endpoint que
 * el contrato no tiene, nadie habría comprobado sus campos.
 *
 * Ronda 2 del verificador §7: entran las lecturas de 44.x que el panel monta
 * (referidos, usuarios, ficha, registro), los campos de dentro de las listas
 * (`lista[].campo`) y de los mapas (`mapa.*.campo`), y una prueba de que la
 * pantalla, pestaña a pestaña, dispara de verdad cada lectura del contrato.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react';
import i18n from '../i18n';
import type { Tab } from '../components/admin/AdminTabs';
import { openAdminTab, renderAdmin } from './adminDesk';
import { adminData, adminEconomy, adminModeration, adminUsers } from '../services/api';
import type { AdminKpiDashboard } from '../services/api';
import adminBodies from './fixtures/adminBodies.json';

const CONTRACT: Record<string, Record<string, string>> = JSON.parse(
  readFileSync(join(__dirname, '../../../backend/tests/fixtures/admin_contract.json'), 'utf8'),
).endpoints;
const BODIES = adminBodies.bodies as Record<string, unknown>;
const USER_ID = (BODIES['/admin/users/{user_id}'] as { id: string }).id;
// El fichero real del banco que fija el contrato (la consulta lleva su ruta codificada).
const STUDIO_FILE = 'questions/track01_python_basics/mod0101_variables.json';

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

/** Ruta de la URL pedida, desde `/admin/`, con el id de la ficha como en el contrato. */
const asContract = (url: string) => url.slice(url.indexOf('/admin/')).replace(USER_ID, '{user_id}');

function stubFetch(urls: string[], withBodies: boolean) {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL) => {
    const path = asContract(String(input));
    urls.push(path);
    const body = withBodies ? BODIES[path.split('?')[0]] : {};
    return new Response(JSON.stringify(body ?? {}), { status: body ? 200 : 404, headers: { 'Content-Type': 'application/json' } });
  }));
}

const IS: Record<string, (v: unknown) => boolean> = {
  number: (v) => typeof v === 'number', string: (v) => typeof v === 'string', null: (v) => v === null,
  boolean: (v) => typeof v === 'boolean', array: (v) => Array.isArray(v),
  object: (v) => typeof v === 'object' && v !== null && !Array.isArray(v),
};

/** Problemas de `parts` en `node`; las colecciones vacías se apuntan en `empty`. */
function check(node: unknown, parts: string[], spec: string, path: string, empty: Set<string>): string[] {
  if (parts.length === 0) {
    return spec.split('|').some((t) => IS[t]?.(node)) ? [] : [`${path}=${JSON.stringify(node)} no es ${spec}`];
  }
  const [part, ...rest] = parts;
  if (part === '*') {
    if (!IS.object(node)) return [`${path}: no es un mapa`];
    const values = Object.values(node as object);
    if (values.length === 0) empty.add(path);
    return values.flatMap((v) => check(v, rest, spec, path, empty));
  }
  const key = part.replace(/\[\]$/, '');
  const child = IS.object(node) ? (node as Record<string, unknown>)[key] : undefined;
  if (child === undefined) return [`${path}: falta`];
  if (part.endsWith('[]')) {
    if (!Array.isArray(child)) return [`${path}: no es una lista`];
    if (child.length === 0) empty.add(path);
    return child.flatMap((v) => check(v, rest, spec, path, empty));
  }
  return check(child, rest, spec, path, empty);
}

describe('contrato del panel del dueño (47.9)', () => {
  it('el tipo de KPI representa el payload completo, incluido NPS sin dato', () => {
    const dashboard = BODIES['/admin/kpi/dashboard'] as AdminKpiDashboard;
    expect(dashboard.segment).toBe('all');
    expect(dashboard.kpis.nps.value).toBeNull();
    expect(Object.keys(dashboard.kpis).sort()).toEqual([
      'k_factor', 'mrr_usd', 'nps', 'paying', 'referral_pct', 'registered', 'retention_d30',
    ]);
  });

  it('cada lectura del cliente es un endpoint del contrato, y cada endpoint se lee', async () => {
    const urls: string[] = [];
    stubFetch(urls, false);
    // Los valores del contrato: 30 días, todos los segmentos, español.
    await Promise.all([
      adminData.kpi('all'), adminData.users(30, 'all'), adminData.funnel('all'), adminData.ttfq('all'),
      adminData.engagement(30, 'all'), adminData.mrr('all'), adminData.conversions(30, 'all'),
      adminData.churn(30, 'all'), adminData.kFactor('all'), adminData.scorecard(30, 'all'),
      adminData.credits(30, 'all'), adminData.parity(), adminData.gaps('es'),
      adminData.reportsSummary(30, 'all'), adminData.recentReports(), adminData.health(),
      adminData.database(), adminData.tutorUsage(30), adminData.deployInfo(),
      adminData.authEvents(), adminData.lockouts(), adminData.deletions(),
      adminEconomy.referrals(['activated', 'credited']), adminUsers.search('test'), adminUsers.detail(USER_ID), adminUsers.log(),
      adminModeration.reports(),
      adminData.studioTree(), adminData.studioFile(STUDIO_FILE),
      adminData.academicCalibration(), adminData.academicQuestions(),
    ]);
    expect(urls.sort()).toEqual(Object.keys(CONTRACT).sort());
  });

  it('el cliente no expone lecturas sin contrato', () => {
    const reads = Object.keys(adminData).filter((k) => k !== 'cancelDeletion');
    // + referidos (adminEconomy.referrals), búsqueda, ficha y registro (adminUsers) y
    // la bandeja de reportes (adminModeration.reports; `resolve` escribe, no lee).
    expect(reads.length + 5).toBe(Object.keys(CONTRACT).length);
  });

  it('las respuestas simuladas (vitest y e2e) cumplen cada campo, en cada elemento, y ninguna lista viene vacía', () => {
    // El mock viejo de e2e/admin.spec inventaba campos; el primero de 47.9 inventaba
    // un 0 donde el backend mandaba «low» y el segundo, «sin dato» como valor.
    const problems: string[] = [];
    const empty = new Set<string>();
    for (const [endpoint, paths] of Object.entries(CONTRACT)) {
      const body = BODIES[endpoint.split('?')[0]];
      if (body === undefined) { problems.push(`${endpoint}: sin respuesta`); continue; }
      for (const [p, spec] of Object.entries(paths)) problems.push(...check(body, p.split('.'), spec, `${endpoint} ${p}`, empty));
    }
    expect(problems).toEqual([]);
    expect([...empty]).toEqual([]);
  });

  it('la pantalla, pestaña a pestaña, dispara cada lectura del contrato', async () => {
    await i18n.changeLanguage('es');
    const urls: string[] = [];
    stubFetch(urls, true);
    renderAdmin();
    await screen.findAllByTestId(/^kpi-/);
    for (const tab of ['growth', 'revenue', 'economy', 'content', 'ops', 'security', 'gdpr', 'reports', 'log', 'users']) {
      openAdminTab(tab as Tab);
      await screen.findAllByRole('heading', { level: 2 });
      await new Promise((r) => setTimeout(r, 30));
    }
    // El Studio lee el árbol al abrirse y el fichero al elegirlo.
    openAdminTab('studio');
    fireEvent.click(await waitFor(() => {
      const el = document.querySelector<HTMLButtonElement>(`[data-studio-file="${STUDIO_FILE}"]`);
      expect(el).not.toBeNull();
      return el!;
    }));
    await screen.findByText(i18n.t('command.studio.itemsTitle', { path: STUDIO_FILE }));
    openAdminTab('academic');
    await screen.findByRole('heading', { name: i18n.t('command.academic.questionsTitle') });
    openAdminTab('users');
    fireEvent.change(screen.getByLabelText(i18n.t('admin.users.searchLabel')), { target: { value: 'test' } });
    fireEvent.click(screen.getByRole('button', { name: i18n.t('admin.users.search') }));
    fireEvent.click(await screen.findByRole('button', { name: /anabanana/ }));
    await screen.findByText('ana@example.com');
    expect([...new Set(urls)].sort()).toEqual(Object.keys(CONTRACT).sort());
  });
});
