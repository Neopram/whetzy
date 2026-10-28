/**
 * 34.12: `/evidence` estaba en inglés fijo (`EvidenceScreen.tsx` no usaba
 * `useTranslation`) mientras el resto de la app es ES/EN nativo. Comprueba
 * que la página responde de verdad al idioma, en vez de mostrar siempre el
 * mismo texto.
 *
 * 2026-10-15: la tabla con notas propias a competidores se quitó (auditoría de
 * pantallas). 2026-10-26 (ADR-80 §E): también el enlace a la comparativa de la
 * portada, que ya no existe; ningún competidor se nombra.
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

  it('ES: título y cabecera en español, sin comparativa', () => {
    render(<EvidenceScreen />);
    expect(screen.getByRole('heading', { name: 'Página de evidencia' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Motor de aprendizaje/ })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /comparativa/i })).not.toBeInTheDocument();
    expect(screen.getByRole('heading', { name: '05 — Dónde vamos por detrás' })).toBeInTheDocument();
    expect(document.title).toBe('Whetzy — Evidencia');
  });

  it('EN: same page in English, not a mix of the two languages', async () => {
    await i18n.changeLanguage('en');
    render(<EvidenceScreen />);
    expect(screen.getByRole('heading', { name: 'Evidence page' })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /Learning engine/ })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: /comparison/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Página de evidencia/)).not.toBeInTheDocument();
    expect(document.title).toBe('Whetzy — Evidence');
  });

  it('ES: scores no one, and the live catalog number still reaches the page', () => {
    render(<EvidenceScreen />);
    expect(screen.queryByRole('columnheader', { name: /Total/ })).not.toBeInTheDocument();
    // The live catalog number still reaches the page, in «Dónde vamos por detrás».
    expect(screen.getByText(new RegExp(`${CATALOG_TRACKS} rutas`))).toBeInTheDocument();
  });

  it('51.7: el motor con alumnos simulados, dicho como tal y con las cifras del informe', () => {
    render(<EvidenceScreen />);
    const sim = screen.getByTestId('evidence-sim');
    expect(screen.getByRole('heading', { name: '04 — El motor, con alumnos simulados' })).toBeInTheDocument();
    expect(sim.textContent).toContain('Alumnos simulados · semilla 20261028');
    expect(sim.textContent).toContain('0,7');
    expect(sim.textContent).toContain('20 preguntas');
    expect(sim.textContent).toContain('ECE 0,11');
  });
});
