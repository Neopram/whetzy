/**
 * ADR-98: bank-size figures are server-controlled and are not exposed to Free.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import es from '../i18n/es/common.json';
import en from '../i18n/en/common.json';
import { catalogFiguresVisible, catalogMetaVisible, figureOrNull } from '../lib/catalogFigures';

const read = (path: string) => readFileSync(join(__dirname, '..', path), 'utf-8');

describe('catalogFigures', () => {
  it('only treats server-provided values as visible figures', () => {
    expect(figureOrNull(null)).toBeNull();
    expect(figureOrNull(undefined)).toBeNull();
    expect(figureOrNull(0)).toBe(0);
    expect(figureOrNull(120)).toBe(120);
  });

  it('hides the global summary if any track has no visible figure', () => {
    expect(catalogFiguresVisible([])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: null }, { total_questions: null }])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: 10 }, { total_questions: null }])).toBe(false);
    expect(catalogFiguresVisible([{ total_questions: 10 }, { total_questions: 0 }])).toBe(true);
  });

  it('keeps certification exam format visible when Free bank figures are hidden', () => {
    expect(catalogMetaVisible({
      total_questions: null,
      is_certification: true,
      exam_question_count: 65,
      exam_duration_minutes: 90,
    })).toBe(true);
    expect(catalogMetaVisible({
      total_questions: null,
      is_certification: false,
      exam_question_count: null,
      exam_duration_minutes: null,
    })).toBe(false);
  });
});

describe('public and purchase screens do not publish catalog counters', () => {
  it.each(['pages/EvidenceScreen.tsx', 'pages/CheckoutScreen.tsx'])('%s does not import the static catalog', (path) => {
    expect(read(path)).not.toMatch(/lib\/catalog['"]/);
  });

  it.each([['es', es], ['en', en]] as const)('%s evidence text has no catalogue placeholders', (_language, json) => {
    const evidence = json.evidence as { behind: Record<string, { text?: string }> };
    const texts = Object.values(evidence.behind).map((entry) => entry.text ?? '');
    expect(texts.length).toBeGreaterThan(0);
    expect(texts.filter((value) => /\{\{(tracks|courses)\}\}/.test(value))).toEqual([]);
  });
});

describe('catalog views respect nullable server figures', () => {
  it('Tracks and Marketplace do not assume total_questions is always a number', () => {
    expect(read('pages/TracksScreen.tsx')).toMatch(/catalogMetaVisible\(tr\)/);
    expect(read('pages/MarketplaceScreen.tsx')).toMatch(/catalogMetaVisible\(tr\)/);
    expect(read('pages/MarketplaceScreen.tsx')).toMatch(/catalogFiguresVisible/);
    expect(read('pages/MarketplaceScreen.tsx')).toMatch(/total_questions !== null/);
  });
});
