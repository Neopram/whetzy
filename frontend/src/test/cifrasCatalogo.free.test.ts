/**
 * H7 (auditoría 2026-11, ADR-98): las cifras del catálogo no se publican a anónimos ni a Free.
 *  - El servidor manda `total_questions: null` a Free; el cliente solo pinta lo que llega.
 *  - Evidencia (pública) y Checkout no cuentan rutas ni cursos.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';
import { catalogFiguresVisible, figureOrNull } from '../lib/catalogFigures';

const read = (p: string) => readFileSync(join(__dirname, '..', p), 'utf-8');

describe('catalogFigures', () => {
  it('una cifra solo existe si el servidor la mandó', () => {
    expect(figureOrNull(null)).toBeNull();
    expect(figureOrNull(undefined)).toBeNull();
    expect(figureOrNull(0)).toBe(0);
    expect(figureOrNull(120)).toBe(120);
  });

  it('con una sola ruta sin cifra, no hay resumen del catálogo', () => {
    expect(catalogFiguresVisible([])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: null }, { total_questions: null }])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: 10 }, { total_questions: null }])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: 10 }, { total_questions: 0 }])).toBe(true);
  });
});

describe('las pantallas públicas y de compra no cuentan el catálogo', () => {
  it.each(['pages/EvidenceScreen.tsx', 'pages/CheckoutScreen.tsx'])('%s no importa lib/catalog', (f) => {
    expect(read(f)).not.toMatch(/lib\/catalog['"]/);
  });

  it.each([['es', es], ['en', en]] as const)('%s: evidence.behind no lleva cifras ni marcadores', (_l, json) => {
    const behind = (json as unknown as { evidence: { behind: Record<string, { text?: string }> } }).evidence.behind;
    const textos = Object.values(behind).map((x) => x.text ?? '');
    expect(textos.length).toBeGreaterThan(0);
    expect(textos.filter((t) => /\{\{(tracks|courses)\}\}/.test(t))).toEqual([]);
  });
});

describe('Rutas y Marketplace respetan el null del servidor', () => {
  it('TracksScreen y MarketplaceScreen tratan total_questions como posible null', () => {
    expect(read('pages/TracksScreen.tsx')).toMatch(/total_questions === null/);
    expect(read('pages/MarketplaceScreen.tsx')).toMatch(/catalogFiguresVisible/);
    expect(read('pages/MarketplaceScreen.tsx')).toMatch(/total_questions !== null/);
  });
});
