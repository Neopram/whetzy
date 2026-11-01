/**
 * Content Studio, borradores (Slice 3). Lo que importa: un borrador solo vive en la ventana (y la
 * ventana avisa al cerrarse), el parche sale del servidor y nada se guarda.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react';
import i18n from '../i18n';
import { renderAdmin } from './adminDesk';
import adminBodies from './fixtures/adminBodies.json';

const BODIES = adminBodies.bodies as Record<string, unknown>;
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
const t = (k: string, o?: Record<string, unknown>) => i18n.t(k, o);

const PATH = 'questions/track01_python/mod01.json';
const mcq = {
  id: 'q1', type: 'mcq', skill_id: 'sk010101',
  question_es: '¿Cuál es un identificador válido?', question_en: 'Which is a valid identifier?',
  options_es: ['2var', 'my-var', 'class', '_my_var'], options_en: ['2var', 'my-var', 'class', '_my_var'],
  correct_index: 3, explanation_es: 'Empieza con guion bajo.', explanation_en: 'It starts with an underscore.',
  source: 'CPython docs',
};
const FILE = {
  path: PATH, section: 'questions', validator: 'content_qa.structural',
  items: [
    { index: 0, item: mcq, validation: { checked: true, reason: null, issues: [] }, db: { content_version: 2, elo_updates: 7, responses: 12 } },
    { index: 1, item: { id: 'q3', type: 'fill_blank_exec', question_es: 'Completa', code: 'x = ___' }, validation: { checked: false, reason: 'no_validator_for_type', issues: [] }, db: null },
  ],
};
const EFFECTS = { in_database: true, from_version: 2, to_version: 3, responses: 12, elo_updates: 7, notes: ['version_bump', 'old_responses_keep_old_version', 'calibration_not_reseeded', 'answer_key_changed'] };
const PATCH = { patch: `--- a/content/${PATH}\n+++ b/content/${PATH}\n@@ -1 +1 @@\n-x\n+y\n`, changes: [{ index: 0, id: 'q1', fields: ['correct_index'], bumps_version: true, effects: EFFECTS }] };

let posts: { path: string; body: any }[] = []; // eslint-disable-line @typescript-eslint/no-explicit-any
let methods: string[] = [];
let diffResponse: () => Response = () => json(PATCH);

beforeEach(async () => {
  await i18n.changeLanguage('es');
  posts = []; methods = []; diffResponse = () => json(PATCH);
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const method = (init?.method ?? 'GET').toUpperCase();
    methods.push(method);
    const path = url.slice(url.indexOf('/admin/')).split('?')[0];
    if (path === '/admin/content/studio/tree') return json({ files: [{ path: PATH, section: 'questions', size: 1, items: 2 }], total_files: 1, unreadable: 0 });
    if (path === '/admin/content/studio/file') return json(FILE);
    if (path === '/admin/content/studio/validate') {
      const body = JSON.parse(String(init?.body));
      posts.push({ path, body });
      const dup = Array.isArray(body.fields.options_es) && new Set(body.fields.options_es).size < 4;
      return json({ checked: true, reason: null, issues: dup ? [{ severity: 'HIGH', code: 'DUPLICATE_OPTIONS_ES', message: 'dup' }] : [] });
    }
    if (path === '/admin/content/studio/diff') { posts.push({ path, body: JSON.parse(String(init?.body)) }); return diffResponse(); }
    const body = BODIES[path];
    return json(body ?? {}, body ? 200 : 404);
  }));
});
afterEach(() => { cleanup(); vi.unstubAllGlobals(); window.sessionStorage.clear(); });

async function openItem(id = 'q1') {
  renderAdmin('studio');
  fireEvent.click(await waitFor(() => { const e = document.querySelector<HTMLButtonElement>(`[data-studio-file="${PATH}"]`); expect(e).not.toBeNull(); return e!; }));
  fireEvent.click(await waitFor(() => { const e = document.querySelector<HTMLButtonElement>(`[data-studio-item="${id}"]`); expect(e).not.toBeNull(); return e!; }));
}
const startEditing = async () => fireEvent.click(await screen.findByRole('button', { name: t('command.studio.draft.edit') }));
const field = (label: string) => screen.getByLabelText(label) as HTMLInputElement | HTMLTextAreaElement;
const dockDirty = () => document.querySelector('[data-cc-dock="contentStudio"] [role="img"]');

describe('Content Studio: borradores', () => {
  it('editar cambia la vista previa, marca el elemento y avisa a la ventana de cambios sin guardar', async () => {
    await openItem();
    await startEditing();
    expect(dockDirty()).toBeNull();
    fireEvent.change(field(t('command.studio.draft.explanation_es')), { target: { value: 'Otra explicación' } });
    expect(within(document.querySelector<HTMLElement>('[data-preview="choice"]')!).getByText(/Otra explicación/)).toBeInTheDocument();
    expect(document.querySelector('[data-studio-item="q1"]')).toHaveTextContent(t('command.studio.draft.editing'));
    await waitFor(() => expect(dockDirty()).not.toBeNull());
    expect(screen.getByText(t('command.studio.draft.unsaved'))).toBeInTheDocument();
  });

  it('dejar un campo igual que el fichero lo quita del borrador: ya no hay cambios sin guardar', async () => {
    await openItem();
    await startEditing();
    const f = field(t('command.studio.draft.source'));
    fireEvent.change(f, { target: { value: 'otra' } });
    await waitFor(() => expect(dockDirty()).not.toBeNull());
    fireEvent.change(f, { target: { value: 'CPython docs' } });
    await waitFor(() => expect(dockDirty()).toBeNull());
    expect(document.querySelector('[data-patch-panel]')).toBeNull();
  });

  it('valida el borrador en el servidor tal como quedaría, y enseña sus avisos', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.option', { n: 2, lang: 'ES' })), { target: { value: '2var' } }); // duplica la 1
    expect(await screen.findByText('DUPLICATE_OPTIONS_ES', {}, { timeout: 3000 })).toBeInTheDocument();
    expect(posts.at(-1)).toEqual({ path: '/admin/content/studio/validate', body: { path: PATH, index: 0, fields: { options_es: ['2var', '2var', 'class', '_my_var'] } } });
    expect(screen.getByRole('heading', { name: t('command.studio.draft.liveValidation') })).toBeInTheDocument();
  });

  it('prepara el parche, traduce sus efectos y lo deja descargar', async () => {
    const created: Blob[] = [];
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: (b: Blob) => { created.push(b); return 'blob:x'; }, revokeObjectURL: vi.fn() }));
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.correctIndex')), { target: { value: '1' } });
    fireEvent.click(await screen.findByRole('button', { name: t('command.studio.draft.prepare') }));
    await screen.findByText(t('command.studio.draft.notes.version_bump', { from: 2, to: 3 }));
    expect(posts.at(-1)!.body).toEqual({ path: PATH, edits: [{ index: 0, fields: { correct_index: 1 } }] });
    expect(screen.getByText(t('command.studio.draft.notes.old_responses_keep_old_version', { n: 12 }))).toBeInTheDocument();
    expect(screen.getByText(t('command.studio.draft.notes.calibration_not_reseeded', { n: 7 }))).toBeInTheDocument();
    expect(screen.getByText(t('command.studio.draft.notes.answer_key_changed'))).toBeInTheDocument();
    expect((document.querySelector('[data-patch-text]') as HTMLTextAreaElement).value).toBe(PATCH.patch);
    fireEvent.click(screen.getByRole('button', { name: t('command.studio.draft.download') }));
    expect(created).toHaveLength(1);
    expect(await created[0].text()).toBe(PATCH.patch);
  });

  it('si el borrador cambia, el parche viejo se retira en vez de enseñarse como actual', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    fireEvent.click(await screen.findByRole('button', { name: t('command.studio.draft.prepare') }));
    await screen.findByText(t('command.studio.draft.notes.version_bump', { from: 2, to: 3 }));
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'ab' } });
    await waitFor(() => expect(document.querySelector('[data-patch-text]')).toBeNull());
  });

  it('un error del servidor sale traducido, no como código crudo', async () => {
    diffResponse = () => json({ detail: { code: 'not_canonical_format', detail: '' } }, 422);
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    fireEvent.click(await screen.findByRole('button', { name: t('command.studio.draft.prepare') }));
    expect(await screen.findByText(t('command.studio.draft.errors.not_canonical_format'))).toBeInTheDocument();
  });

  it('cambiar de elemento cierra el formulario pero conserva el borrador de cada uno', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    fireEvent.click(document.querySelector<HTMLButtonElement>('[data-studio-item="q3"]')!);
    await screen.findByText(t('command.studio.draft.notEditable'));
    fireEvent.click(document.querySelector<HTMLButtonElement>('[data-studio-item="q1"]')!);
    const edit = await screen.findByRole('button', { name: t('command.studio.draft.edit') });
    expect(edit).toHaveAttribute('aria-pressed', 'false'); // el formulario se cerró…
    expect(document.querySelector('[data-draft-form]')).toBeNull();
    expect(document.querySelector('[data-studio-item="q1"]')).toHaveTextContent(t('command.studio.draft.editing')); // …el borrador no
    fireEvent.click(edit);
    expect(field(t('command.studio.draft.source')).value).toBe('a');
  });

  it('un tipo de pregunta que no se edita lo dice y no ofrece editar', async () => {
    await openItem('q3');
    expect(await screen.findByText(t('command.studio.draft.notEditable'))).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: t('command.studio.draft.edit') })).toBeNull();
  });

  it('descartar el borrador del fichero limpia el aviso de cambios sin guardar', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    await waitFor(() => expect(dockDirty()).not.toBeNull());
    fireEvent.click(screen.getByRole('button', { name: t('command.studio.draft.discard') }));
    await waitFor(() => expect(dockDirty()).toBeNull());
    expect(document.querySelector('[data-patch-panel]')).toBeNull();
  });

  it('cerrar la ventana con un borrador pide confirmación (el mecanismo de la Slice 1, por fin usado)', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    await waitFor(() => expect(dockDirty()).not.toBeNull());
    const name = t('command.ws.contentStudio.title');
    fireEvent.click(screen.getByRole('button', { name: t('command.window.close', { name }) }));
    expect(await screen.findByText(t('command.confirm.body', { name }))).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: t('command.confirm.keep') }));
    expect(document.querySelector('[data-cc-dock="contentStudio"]')).not.toBeNull(); // sigue abierta
  });

  it('no guarda nada: solo hay GET y los dos POST de cálculo', async () => {
    await openItem();
    await startEditing();
    fireEvent.change(field(t('command.studio.draft.source')), { target: { value: 'a' } });
    fireEvent.click(await screen.findByRole('button', { name: t('command.studio.draft.prepare') }));
    await screen.findByText(t('command.studio.draft.notes.version_bump', { from: 2, to: 3 }));
    expect(methods.every((m) => m === 'GET' || m === 'POST')).toBe(true);
    expect(posts.length).toBeGreaterThan(0);
    expect(posts.every((p) => ['/admin/content/studio/validate', '/admin/content/studio/diff'].includes(p.path))).toBe(true);
  });
});
