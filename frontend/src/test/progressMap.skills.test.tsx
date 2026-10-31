/**
 * 47.4 (ADR-72): el camino de Rutas va por skill, no por módulo. Cada módulo es
 * un tramo con sus skills (SkillNode); al tocar una se abre su
 * detalle con lo que se puede hacer de verdad: la lección, practicar (solo con
 * la lección vista o la práctica desbloqueada, como exige el backend) y
 * repasar si el FSRS dice que toca. Sin porcentajes (ADR-60).
 *
 * 53.5 (ADR-86, decisión del dueño del 2026-10-30): el tramo es la lista de la
 * lámina 1 «Camino», no el zigzag. La regla «cada nodo lleva su carril» pasa a
 * «una fila por skill, en orden, sin carriles».
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import i18n from '../i18n';
import { ProgressMap } from '../components/tracks/ProgressMap';
import type { CurriculumModule, CurriculumSkill } from '../services/api';

const sk = (id: string, over: Partial<CurriculumSkill> = {}): CurriculumSkill => ({
  skill_id: id, name_es: `Skill ${id}`, name_en: `Skill ${id} en`, order: 1,
  p_known: 0.2, mastered: false, attempts: 0, correct_count: 0, lesson_seen: false,
  ...over,
});

const mod = (id: string, order: number, skills: CurriculumSkill[], over: Partial<CurriculumModule> = {}): CurriculumModule => ({
  id, name_es: `Módulo ${id}`, name_en: `Module ${id}`, order,
  description_es: '', description_en: '', level: 1, status: 'available',
  prerequisite_id: null, average_mastery: 0, skills,
  ...over,
} as CurriculumModule);

const MODULES = [
  mod('m1', 1, [
    sk('a', { attempts: 12, correct_count: 11, p_known: 0.97, mastered: true, lesson_seen: true }),
    sk('b', { attempts: 4, correct_count: 2, p_known: 0.5, lesson_seen: true }),
    sk('c'),
  ]),
  mod('m2', 2, [sk('d'), sk('e')], { status: 'locked', prerequisite_id: 'm1' }),
];

function renderMap(over: Partial<React.ComponentProps<typeof ProgressMap>> = {}) {
  const props = {
    modules: MODULES, lang: 'es' as const, dueIds: new Set<string>(), risen: new Set<string>(),
    onLesson: vi.fn(), onPractice: vi.fn(), onReview: vi.fn(), ...over,
  };
  render(<ProgressMap {...props} />);
  return props;
}

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

describe('ProgressMap: marca de evidencia en el detalle (ADR-80, oleada 2)', () => {
  it('la skill con respuestas lleva su marca; la que no tiene ninguna, no', () => {
    renderMap();
    fireEvent.click(screen.getByRole('button', { name: /^Skill b ·/ }));
    const detail = screen.getByTestId('path-detail');
    const marks = within(detail).getByRole('img', { name: '4 respuestas · 2 aciertos · 3 más y recibe banda' });
    expect([...marks.querySelectorAll('i')].map((c) => (c as HTMLElement).dataset.cell)).toEqual(['ok', 'ok', 'ko', 'ko', 'empty', 'empty', 'empty']);
    fireEvent.click(screen.getByRole('button', { name: /^Skill c ·/ }));
    expect(within(screen.getByTestId('path-detail')).queryByTestId('evidence-marks')).toBeNull();
  });

  it('51.1: lo que falta para la banda lo cuenta la práctica, no todas las respuestas', () => {
    renderMap({ modules: [mod('m1', 1, [sk('d', { attempts: 9, correct_count: 6, practice_attempts: 3, lesson_seen: true })])] });
    fireEvent.click(screen.getByRole('button', { name: /^Skill d ·/ }));
    expect(within(screen.getByTestId('path-detail')).getByRole('img', { name: '9 respuestas · 6 aciertos · 4 más y recibe banda' })).toBeTruthy();
  });
});

describe('ProgressMap por skill (47.4)', () => {
  it('un tramo por módulo, con un nodo por skill', () => {
    renderMap();
    const m1 = screen.getByRole('region', { name: /Módulo m1/ });
    expect(within(m1).getAllByRole('button', { name: /^Skill [abc] ·/ })).toHaveLength(3);
    expect(within(m1).getByText('1 de 3 habilidades dominadas')).toBeInTheDocument();
  });

  it('un módulo bloqueado es solo su cabecera: dice qué lo abre y cuántas skills tiene', () => {
    renderMap();
    const m2 = screen.getByRole('region', { name: /Módulo m2/ });
    expect(within(m2).getByText('Se desbloquea al avanzar en Módulo m1 · 2 habilidades')).toBeInTheDocument();
    expect(within(m2).queryAllByRole('button')).toHaveLength(0);
  });

  it('cada nodo dice su estado en palabras', () => {
    renderMap();
    expect(screen.getByRole('button', { name: 'Skill a · Fuerte' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Skill b · Evidencia insuficiente' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Skill c · Sin empezar' })).toBeInTheDocument();
  });

  it('53.5: una fila por skill, en su orden y sin carriles de zigzag', () => {
    renderMap();
    const items = screen.getAllByRole('listitem');
    expect(items.map((li) => li.querySelector('button')?.getAttribute('aria-label'))).toEqual([
      'Skill a · Fuerte', 'Skill b · Evidencia insuficiente', 'Skill c · Sin empezar',
    ]);
    expect(items.every((li) => !li.hasAttribute('data-lane') && !li.getAttribute('style'))).toBe(true);
  });

  it('53.5: el módulo bloqueado lleva candado; el detalle, Lección y Practicar (cian)', () => {
    renderMap();
    const m2 = screen.getByRole('region', { name: /Módulo m2/ });
    expect(m2.querySelector('svg')).not.toBeNull();
    const practicar = within(screen.getByTestId('path-detail')).getByRole('button', { name: 'Practicar' });
    expect(practicar.className).toMatch(/primary/);
  });

  it('de entrada se abre la primera skill sin dominar de un módulo abierto', () => {
    renderMap();
    expect(screen.getByRole('button', { name: 'Skill b · Evidencia insuficiente' })).toHaveAttribute('aria-pressed', 'true');
    const detail = screen.getByTestId('path-detail');
    expect(detail).toHaveTextContent('Skill b');
    expect(detail).toHaveTextContent('4 respuestas · 2 aciertos');
  });

  it('una sola región viva, siempre montada, anuncia la skill elegida (verificador §7 de 47.4)', () => {
    renderMap();
    const live = screen.getByTestId('path-announce');
    expect(live).toHaveAttribute('aria-live', 'polite');
    expect(live).toHaveTextContent('Skill b: 4 respuestas · 2 aciertos');
    fireEvent.click(screen.getByRole('button', { name: /^Skill c/ }));
    expect(screen.getByTestId('path-announce')).toBe(live);
    expect(live).toHaveTextContent('Skill c');
    expect(document.querySelectorAll('[aria-live]')).toHaveLength(1);
  });

  it('con la lección vista: Lección y Practicar esa skill', () => {
    const p = renderMap();
    const detail = screen.getByTestId('path-detail');
    fireEvent.click(within(detail).getByRole('button', { name: 'Practicar' }));
    expect(p.onPractice).toHaveBeenCalledWith('b');
    fireEvent.click(within(detail).getByRole('button', { name: 'Lección' }));
    expect(p.onLesson).toHaveBeenCalledWith('b');
    expect(within(detail).queryByRole('button', { name: 'Repasar' })).toBeNull();
  });

  it('sin la lección vista no deja practicar y dice por qué', () => {
    renderMap();
    fireEvent.click(screen.getByRole('button', { name: 'Skill c · Sin empezar' }));
    const detail = screen.getByTestId('path-detail');
    expect(detail).toHaveTextContent('Skill c');
    expect(within(detail).getByRole('button', { name: 'Practicar' })).toBeDisabled();
    expect(detail).toHaveTextContent(i18n.t('producto:path.needsLesson'));
    expect(detail).toHaveTextContent(i18n.t('producto:path.noAnswers'));
  });

  it('si toca repasar: el nodo late y el detalle ofrece Repasar', () => {
    const p = renderMap({ dueIds: new Set(['a']) });
    const node = screen.getByRole('button', { name: 'Skill a · Fuerte · Toca repasar' });
    expect(node).toHaveAttribute('data-due', 'true');
    fireEvent.click(node);
    fireEvent.click(within(screen.getByTestId('path-detail')).getByRole('button', { name: 'Repasar' }));
    expect(p.onReview).toHaveBeenCalledWith('a');
  });

  it('la skill que subió de banda se marca', () => {
    renderMap({ risen: new Set(['a']) });
    expect(screen.getByRole('button', { name: 'Skill a · Fuerte' }).closest('li')).toHaveAttribute('data-fx', 'band-up');
  });

  it('ningún porcentaje en el camino', () => {
    renderMap();
    expect(document.body.textContent).not.toMatch(/\d ?%/);
  });

  it('en inglés', async () => {
    await i18n.changeLanguage('en');
    renderMap({ lang: 'en' });
    expect(screen.getByRole('button', { name: 'Skill c en · Not started' })).toBeInTheDocument();
    expect(within(screen.getByTestId('path-detail')).getByRole('button', { name: 'Practice' })).toBeInTheDocument();
  });
});
