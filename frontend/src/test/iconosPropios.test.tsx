/**
 * Iconos propios (2026-10-18): sustituyen a los emoji, que cada sistema
 * dibuja distinto. Desde 53.2 (ADR-86 #6) son los neón generados con IA en
 * ChatGPT (docs/design/neon/, hojas 21–25, con su C2PA de OpenAI) y pasados a
 * WebP por scripts/iconos/hoja_a_webp.py. Cada WebP lleva su procedencia en XMP
 * (design/iconos/PROCEDENCIA.md): que es IA, de qué hoja y celda sale y el
 * SHA-256 de esa hoja, que tiene que seguir en el repo.
 */
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { render } from '@testing-library/react';
import { GameIcon, TrackIcon } from '../components/common/AppIcon';

const ICONOS = join(process.cwd(), 'public', 'iconos');
const RAIZ = join(process.cwd(), '..');
const DIRS = ['tracks', 'gamificacion', 'estados'];

/** El JSON de procedencia que hoja_a_webp.py guarda en el XMP del WebP. */
function procedencia(ruta: string): Record<string, unknown> | null {
  const bytes = readFileSync(ruta).toString('latin1');
  const m = bytes.match(/<whetzy:procedencia>([^<]*)<\/whetzy:procedencia>/);
  if (!m) return null;
  const texto = Buffer.from(m[1], 'latin1').toString('utf-8')
    .replace(/&quot;/g, '"').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
  return JSON.parse(texto);
}
const tracks: { id: string }[] = JSON.parse(
  readFileSync(join(process.cwd(), '..', 'content', 'curriculum', 'tracks.json'), 'utf-8'),
).tracks;

describe('iconos propios', () => {
  it('cada track del catálogo tiene su icono', () => {
    const iconos = new Set(readdirSync(join(ICONOS, 'tracks')));
    const sinIcono = tracks.map((t) => t.id).filter((id) => !iconos.has(`${id}.webp`));
    expect(sinIcono).toEqual([]);
  });

  it('solo hay WebP neón: no queda ningún SVG de Canva a medias', () => {
    for (const dir of DIRS) {
      expect(readdirSync(join(ICONOS, dir)).filter((n) => !n.endsWith('.webp')), dir).toEqual([]);
    }
  });

  it('cada icono lleva su procedencia en XMP y su hoja sigue en el repo con el mismo SHA-256', () => {
    const hojas = new Map<string, string>();
    for (const dir of DIRS) {
      for (const f of readdirSync(join(ICONOS, dir))) {
        const p = procedencia(join(ICONOS, dir, f));
        expect(p, `${dir}/${f}`).not.toBeNull();
        expect(p?.generado_con_ia, `${dir}/${f}`).toBe(true);
        expect(p?.proveedor, `${dir}/${f}`).toBe('openai');
        const hoja = String(p?.hoja);
        expect(hoja, `${dir}/${f}`).toMatch(/^docs\/design\/neon\/.+\.png$/);
        if (!hojas.has(hoja)) hojas.set(hoja, createHash('sha256').update(readFileSync(join(RAIZ, hoja))).digest('hex'));
        expect(p?.hoja_sha256, `${dir}/${f}`).toBe(hojas.get(hoja));
      }
    }
  });

  it('cada nombre de GameIcon tiene su SVG (47: los seis que faltaban)', () => {
    const src = readFileSync(join(process.cwd(), 'src', 'components', 'common', 'AppIcon.tsx'), 'utf-8');
    const tipo = src.slice(src.indexOf('export type GameIconName'), src.indexOf(';', src.indexOf('export type GameIconName')));
    const nombres = [...tipo.matchAll(/'([a-z]+)'/g)].map((m) => m[1]);
    expect(nombres).toEqual(expect.arrayContaining(['creditos', 'duelo', 'simulacro', 'comodin', 'informe', 'ajustes']));
    const iconos = new Set(readdirSync(join(ICONOS, 'gamificacion')));
    expect(nombres.filter((n) => !iconos.has(`${n}.webp`))).toEqual([]);
  });

  it('cada nombre de StateIcon (53.2) tiene su icono', () => {
    const src = readFileSync(join(process.cwd(), 'src', 'components', 'common', 'AppIcon.tsx'), 'utf-8');
    const tipo = src.slice(src.indexOf('export type StateIconName'), src.indexOf(';', src.indexOf('export type StateIconName')));
    const nombres = [...tipo.matchAll(/'([a-z]+)'/g)].map((m) => m[1]);
    expect(nombres).toHaveLength(12);
    const iconos = new Set(readdirSync(join(ICONOS, 'estados')));
    expect(nombres.filter((n) => !iconos.has(`${n}.webp`))).toEqual([]);
  });

  it('TrackIcon pinta el icono del track y, si no hay, el emoji de respaldo', () => {
    const { container, rerender } = render(<TrackIcon trackId="track01" fallback="🐍" />);
    const img = container.querySelector('img');
    expect(img?.getAttribute('src')).toBe('/iconos/tracks/track01.webp');
    expect(img?.getAttribute('alt')).toBe('');
    rerender(<TrackIcon trackId="track99" fallback="📘" />);
    expect(container.querySelector('img')).toBeNull();
    expect(container.textContent).toBe('📘');
  });

  it('GameIcon pinta el icono de gamificación, decorativo', () => {
    const { container } = render(<GameIcon name="racha" size={20} />);
    const img = container.querySelector('img');
    expect(img?.getAttribute('src')).toBe('/iconos/gamificacion/racha.webp');
    expect(img?.getAttribute('aria-hidden')).toBe('true');
    expect(img?.getAttribute('width')).toBe('20');
  });

  it('las pantallas ya no usan los emoji de gamificación que tienen icono propio', () => {
    const pantallas = [
      'LeagueScreen', 'PlacementScreen', 'PublicProfileScreen', 'LessonScreen', 'ProjectScreen',
    ];
    const emoji = /🔥|🏆|🥇|🥈|🥉|👑|💎|⭐|🎉|🎯|🧠|💡|💪|🎓|📚/u;
    for (const p of pantallas) {
      const src = readFileSync(join(process.cwd(), 'src', 'pages', `${p}.tsx`), 'utf-8');
      expect(src, p).not.toMatch(emoji);
    }
  });
});
