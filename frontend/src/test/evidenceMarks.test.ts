/** ADR-80: la marca de evidencia resume las respuestas hacia la banda (ADR-60). */
import { describe, expect, it } from 'vitest';
import { marksFor } from '../lib/evidenceMarks';
import { MIN_EVIDENCE_ANSWERS } from '../lib/evidenceBand';

describe('marcas de evidencia (ADR-80)', () => {
  it('siete celdas: aciertos llenos, fallos en anillo, el resto vacío', () => {
    expect(MIN_EVIDENCE_ANSWERS).toBe(7);
    expect(marksFor(0, 0)).toEqual({ cells: ['empty', 'empty', 'empty', 'empty', 'empty', 'empty', 'empty'], extra: 0, missing: 7 });
    expect(marksFor(5, 3)).toEqual({ cells: ['ok', 'ok', 'ok', 'ko', 'ko', 'empty', 'empty'], extra: 0, missing: 2 });
    expect(marksFor(7, 7).cells.every((c) => c === 'ok')).toBe(true);
    expect(marksFor(7, 7).missing).toBe(0);
  });

  it('más de siete respuestas: las celdas reparten en proporción y «+N» cuenta el resto', () => {
    // 43 respuestas y 17 aciertos (la captura del dueño): 7 × 17/43 = 2,77 → 3
    // llenas y 4 anillos, +36. La cifra exacta la dice el texto de al lado.
    const m = marksFor(43, 17);
    expect(m.cells).toEqual(['ok', 'ok', 'ok', 'ko', 'ko', 'ko', 'ko']);
    expect(m.extra).toBe(36);
    expect(m.missing).toBe(0);
    // 8 y 6: 7 × 6/8 = 5,25 → 5 llenas, 2 anillos.
    expect(marksFor(8, 6)).toEqual({ cells: ['ok', 'ok', 'ok', 'ok', 'ok', 'ko', 'ko'], extra: 1, missing: 0 });
    // Hasta siete es exacto: 7 y 6 son 6 llenas y 1 anillo.
    expect(marksFor(7, 6).cells).toEqual(['ok', 'ok', 'ok', 'ok', 'ok', 'ok', 'ko']);
  });

  it('nunca inventa: aciertos por encima de respuestas o cifras negativas se recortan', () => {
    expect(marksFor(3, 9).cells).toEqual(['ok', 'ok', 'ok', 'empty', 'empty', 'empty', 'empty']);
    expect(marksFor(-4, -1)).toEqual(marksFor(0, 0));
    expect(marksFor(2.9, 1.2)).toEqual(marksFor(2, 1));
  });
});
