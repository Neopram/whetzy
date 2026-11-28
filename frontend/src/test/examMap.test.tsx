/** ADR-80 (decisión B): el mapa del examen, ancho = peso oficial, relleno = respuestas de práctica hacia 7, color = banda. */
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { ExamMap } from '../components/readiness/ExamMap';
import { EvidenceMarks } from '../components/common/EvidenceMarks';
import type { DomainReadiness } from '../services/api';

const dom = (id: string, name: string, weight: number, answers: number, correct: number, ready = false): DomainReadiness => ({
  domain_id: id, name_es: name, name_en: `${name} EN`, weight_pct: weight, p_known_mean: 0.5,
  skills_assessed: 1, skills_total: 3, ready, answers, correct, practice_answers: answers,
});

// Los pesos de CLF-C02 (tracks.json) y las respuestas de la captura del dueño.
const DOMAINS = [
  dom('d1', 'Conceptos de la nube', 24, 43, 17),
  dom('d2', 'Seguridad y cumplimiento', 30, 4, 2),
  dom('d3', 'Tecnología y servicios de la nube', 34, 4, 1),
  dom('d4', 'Facturación, precios y soporte', 12, 3, 1),
];

beforeEach(async () => { await i18n.changeLanguage('es'); });
afterEach(cleanup);

describe('ExamMap', () => {
  it('un tramo por dominio, con el peso oficial como ancho y el estado como color', () => {
    render(<ExamMap domains={DOMAINS} lang="es" />);
    const map = screen.getByTestId('exam-map');
    const segs = [...map.children] as HTMLElement[];
    expect(segs.map((s) => s.style.flexGrow)).toEqual(['24', '30', '34', '12']);
    expect(segs.map((s) => s.dataset.band)).toEqual(['developing', 'insufficient', 'insufficient', 'insufficient']);
    // El relleno: 43 respuestas de práctica llenan las 7; 4 de práctica, 4/7; nunca más de 7.
    const fills = segs.map((s) => (s.firstElementChild as HTMLElement).style.height);
    expect(fills[0]).toBe('100%');
    expect(fills[1]).toBe(`${(4 / 7) * 100}%`);
  });

  it('el lector de pantalla oye cada dominio con su peso y su estado; el % es el oficial, nunca el del modelo', () => {
    render(<ExamMap domains={DOMAINS} lang="es" />);
    const map = screen.getByRole('img', { name: /Conceptos de la nube 24 % del examen · En desarrollo/ });
    expect(map).toHaveAccessibleName(/Facturación, precios y soporte 12 % del examen · Evidencia insuficiente/);
    expect(document.body.textContent).not.toMatch(/\b50 ?%/);
  });

  it('en inglés usa name_en', () => {
    render(<ExamMap domains={DOMAINS} lang="en" />);
    expect(screen.getByRole('img', { name: /Conceptos de la nube EN/ })).toBeInTheDocument();
  });

  it('la leyenda no es una lista: las pantallas cuentan sus listitems de dominio', () => {
    render(<ExamMap domains={DOMAINS} lang="es" />);
    expect(screen.queryAllByRole('listitem')).toHaveLength(0);
    expect(screen.getByText(i18n.t('readiness.mapLegend'))).toBeInTheDocument();
  });
});

describe('EvidenceMarks', () => {
  it('siete celdas: aciertos llenos, fallos en anillo; lo que falta se dice en el nombre accesible', () => {
    render(<EvidenceMarks attempts={5} correct={3} band="insufficient" />);
    const el = screen.getByRole('img', { name: '5 respuestas · 3 aciertos · 2 respuestas de práctica más para obtener banda' });
    const cells = [...el.querySelectorAll('i')].map((c) => (c as HTMLElement).dataset.cell);
    expect(cells).toEqual(['ok', 'ok', 'ok', 'ko', 'ko', 'empty', 'empty']);
    expect(el.querySelector('[data-gate]')).not.toBeNull();
  });

  it('con banda ya no pide más; por encima de siete cuenta «+N»', () => {
    render(<EvidenceMarks attempts={43} correct={17} band="developing" />);
    const el = screen.getByRole('img', { name: '43 respuestas · 17 aciertos' });
    expect(el).toHaveAttribute('data-band', 'developing');
    expect(el).toHaveTextContent('+36');
    expect(el.querySelector('[data-gate]')).toBeNull();
  });

  it('`since` marca como nuevas las celdas de después, y lleva data-fx para el dial', () => {
    // Antes 2 y 1 ([ok, ko]); ahora 3 y 2: entra el segundo lleno, no el anillo.
    render(<EvidenceMarks attempts={3} correct={2} since={{ attempts: 2, correct: 1 }} />);
    const el = screen.getByTestId('evidence-marks');
    expect(el).toHaveAttribute('data-fx', 'mark-in');
    const fresh = [...el.querySelectorAll('i')].filter((c) => c.hasAttribute('data-new'));
    expect(fresh).toHaveLength(1);
    expect((fresh[0] as HTMLElement).dataset.cell).toBe('ok');
    expect([...el.querySelectorAll('i')].indexOf(fresh[0])).toBe(1);
  });

  it('por encima de siete, con la proporción quieta, entra el «+N»', () => {
    render(<EvidenceMarks attempts={50} correct={30} since={{ attempts: 40, correct: 24 }} />);
    const el = screen.getByTestId('evidence-marks');
    expect([...el.querySelectorAll('i')].filter((c) => c.hasAttribute('data-new'))).toHaveLength(0);
    const extra = screen.getByText('+43');
    expect(extra).toHaveAttribute('data-new');
  });

  it('sin `since` no entra ninguna', () => {
    render(<EvidenceMarks attempts={3} correct={2} />);
    expect(screen.getByTestId('evidence-marks').querySelectorAll('[data-new]')).toHaveLength(0);
  });
});

describe('EvidenceMarks con práctica (51.1)', () => {
  it('el lector oye lo que falta de práctica, no de respuestas', () => {
    render(<EvidenceMarks attempts={9} correct={9} practice={3} />);
    expect(screen.getByRole('img', { name: '9 respuestas · 9 aciertos · 4 respuestas de práctica más para obtener banda' })).toBeInTheDocument();
  });
});
