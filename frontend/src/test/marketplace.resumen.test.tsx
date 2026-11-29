/**
 * 34.7 (verificador adversario, 2026-10-25): el resumen del catálogo decía
 * «35 tracks · 12.037 preguntas» en la UI en español, y la auditoría de las
 * capturas atribuía esas cifras a `lib/catalog.ts`. No salen de ahí: el
 * Marketplace las cuenta de lo que devuelve `/content/tracks`. Aquí se fija
 * eso, y que en español se diga «rutas», con singular y plural.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { MarketplaceScreen } from '../pages/MarketplaceScreen';
import { content, progress } from '../services/api';
import { useAppStore } from '../stores/useAppStore';

vi.mock('../services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../services/api')>();
  return {
    ...actual,
    content: { ...actual.content, tracks: vi.fn() },
    progress: { ...actual.progress, dashboard: vi.fn() },
  };

  it('Free conserva la metadata necesaria del examen, pero oculta el banco general', async () => {
    const certificationTrack = {
      ...TRACK('cert', null),
      is_certification: true,
      cert_provider: 'AWS',
      exam_question_count: 65,
      exam_duration_minutes: 90,
    };
    await mount('es', [certificationTrack]);
    expect(await screen.findByText(/65 preguntas · 90 min · AWS/)).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/\\d+ preguntas en total/i);
  });

});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

const TRACK = (id: string, total_questions: number | null) => ({
  id, name_es: `Ruta ${id}`, name_en: `Track ${id}`, order: 1, icon: '🐍', color: '#000',
  total_questions, is_certification: false, cert_provider: null,
  exam_question_count: null, exam_duration_minutes: null,
});

beforeEach(() => {
  vi.clearAllMocks();
  m(progress.dashboard).mockResolvedValue({ tracks: [] });
});
afterEach(cleanup);

async function mount(lang: 'es' | 'en', tracks: ReturnType<typeof TRACK>[]) {
  await i18n.changeLanguage(lang);
  useAppStore.setState((s) => ({ user: { ...s.user, language: lang } }));
  m(content.tracks).mockResolvedValue(tracks);
  render(<MarketplaceScreen />);
}

describe('resumen del Marketplace', () => {
  it('cuenta las rutas y las preguntas de la API, no de una constante', async () => {
    await mount('es', [TRACK('a', 12000), TRACK('b', 34), TRACK('c', 3)]);
    expect(await screen.findByText('3 rutas · 12.037 preguntas')).toBeInTheDocument();
  });

  it('en español dice «ruta» en singular', async () => {
    await mount('es', [TRACK('a', 7)]);
    expect(await screen.findByText('1 ruta · 7 preguntas')).toBeInTheDocument();
  });

  it('en inglés, «tracks» y «track»', async () => {
    await mount('en', [TRACK('a', 1200), TRACK('b', 34)]);
    expect(await screen.findByText('2 tracks · 1,234 questions')).toBeInTheDocument();
    cleanup();
    await mount('en', [TRACK('a', 7)]);
    expect(await screen.findByText('1 track · 7 questions')).toBeInTheDocument();
  });
});


describe('ADR-98: cifras del catálogo según respuesta del servidor', () => {
  it('Free ES no recibe contadores', async () => {
    await mount('es', [TRACK('a', null), TRACK('b', null)]);
    expect(await screen.findByText('Ruta a')).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/\d+ rutas? ·|\d+ preguntas?/i);
  });

  it('Free EN no recibe contadores', async () => {
    await mount('en', [TRACK('a', null), TRACK('b', null)]);
    expect(await screen.findByText('Track a')).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/\d+ tracks? ·|\d+ questions?/i);
  });
});
