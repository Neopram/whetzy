/**
 * 53.5 (ADR-86, lámina 1 «Catálogo de rutas»; el dueño pidió añadirlo el
 * 2026-10-30): el buscador del catálogo. Busca por el nombre en los dos idiomas,
 * sin mayúsculas ni tildes, sobre la lista ya cargada, y se suma a los filtros de
 * tipo y campo. Sin resultados lo dice (`role="status"`), y vacío lo enseña todo.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { TracksScreen, normalizeSearch } from '../pages/TracksScreen';
import { useAppStore } from '../stores/useAppStore';
import { content as contentApi, progress as progressApi } from '../services/api';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    content: { tracks: vi.fn() },
    progress: { ...actual.progress, curriculum: vi.fn(), dashboard: vi.fn() },
  };
});

const tracks = contentApi.tracks as unknown as ReturnType<typeof vi.fn>;
const curriculum = progressApi.curriculum as unknown as ReturnType<typeof vi.fn>;
const dashboard = progressApi.dashboard as unknown as ReturnType<typeof vi.fn>;

function track(id: string, es: string, en: string, cert: boolean) {
  return {
    id, name_es: es, name_en: en, order: Number(id.slice(5)), icon: '', color: '#000',
    total_questions: 10, is_certification: cert, cert_provider: cert ? 'X' : null,
    exam_question_count: cert ? 60 : null, exam_duration_minutes: cert ? 90 : null,
  };
}

const ALL = [
  track('track01', 'Python Básico', 'Python Basics', false),
  track('track13', 'Ciberseguridad', 'Cybersecurity', false),
  track('track12', 'SQL', 'SQL', false),
  track('track42', 'CompTIA Security+', 'CompTIA Security+', true),
];

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  tracks.mockResolvedValue(ALL);
  curriculum.mockRejectedValue(new Error('sin currículo en este test'));
  dashboard.mockResolvedValue({ tracks: [] });
  useAppStore.setState({ selectedTrackId: null, activeTrackId: null, tracksBrowse: true });
});
afterEach(cleanup);

async function openCatalogue() {
  render(<TracksScreen />);
  await screen.findByText('Python Básico');
  return screen.getByRole('searchbox', { name: 'Buscar rutas…' });
}

const shown = () => ['Python Básico', 'Ciberseguridad', 'SQL', 'CompTIA Security+'].filter((n) => screen.queryByText(n));
const type = (box: HTMLElement, q: string) => fireEvent.change(box, { target: { value: q } });

describe('53.5: buscador del catálogo de rutas', () => {
  it('sin mayúsculas ni tildes', async () => {
    const box = await openCatalogue();
    type(box, 'BASICO');
    expect(shown()).toEqual(['Python Básico']);
    expect(normalizeSearch('  Programación ')).toBe('programacion');
  });

  it('también por el nombre en el otro idioma', async () => {
    const box = await openCatalogue();
    type(box, 'cyber');
    expect(shown()).toEqual(['Ciberseguridad']);
  });

  it('se suma al filtro de tipo', async () => {
    const box = await openCatalogue();
    type(box, 'secur');
    expect(shown()).toEqual(['Ciberseguridad', 'CompTIA Security+']);
    // 53.18: los filtros son una fila de botones (antes, pestañas).
    fireEvent.click(within(screen.getByRole('group', { name: 'Campo' })).getByRole('button', { name: /^Certificaciones$/ }));
    expect(shown()).toEqual(['CompTIA Security+']);
  });

  it('sin resultados lo dice; vacío vuelve a enseñarlas todas', async () => {
    const box = await openCatalogue();
    type(box, 'kubernetes');
    expect(shown()).toEqual([]);
    expect(screen.getByRole('status')).toHaveTextContent('Ninguna ruta coincide con «kubernetes».');
    type(box, '');
    expect(shown()).toEqual(['Python Básico', 'Ciberseguridad', 'SQL', 'CompTIA Security+']);
  });
});
