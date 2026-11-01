/**
 * Content Studio, lado lectura (Slice 2): el árbol de ficheros, el inspector con la
 * validación estructural y la vista previa del alumno. Lo que más importa aquí no es
 * que pinte, sino lo que NO hace: no guarda nada y no da por buena una pregunta que
 * no se ha podido validar.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { renderAdmin } from './adminDesk';
import adminBodies from './fixtures/adminBodies.json';

const BODIES: Record<string, unknown> = adminBodies.bodies;
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

const TREE = {
  files: [
    { path: 'questions/track01_python/mod01.json', section: 'questions', size: 900, items: 3 },
    { path: 'questions/track01_python/exec.json', section: 'questions', size: 400, items: 1 },
    { path: 'questions/track02_redes/mod02.json', section: 'questions', size: 300, items: 1 },
    { path: 'lessons/track01/leccion.json', section: 'lessons', size: 100, items: 1 },
    { path: 'glossary/track01.json', section: 'glossary', size: 100, items: -1 },
  ],
  total_files: 5,
  unreadable: 1,
};

const mcq = (over: Record<string, unknown> = {}) => ({
  id: 'q1', type: 'mcq',
  question_es: '¿Cuál es un identificador válido?', question_en: 'Which is a valid identifier?',
  options_es: ['2var', 'my-var', 'class', '_my_var'], options_en: ['2var', 'my-var', 'class', '_my_var'],
  correct_index: 3,
  explanation_es: 'Empieza con guion bajo.', explanation_en: 'It starts with an underscore.',
  source: 'CPython docs (https://docs.python.org/3/reference/lexical_analysis.html)',
  ...over,
});

const FILES: Record<string, unknown> = {
  'questions/track01_python/mod01.json': {
    path: 'questions/track01_python/mod01.json', section: 'questions', validator: 'content_qa.structural',
    items: [
      { index: 0, item: mcq(), validation: { checked: true, reason: null, issues: [] } },
      {
        index: 1, item: mcq({ id: 'q2', options_es: ['a1', 'b2', 'c3'] }),
        validation: { checked: true, reason: null, issues: [{ severity: 'CRITICAL', code: 'OPT_COUNT_ES', message: 'options_es has 3 items, expected 4' }] },
      },
      {
        index: 2, item: { id: 'q3', type: 'fill_blank_exec', question_es: 'Completa el código', code: 'x = ___' },
        validation: { checked: false, reason: 'no_validator_for_type', issues: [] },
      },
      {
        // Con opciones, pero de un tipo que la vista previa no conoce: no se dibuja como un test de elección.
        index: 3, item: mcq({ id: 'q4', type: 'code_output' }),
        validation: { checked: false, reason: 'no_validator_for_type', issues: [] },
      },
    ],
  },
};

let calls: { url: string; method: string }[] = [];

beforeEach(async () => {
  await i18n.changeLanguage('es');
  calls = [];
  window.history.replaceState(null, '', '/');
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    calls.push({ url, method: (init?.method ?? 'GET').toUpperCase() });
    const path = url.slice(url.indexOf('/admin/')).split('?')[0];
    if (path === '/admin/content/studio/tree') return json(TREE);
    if (path === '/admin/content/studio/file') {
      const wanted = decodeURIComponent(new URL(url, 'http://x').searchParams.get('path') ?? '');
      const body = FILES[wanted];
      return body ? json(body) : json({ detail: 'content_file_not_found' }, 404);
    }
    const body = BODIES[path];
    return json(body ?? {}, body ? 200 : 404);
  }));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  window.history.replaceState(null, '', '/');
});

const row = (sel: string) => document.querySelector<HTMLButtonElement>(sel)!;

async function openFile(path = 'questions/track01_python/mod01.json') {
  renderAdmin('studio');
  const f = await waitFor(() => {
    const el = document.querySelector<HTMLButtonElement>(`[data-studio-file="${path}"]`);
    expect(el).not.toBeNull();
    return el!;
  });
  fireEvent.click(f);
  await screen.findByText(i18n.t('command.studio.itemsTitle', { path }));
}

describe('Content Studio', () => {
  it('su tarjeta ya se puede abrir y dice la verdad: explorar y validar, no editar', async () => {
    renderAdmin('studio');
    expect(await screen.findByText(i18n.t('command.studio.readOnly'))).toBeInTheDocument();
    expect(i18n.t('command.ws.contentStudio.desc')).not.toMatch(/editar, versionar y publicar/i);
  });

  it('agrupa los ficheros por carpeta y solo de la sección elegida; avisa de los ilegibles', async () => {
    renderAdmin('studio');
    await screen.findByText(i18n.t('command.studio.unreadable', { count: 1 }));
    expect(row('[data-studio-file="questions/track01_python/mod01.json"]')).toBeTruthy();
    expect(row('[data-studio-file="questions/track02_redes/mod02.json"]')).toBeTruthy();
    expect(document.querySelector('[data-studio-file="lessons/track01/leccion.json"]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: i18n.t('command.studio.section.lessons') }));
    expect(row('[data-studio-file="lessons/track01/leccion.json"]')).toBeTruthy();
    expect(document.querySelector('[data-studio-file="questions/track01_python/mod01.json"]')).toBeNull();
  });

  it('el filtro reduce la lista y, sin coincidencias, lo dice', async () => {
    renderAdmin('studio');
    await screen.findByText(i18n.t('command.studio.unreadable', { count: 1 }));
    const input = screen.getByRole('searchbox', { name: i18n.t('command.studio.filter') });
    fireEvent.change(input, { target: { value: 'redes' } });
    expect(document.querySelector('[data-studio-file="questions/track01_python/mod01.json"]')).toBeNull();
    expect(row('[data-studio-file="questions/track02_redes/mod02.json"]')).toBeTruthy();
    fireEvent.change(input, { target: { value: 'zzz' } });
    expect(screen.getByText(i18n.t('command.studio.noFiles'))).toBeInTheDocument();
  });

  it('la vista previa enseña el enunciado, las opciones, la correcta, la explicación y la fuente — en ES y en EN', async () => {
    await openFile();
    fireEvent.click(row('[data-studio-item="q1"]'));
    const preview = await waitFor(() => {
      const el = document.querySelector<HTMLElement>('[data-preview="choice"]');
      expect(el).not.toBeNull();
      return el!;
    });
    expect(within(preview).getByText('¿Cuál es un identificador válido?')).toBeInTheDocument();
    expect(within(preview).getAllByRole('listitem')).toHaveLength(4);
    expect(preview.querySelector('[data-correct="true"]')).toHaveTextContent('_my_var');
    expect(within(preview).getByText(/Empieza con guion bajo/)).toBeInTheDocument();
    expect(within(preview).getByRole('link')).toHaveAttribute('href', 'https://docs.python.org/3/reference/lexical_analysis.html');

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(within(document.querySelector<HTMLElement>('[data-preview="choice"]')!).getByText('Which is a valid identifier?')).toBeInTheDocument();
  });

  it('un aviso se ve con su código y su gravedad; sin avisos se dice, y se aclara qué compara el validador', async () => {
    await openFile();
    fireEvent.click(row('[data-studio-item="q2"]'));
    const code = await screen.findByText('OPT_COUNT_ES');
    expect(code.closest('li')).toHaveAttribute('data-severity', 'CRITICAL');
    expect(screen.getByText(/sin distinguir mayúsculas/)).toBeInTheDocument();
    fireEvent.click(row('[data-studio-item="q1"]'));
    expect(await screen.findByText(i18n.t('command.studio.validation.none'))).toBeInTheDocument();
  });

  it('lo que no se puede validar NO se da por correcto, y su vista previa no se inventa', async () => {
    await openFile();
    fireEvent.click(row('[data-studio-item="q3"]'));
    expect(await screen.findByText(i18n.t('command.studio.validation.notChecked', { type: 'fill_blank_exec' }))).toBeInTheDocument();
    expect(screen.queryByText(i18n.t('command.studio.validation.none'))).toBeNull();
    expect(document.querySelector('[data-preview="unsupported"]')).not.toBeNull();
    expect(document.querySelector('[data-preview="choice"]')).toBeNull();
    // En la lista, la fila lo marca «sin validar» en vez de «0 avisos».
    expect(row('[data-studio-item="q3"]')).toHaveTextContent(i18n.t('command.studio.notChecked'));
  });

  it('un tipo desconocido con opciones tampoco se dibuja como pregunta de elección', async () => {
    await openFile();
    fireEvent.click(row('[data-studio-item="q4"]'));
    await waitFor(() => expect(document.querySelector('[data-preview="unsupported"]')).not.toBeNull());
    expect(document.querySelector('[data-preview="choice"]')).toBeNull();
  });

  it('es solo lectura: todas las peticiones son GET', async () => {
    await openFile();
    fireEvent.click(row('[data-studio-item="q1"]'));
    await screen.findByText(i18n.t('command.studio.validation.none'));
    const studio = calls.filter((c) => c.url.includes('/admin/content/studio/'));
    expect(studio.length).toBeGreaterThanOrEqual(2);
    expect(calls.filter((c) => c.method !== 'GET')).toEqual([]);
    // Y la ruta del fichero viaja codificada, no pegada a la URL.
    expect(studio.find((c) => c.url.includes('/file'))!.url).toContain(encodeURIComponent('questions/track01_python/mod01.json'));
  });

  it('un fichero que el servidor no encuentra se muestra como error con reintento, no como vacío', async () => {
    renderAdmin('studio');
    const f = await waitFor(() => {
      const el = document.querySelector<HTMLButtonElement>('[data-studio-file="questions/track01_python/exec.json"]');
      expect(el).not.toBeNull();
      return el!;
    });
    fireEvent.click(f);
    expect(await screen.findByText(i18n.t('admin.errors.fetchFailed'))).toBeInTheDocument();
    expect(screen.queryByText(i18n.t('command.studio.pickFile'))).toBeNull();
  });
});
