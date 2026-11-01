/**
 * 53.13 (ADR-87): el sistema de diseño global v2 vive en los tokens y las piezas
 * comunes; las pantallas lo toman de ahí. Fija:
 * - la paleta v2 en el tema oscuro (#3; el contraste lo vigila tokens.contraste);
 * - Inter como única familia de la interfaz, sin Bricolage (#4), y su escala;
 * - el espaciado hasta 96 y el margen lateral de 20 px (#5);
 * - los radios: tarjeta 16, modal 20, contenedor 24, botón 12 (#6);
 * - las duraciones y la curva del movimiento (#8).
 * Que la tarjeta normal no lleve halo de color (#7) lo vigila tokens.neon.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = join(__dirname, '..')
const leer = (f: string) => readFileSync(join(SRC, f), 'utf8')
const sinComentarios = (c: string) => c.replace(/\/\*[\s\S]*?\*\//g, '')
const TOKENS = sinComentarios(leer('styles/design-tokens.css'))

function bloque(css: string, selector: string): Record<string, string> {
  const inicio = css.indexOf(`${selector} {`)
  const cuerpo = css.slice(inicio, css.indexOf('\n}', inicio))
  const mapa: Record<string, string> = {}
  for (const m of cuerpo.matchAll(/(--le-[\w-]+):\s*([^;]+);/g)) mapa[m[1]] = m[2].trim()
  return mapa
}
const OSCURO = bloque(TOKENS, ':root')

describe('53.13: paleta v2 en oscuro (ADR-87 #3)', () => {
  it.each([
    ['--le-bg', '#0A0E1A'], ['--le-surface', '#101A30'], ['--le-surface-2', '#14213B'],
    ['--le-brand', '#00D5FF'], ['--le-neon', '#087BFF'], ['--le-purple', '#885BFF'], ['--le-pink', '#EC4CFF'],
    ['--le-text', '#F3F6FF'], ['--le-text-secondary', '#A3B2CC'], ['--le-border', '#1D477A'],
    // 53.19 (dueño v3, 2026-10-31): fondo de tarjeta y estados.
    ['--le-card', '#121E35'], ['--le-band-developing', '#20C5F5'], ['--le-band-strong', '#20D99A'],
    ['--le-band-insufficient', '#F16B73'], ['--le-band-unpracticed', '#8491A8'], ['--le-band-waiting', '#64748B'],
    ['--le-green', '#22C55E'], ['--le-red', '#EF4444'], ['--le-orange', '#F59E0B'],
  ])('%s = %s', (token, valor) => {
    expect(OSCURO[token]).toBe(valor)
  })
})

describe('53.13: tipografía (ADR-87 #4)', () => {
  // 53.19 (dueño v3): Manrope sustituye a Inter como única familia de la interfaz.
  it('Manrope es la única familia de la interfaz: los títulos también, y Bricolage ya no se carga', () => {
    expect(OSCURO['--le-font-display']).toBe('var(--le-font)')
    expect(OSCURO['--le-font']).toMatch(/^'Manrope'/)
    expect(leer('styles/global.css')).toMatch(/manrope-latin-wght-normal\.woff2/)
    expect(leer('styles/global.css')).not.toMatch(/bricolage-grotesque/)
    expect(readFileSync(join(SRC, '..', 'package.json'), 'utf8')).not.toMatch(/bricolage/)
  })

  it('la escala por papel, con su versión de escritorio', () => {
    for (const t of ['--le-fs-h1', '--le-fs-h2', '--le-fs-h3', '--le-fs-card', '--le-fs-body', '--le-fs-secondary', '--le-fs-label', '--le-fs-button', '--le-fs-legal']) {
      expect(OSCURO[t], t).toBeTruthy()
    }
    expect(OSCURO['--le-fs-h1']).toBe('2.125rem')
    const escritorio = TOKENS.match(/@media \(min-width: 768px\) \{\s*:root \{([^}]*)\}/)?.[1] ?? ''
    expect(escritorio).toMatch(/--le-fs-h1: 3rem;/)
    expect(escritorio).toMatch(/--le-fs-body: 1rem;/)
  })
})

describe('53.13: espaciado, radios y movimiento (ADR-87 #5, #6 y #8)', () => {
  it('espaciado hasta 96 y margen lateral de 20 px', () => {
    expect(OSCURO['--le-space-4xl']).toBe('4rem')
    expect(OSCURO['--le-space-5xl']).toBe('6rem')
    expect(sinComentarios(leer('styles/global.css'))).toMatch(/padding-left: max\(20px, env\(safe-area-inset-left\)\)/)
  })

  // 53.19 (dueño v3): la tarjeta principal pasa a 20.
  it('radios: tarjeta 20, modal 20, contenedor 24; botón 12 y el principal en píldora', () => {
    expect(OSCURO['--le-radius-card']).toBe('1.25rem')
    expect(OSCURO['--le-radius-modal']).toBe('1.25rem')
    expect(OSCURO['--le-radius-container']).toBe('1.5rem')
    const btn = sinComentarios(leer('components/common/Button.module.css'))
    expect(btn.match(/\n\.btn \{([^}]*)\}/)?.[1]).toContain('border-radius: var(--le-radius-md);')
    expect(btn.match(/\n\.primary \{([^}]*)\}/)?.[1]).toContain('border-radius: var(--le-radius-full);')
  })

  it('las duraciones de la especificación y una sola curva', () => {
    expect(OSCURO['--le-ease']).toBe('cubic-bezier(0.2, 0.8, 0.2, 1)')
    expect([OSCURO['--le-dur-press'], OSCURO['--le-dur-hover'], OSCURO['--le-dur-tab'], OSCURO['--le-dur-modal'], OSCURO['--le-dur-page'], OSCURO['--le-dur-card']])
      .toEqual(['100ms', '150ms', '200ms', '250ms', '300ms', '350ms'])
    expect(OSCURO['--le-transition-fast']).toBe('var(--le-dur-hover) var(--le-ease)')
  })
})
