/**
 * 34.12: `/evidence` estaba en inglés fijo; comprueba que la página responde de verdad al idioma.
 *
 * 2026-10-15: la tabla con notas propias a competidores se quitó; ningún competidor se nombra.
 * 53.21 (ADR-94): la página ya no publica la receta del motor (algoritmos, parámetros,
 * calibración, benchmark). Cuenta qué mide Whetzy, qué no puede concluir, de dónde salen las
 * preguntas y dónde vamos por detrás. Lo vigila también `publicCopy.sinReceta`.
 */
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import i18n from '../i18n';
import { CATALOG_TRACKS } from '../lib/catalog';
import { EvidenceScreen } from '../pages/EvidenceScreen';

afterEach(cleanup);

describe('EvidenceScreen — ES y EN nativos (34.12)', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('es');
  });

  it('ES: título y secciones en español, sin comparativa', () => {
    render(<EvidenceScreen />);
    expect(screen.getByRole('heading', { name: 'Evidencia y transparencia' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '01 — Qué mide Whetzy' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '02 — Lo que no puede concluir' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '04 — Dónde vamos por detrás' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /comparativa/i })).not.toBeInTheDocument();
    expect(document.title).toBe('Whetzy — Evidencia');
  });

  it('EN: same page in English, not a mix of the two languages', async () => {
    await i18n.changeLanguage('en');
    render(<EvidenceScreen />);
    expect(screen.getByRole('heading', { name: 'Evidence and transparency' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '01 — What Whetzy measures' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '02 — What it can\'t conclude' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /comparison/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Evidencia y transparencia/)).not.toBeInTheDocument();
    expect(document.title).toBe('Whetzy — Evidence');
  });

  it('las limitaciones se publican: no predice la nota y poca evidencia no concluye', () => {
    render(<EvidenceScreen />);
    const limites = screen.getByTestId('evidence-limits');
    expect(limites).toHaveTextContent(/No predice tu nota oficial/);
    expect(limites).toHaveTextContent(/evidencia insuficiente/);
  });

  it('la amplitud del catálogo se reconoce sin publicar cifras (H7, ADR-98)', () => {
    render(<EvidenceScreen />);
    expect(screen.getByText(/Amplitud del catálogo/)).toBeInTheDocument();
    expect(screen.queryByText(new RegExp(`${CATALOG_TRACKS} rutas`))).not.toBeInTheDocument();
  });

  it('no queda ni una cifra ni un nombre de la receta (ADR-94)', () => {
    const { container } = render(<EvidenceScreen />);
    expect(container.textContent).not.toMatch(/BKT|FSRS|Elo|Bandit|DKT|IRT|AUC|ECE|0[.,]7983|0[.,]95/);
    expect(screen.queryByTestId('evidence-sim')).not.toBeInTheDocument();
  });
});
