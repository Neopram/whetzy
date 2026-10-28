/** ADR-80: la marca de evidencia resume las respuestas hacia la banda (ADR-60). */
import { describe, expect, it } from 'vitest';
import { freshCells, freshExtra, marksFor } from '../lib/evidenceMarks';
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

  it('un recuento que falta o no es número no pinta una marca llena (§7 de 49.1)', () => {
    expect(marksFor(undefined as unknown as number, 0)).toEqual(marksFor(0, 0));
    expect(marksFor(Number.NaN, Number.NaN)).toEqual(marksFor(0, 0));
    expect(marksFor(4, Number.NaN)).toEqual(marksFor(4, 0));
    expect(marksFor(Infinity, 3)).toEqual(marksFor(0, 0));
  });
});

describe('celdas de ahora (resumen del quiz)', () => {
  const at = (cells: boolean[]) => cells.flatMap((x, i) => (x ? [i] : []));

  it('un acierto nuevo con un fallo previo anima un lleno, no el anillo del final (§7 de 49.2)', () => {
    // Antes 2 y 1: [ok, ko]. Ahora 3 y 2: [ok, ok, ko]. Lo nuevo es el segundo lleno.
    expect(marksFor(3, 2).cells.slice(0, 3)).toEqual(['ok', 'ok', 'ko']);
    expect(at(freshCells(3, 2, { attempts: 2, correct: 1 }))).toEqual([1]);
  });

  it('aciertos y fallos nuevos, cada uno en su grupo', () => {
    // Antes 2 y 1; ahora 5 y 3: dos aciertos y un fallo de esta sesión. [ok ok ok ko ko]
    expect(at(freshCells(5, 3, { attempts: 2, correct: 1 }))).toEqual([1, 2, 4]);
    // Un «antes» con más aciertos que respuestas se recorta, como en marksFor.
    expect(at(freshCells(1, 1, { attempts: 0, correct: 1 }))).toEqual([0]);
    // Un fallo nuevo: el último anillo.
    expect(at(freshCells(3, 1, { attempts: 2, correct: 1 }))).toEqual([2]);
    // Todo nuevo y nada nuevo.
    expect(at(freshCells(2, 1, { attempts: 0, correct: 0 }))).toEqual([0, 1]);
    expect(at(freshCells(2, 1, { attempts: 2, correct: 1 }))).toEqual([]);
  });

  it('por encima de siete entran las celdas que cambiaron, no «las últimas N»', () => {
    // 8 y 6 → [ok×5, ko×2]; antes 7 y 6 → [ok×6, ko]: cambia la sexta (ok → ko).
    expect(at(freshCells(8, 6, { attempts: 7, correct: 6 }))).toEqual([5]);
    // 43 y 17 frente a 42 y 17: la proporción no se mueve, nada entra.
    expect(at(freshCells(43, 17, { attempts: 42, correct: 17 }))).toEqual([]);
  });

  it('por encima de siete, si la proporción no se mueve, crece el «+N» (§7 de 49.2, ronda 2)', () => {
    // Los dos casos del verificador: 40/24 → 50/30 y 29/15 → 30/15, sin celdas que cambien.
    expect(at(freshCells(50, 30, { attempts: 40, correct: 24 }))).toEqual([]);
    expect(freshExtra(50, { attempts: 40 })).toBe(true);
    expect(at(freshCells(30, 15, { attempts: 29, correct: 15 }))).toEqual([]);
    expect(freshExtra(30, { attempts: 29 })).toBe(true);
    // De 6 a 9: el «+2» aparece. Hasta siete no hay «+N». Sin respuestas nuevas, nada.
    expect(freshExtra(9, { attempts: 6 })).toBe(true);
    expect(freshExtra(7, { attempts: 5 })).toBe(false);
    expect(freshExtra(43, { attempts: 43 })).toBe(false);
  });

  it('un «antes» que no cuadra (más que ahora) no anima nada', () => {
    expect(at(freshCells(2, 1, { attempts: 5, correct: 4 }))).toEqual([]);
  });
});

describe('lo que falta para la banda cuenta solo la práctica (51.1)', () => {
  it('nueve respuestas de duelo sin práctica: siete celdas llenas y aún faltan siete', () => {
    const m = marksFor(9, 9, 0);
    expect(m.cells.every((c) => c === 'ok')).toBe(true);
    expect(m.missing).toBe(7);
  });

  it('con siete de práctica ya no falta nada; sin el dato, cuenta todas como antes', () => {
    expect(marksFor(9, 9, 7).missing).toBe(0);
    expect(marksFor(9, 9, 3).missing).toBe(4);
    expect(marksFor(5, 3)).toEqual(marksFor(5, 3, 5));
  });
});
