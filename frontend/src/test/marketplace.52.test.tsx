/**
 * 52.3.8 (ADR-82): el catálogo en la dirección 52.0. Una sola pieza de foco, el
 * primer curso ya empezado, con el único botón primario (el relieve, ADR-82 #5);
 * los demás, «Empezar» en botón suave. El color del campo va en la baldosa y el
 * nombre del campo, escrito encima del título; nada sale del `color` de la API.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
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
});
const m = (f: unknown) => f as ReturnType<typeof vi.fn>;

const TRACK = (id: string, order: number) => ({
  id, name_es: `Ruta ${id}`, name_en: `Track ${id}`, order, icon: '🐍', color: '#FF0000',
  total_questions: 100, is_certification: false, cert_provider: null,
  exam_question_count: null, exam_duration_minutes: null,
});
const DONE = (track_id: string, skills_mastered: number) => ({
  track_id, average_mastery: 0.5, skills_mastered, total_skills: 32,
});

beforeEach(async () => {
  vi.clearAllMocks();
  await i18n.changeLanguage('es');
  useAppStore.setState((s) => ({ user: { ...s.user, language: 'es' } }));
  m(content.tracks).mockResolvedValue([TRACK('track01', 1), TRACK('track13', 2), TRACK('track06', 3)]);
});
afterEach(cleanup);

describe('52.3.8: catálogo', () => {
  it('la pieza de foco es el primer curso empezado y solo ella lleva el botón primario', async () => {
    m(progress.dashboard).mockResolvedValue({ tracks: [DONE('track13', 3), DONE('track06', 1)] });
    const { container } = render(<MarketplaceScreen />);
    await screen.findByText('Ruta track06');
    const focos = container.querySelectorAll('[data-focus]');
    expect(focos).toHaveLength(1);
    expect(focos[0]).toHaveTextContent('Ruta track13');
    const primario = within(focos[0] as HTMLElement).getByRole('button', { name: 'Continuar' });
    expect(primario.className).toMatch(/primary/);
    for (const b of screen.getAllByRole('button', { name: /Continuar|Empezar/ })) {
      if (b !== primario) expect(b.className).not.toMatch(/primary/);
    }
  });

  it('sin nada empezado no hay pieza de foco', async () => {
    m(progress.dashboard).mockResolvedValue({ tracks: [] });
    const { container } = render(<MarketplaceScreen />);
    await screen.findByText('Ruta track06');
    expect(container.querySelectorAll('[data-focus]')).toHaveLength(0);
  });

  it('el campo va escrito y en la baldosa; el color de la API no se usa', async () => {
    m(progress.dashboard).mockResolvedValue({ tracks: [] });
    const { container } = render(<MarketplaceScreen />);
    await screen.findByText('Ruta track06');
    expect(screen.getByText('Seguridad y redes')).toBeInTheDocument();
    const tiles = [...container.querySelectorAll<HTMLElement>('[style*="--c"]')].map((e) => e.style.getPropertyValue('--c'));
    expect(tiles).toEqual(['var(--le-field-programming)', 'var(--le-field-security)', 'var(--le-field-dataAi)']);
    expect(container.innerHTML).not.toMatch(/#FF0000|rgb\(255, 0, 0\)/i);
  });
});
