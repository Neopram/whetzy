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

  // §7 de 51.6: el brazo DKT se retiró de la selección y la página seguía
  // anunciando un A/B activo. Ni la página ni el blog del motor lo afirman.
  it('51.6: nadie dice que DKT elija la habilidad en un A/B activo', () => {
    const dktDesc = (lng: string) => {
      const key = 'evidence.engineStack.dkt.desc';
      expect(i18n.exists(key, { lng }), `${key} (${lng})`).toBe(true);
      return i18n.getFixedT(lng)(key);
    };
    expect(dktDesc('es')).not.toMatch(/A\/B activo|selecciona la siguiente/i);
    expect(dktDesc('en')).not.toMatch(/live A\/B|selects the next/i);
    // Cuarto §7: la entradilla contaba DKT en «una pila de seis componentes».
    expect(i18n.getFixedT('es')('evidence.s1Lead')).toMatch(/cinco componentes adaptativos en vivo; un sexto, DKT/);
    expect(i18n.getFixedT('en')('evidence.s1Lead')).toMatch(/five live adaptive components; a sixth, DKT/);
    const posts = import.meta.glob('../../../content/blog/*/*-dkt.md', { query: '?raw', import: 'default', eager: true });
    expect(Object.keys(posts)).toHaveLength(2);
    for (const [path, text] of Object.entries(posts)) {
      expect(text as string, path).not.toMatch(/`DKT_AB_RATIO`[^)]*\)\s+(is|es)\s+0[.,]5/);
    }
    // Ningún post habla de «el experimento de DKT» como si siguiera en marcha.
    const all = import.meta.glob('../../../content/blog/*/*.md', { query: '?raw', import: 'default', eager: true });
    expect(Object.keys(all).length).toBeGreaterThan(2);
    for (const [path, text] of Object.entries(all)) {
      expect(text as string, path).not.toMatch(/the DKT experiment|al experimento de DKT|DKT en (una celda de )?A\/B|live A\/B/);
    }
  });

  it('51.7: el comando para reproducir el informe es el del informe', async () => {
    for (const lng of ['es', 'en']) {
      await i18n.changeLanguage(lng);
      render(<EvidenceScreen />);
      expect(screen.getByTestId('evidence-sim').textContent).toContain(
        'cd backend && python scripts/simulate_engine.py --seed 20261028 --learners 20 --days 45 --report',
      );
      cleanup();
    }
  });
});
