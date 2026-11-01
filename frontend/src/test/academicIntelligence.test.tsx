/**
 * Academic Intelligence (Slice 5): lo que importa es lo que NO afirma. Con muestra insuficiente las
 * cifras se enseñan pero se dicen no concluyentes; un dato que falta no se pinta como 0.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { renderAdmin } from './adminDesk';
import adminBodies from './fixtures/adminBodies.json';

type Bodies = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any
const BODIES = adminBodies.bodies as Bodies;
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

let calls: { url: string; method: string }[] = [];
let calibration: unknown;
let questions: unknown;
let fail = false;

const clone = <T,>(v: T): T => JSON.parse(JSON.stringify(v)) as T;

beforeEach(async () => {
  await i18n.changeLanguage('es');
  calls = []; fail = false;
  calibration = clone(BODIES['/admin/academic/calibration']);
  questions = clone(BODIES['/admin/academic/questions']);
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({ url, method: (init?.method ?? 'GET').toUpperCase() });
    const path = url.slice(url.indexOf('/admin/')).split('?')[0];
    if (path.startsWith('/admin/academic/') && fail) return json({ detail: 'x' }, 500);
    if (path === '/admin/academic/calibration') return json(calibration);
    if (path === '/admin/academic/questions') return json(questions);
    const body = BODIES[path];
    return json(body ?? {}, body ? 200 : 404);
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); window.sessionStorage.clear(); });

const t = (k: string, o?: Record<string, unknown>) => i18n.t(k, o);
// «Cargando…» también es un `status`: se espera al encabezado, que solo existe con los datos.
const loaded = () => screen.findByRole('heading', { name: t('command.academic.calibrationTitle') });
const notes = () => [...document.querySelectorAll<HTMLElement>('p[data-enough]')];

describe('Academic Intelligence', () => {
  it('con muestra insuficiente enseña las cifras pero dice que no son concluyentes, con los números', async () => {
    renderAdmin('academic');
    await loaded();
    expect(notes().map((n) => n.textContent)).toEqual([
      t('command.academic.insufficient', { n: 412, minN: 3000, users: 9, minUsers: 30 }),
      t('command.academic.insufficient', { n: 388, minN: 3000, users: 9, minUsers: 30 }),
    ]);
    expect(notes().every((n) => n.getAttribute('data-enough') === 'false')).toBe(true);
    // Los dos Brier (0,214 y 0,205) se distinguen: con dos cifras saldrían ambos «0,21».
    expect(screen.getByText('0,214')).toBeInTheDocument();
    expect(screen.getByText('0,205')).toBeInTheDocument();
  });

  it('con muestra suficiente lo dice, y no la marca como insuficiente', async () => {
    (calibration as Bodies).bkt.enough = true;
    renderAdmin('academic');
    await loaded();
    const [bkt, elo] = notes();
    expect(bkt).toHaveTextContent(t('command.academic.sufficient', { n: 412, users: 9 }));
    expect(bkt.getAttribute('data-enough')).toBe('true');
    expect(elo.getAttribute('data-enough')).toBe('false');
  });

  it('un dato que falta no se pinta como 0', async () => {
    Object.assign((calibration as Bodies).elo, { brier: null, ece: null, auc: null });
    renderAdmin('academic');
    await loaded();
    const noData = t('producto:adminPanel.noData');
    // El valor es el hermano del rótulo (el rótulo mismo dice «0 = perfecto»).
    const values = screen.getAllByText(t('command.academic.brier')).map((l) => l.nextElementSibling!);
    expect(values[0]).toHaveTextContent('0,214');
    expect(values[1].textContent).toBe(noData);
  });

  it('la tabla de fiabilidad enseña cada tramo con su n, lo predicho y lo observado', async () => {
    renderAdmin('academic');
    const table = await screen.findByRole('region', { name: t('command.academic.reliability', { model: t('command.academic.model.bkt') }) });
    const rows = within(table).getAllByRole('row').slice(1);
    expect(rows).toHaveLength(2);
    expect(rows[0]).toHaveTextContent('30 % – 40 %');
    expect(rows[0]).toHaveTextContent('150');
    expect(rows[0]).toHaveTextContent('35,2 %');
    expect(rows[0]).toHaveTextContent('40,1 %');
  });

  it('por pregunta: el acierto frente a lo esperado, con signo, y el acierto por versión', async () => {
    renderAdmin('academic');
    const table = await screen.findByRole('region', { name: t('command.academic.questionsTitle') });
    const row = within(table).getAllByRole('row')[1];
    expect(row).toHaveTextContent('q010101001');
    expect(row).toHaveTextContent('+27,13 %'); // acierto 81,25 % − esperado 54,12 %
    expect(row).toHaveTextContent(`${t('command.academic.versionCell', { version: 1, pct: '75 %', n: 40 })} · ${t('command.academic.versionCell', { version: 2, pct: '91,67 %', n: 24 })}`);
    expect(screen.getByText(t('command.academic.questionsNote', { min: 30, eligible: 12, total: 214, multi: 3 }))).toBeInTheDocument();
  });

  it('sin preguntas que listar, lo dice en vez de enseñar una tabla vacía', async () => {
    (questions as Bodies).questions = [];
    renderAdmin('academic');
    await loaded();
    expect(screen.queryByRole('region', { name: t('command.academic.questionsTitle') })).toBeNull();
    expect(screen.getByText(t('producto:adminPanel.empty'))).toBeInTheDocument();
  });

  it('si el servidor falla, error con reintento y no un panel vacío', async () => {
    fail = true;
    renderAdmin('academic');
    expect(await screen.findByText(t('admin.errors.fetchFailed'))).toBeInTheDocument();
    fail = false;
    fireEvent.click(screen.getByRole('button', { name: t('common.retry', { defaultValue: 'Reintentar' }) }));
    await waitFor(() => expect(notes().length).toBe(2));
  });

  it('es solo lectura: todas las peticiones son GET', async () => {
    renderAdmin('academic');
    await loaded();
    expect(calls.filter((c) => c.url.includes('/admin/academic/')).length).toBe(2);
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([]);
  });
});
