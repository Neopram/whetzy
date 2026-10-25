/**
 * 47.9: el cliente del panel del dueño llama justo a los endpoints del contrato
 * compartido (backend/tests/fixtures/admin_contract.json), con las mismas
 * consultas, y a ninguno más. El backend comprueba en test_admin_contract.py que
 * cada uno devuelve los campos que el panel lee; si aquí aparece un endpoint que
 * el contrato no tiene, nadie habría comprobado sus campos.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { adminData } from '../services/api';
import adminBodies from './fixtures/adminBodies.json';

const CONTRACT: Record<string, Record<string, string>> = JSON.parse(
  readFileSync(join(__dirname, '../../../backend/tests/fixtures/admin_contract.json'), 'utf8'),
).endpoints;

afterEach(() => vi.unstubAllGlobals());

async function urlsCalled(): Promise<string[]> {
  const urls: string[] = [];
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    urls.push(String(url));
    return new Response('{}', { status: 200, headers: { 'Content-Type': 'application/json' } });
  }));
  // Los valores del contrato: 30 días, todos los segmentos, español.
  await Promise.all([
    adminData.kpi('all'), adminData.users(30, 'all'), adminData.funnel('all'), adminData.ttfq('all'),
    adminData.engagement(30, 'all'), adminData.mrr('all'), adminData.conversions(30, 'all'),
    adminData.churn(30, 'all'), adminData.kFactor('all'), adminData.scorecard(30, 'all'),
    adminData.credits(30, 'all'), adminData.parity(), adminData.gaps('es'),
    adminData.reportsSummary(30, 'all'), adminData.recentReports(), adminData.health(),
    adminData.errors(), adminData.database(), adminData.tutorUsage(30), adminData.deployInfo(),
    adminData.authEvents(), adminData.lockouts(), adminData.exports(), adminData.deletions(),
  ]);
  return urls.map((u) => u.slice(u.indexOf('/admin/')));
}

describe('contrato del panel del dueño (47.9)', () => {
  it('cada lectura del cliente es un endpoint del contrato, y cada endpoint se lee', async () => {
    const called = (await urlsCalled()).sort();
    expect(called).toEqual(Object.keys(CONTRACT).sort());
  });

  it('el cliente no expone lecturas sin contrato', () => {
    const reads = Object.keys(adminData).filter((k) => k !== 'cancelDeletion');
    expect(reads).toHaveLength(Object.keys(CONTRACT).length);
  });

  it('las respuestas simuladas (vitest y e2e) tienen cada campo del contrato, con su tipo', () => {
    // El mock viejo de e2e/admin.spec inventaba campos; el primero de 47.9 inventaba
    // un 0 donde el backend mandaba la cadena «low» (verificador §7). Por eso, tipos.
    const is: Record<string, (v: unknown) => boolean> = {
      number: (v) => typeof v === 'number', string: (v) => typeof v === 'string', null: (v) => v === null,
      boolean: (v) => typeof v === 'boolean', array: (v) => Array.isArray(v),
      object: (v) => typeof v === 'object' && v !== null && !Array.isArray(v),
    };
    const bodies = adminBodies.bodies as Record<string, unknown>;
    const problems: string[] = [];
    for (const [endpoint, paths] of Object.entries(CONTRACT)) {
      const body = bodies[endpoint.split('?')[0]];
      if (body === undefined) { problems.push(`${endpoint}: sin respuesta`); continue; }
      for (const [p, spec] of Object.entries(paths)) {
        let node: unknown = body;
        for (const part of p.split('.')) node = (node as Record<string, unknown> | undefined)?.[part];
        if (node === undefined) problems.push(`${endpoint}: falta ${p}`);
        else if (!spec.split('|').some((t) => is[t]?.(node))) problems.push(`${endpoint}: ${p}=${JSON.stringify(node)} no es ${spec}`);
      }
    }
    expect(problems).toEqual([]);
  });
});
