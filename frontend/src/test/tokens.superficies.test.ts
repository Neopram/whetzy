/**
 * 52.1 (ADR-82): las superficies escalonadas de la dirección 52.0.
 *
 * Cuatro tonos sin bordes (`--le-s0` a `--le-s3`), un brillo superior en vez de
 * borde y un cristal que se apaga solo. Lo que vigila:
 *
 * - s0–s2 son alias de `--le-bg`, `--le-surface` y `--le-surface-2`: si alguien
 *   les pone un hex, el tema claro deja de seguirlos.
 * - Los cuatro tonos se distinguen entre sí en los dos temas, y el texto se lee
 *   sobre todos (AA, 4.5:1). El texto de marca en claro NO va sobre s3 (4.0:1).
 * - El color de cada campo, como glifo, da 3:1 sobre los cuatro tonos
 *   (WCAG 1.4.11: un icono no es texto).
 * - La puerta del cristal: `<html data-fx="0">` y `prefers-reduced-transparency`
 *   dejan la barra en la superficie sólida s1. Y todo `backdrop-filter` de la app
 *   pasa por `--le-glass-filter`, salvo los velos de Modal y Sheet.
 */

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { TRACK_GROUPS } from '../lib/trackGroups'

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const SRC = join(RAIZ, 'src')
// Sin comentarios: la prosa de design-tokens.css cita tokens («--le-surface: cabecera…»).
const TOKENS = readFileSync(join(SRC, 'styles/design-tokens.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')

/** Declaraciones de un bloque `selector { … }`, con su valor tal cual. */
function bloque(css: string, selector: string): Record<string, string> {
  const inicio = css.indexOf(`${selector} {`)
  if (inicio < 0) throw new Error(`no está el bloque ${selector}`)
  const cuerpo = css.slice(inicio, css.indexOf('\n}', inicio))
  const mapa: Record<string, string> = {}
  for (const m of cuerpo.matchAll(/(--le-[\w-]+):\s*([^;]+);/g)) mapa[m[1]] = m[2].trim()
  return mapa
}

const OSCURO = bloque(TOKENS, ':root')
const CLARO = { ...OSCURO, ...bloque(TOKENS, ':root[data-theme="light"]') }

/** Sigue los alias `var(--le-x)` hasta un hex. */
function hex(t: Record<string, string>, nombre: string): string {
  let v = t[nombre]
  for (let i = 0; i < 5 && v?.startsWith('var('); i++) v = t[v.slice(4, -1)]
  if (!v || !/^#[0-9A-Fa-f]{6}$/.test(v)) throw new Error(`${nombre} no llega a un hex: ${t[nombre]}`)
  return v
}

function luminancia(h: string): number {
  const n = parseInt(h.slice(1), 16)
  const canal = (v: number) => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
  }
  return 0.2126 * canal((n >> 16) & 255) + 0.7152 * canal((n >> 8) & 255) + 0.0722 * canal(n & 255)
}

function ratio(a: string, b: string): number {
  const [l1, l2] = [luminancia(a), luminancia(b)]
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)
}

const TONOS = ['--le-s0', '--le-s1', '--le-s2', '--le-s3']
const TEMAS: Array<[string, Record<string, string>]> = [['oscuro', OSCURO], ['claro', CLARO]]

describe('52.1: superficies s0–s3', () => {
  it('s0–s2 son alias de los tokens de siempre y s3 tiene valor en los dos temas', () => {
    expect(OSCURO['--le-s0']).toBe('var(--le-bg)')
    expect(OSCURO['--le-s1']).toBe('var(--le-surface)')
    expect(OSCURO['--le-s2']).toBe('var(--le-surface-2)')
    expect(OSCURO['--le-s3']).toMatch(/^#[0-9A-Fa-f]{6}$/)
    expect(bloque(TOKENS, ':root[data-theme="light"]')['--le-s3']).toMatch(/^#[0-9A-Fa-f]{6}$/)
  })

  describe.each(TEMAS)('tema %s', (_tema, t) => {
    it('cada tono se distingue del siguiente', () => {
      for (let i = 0; i < TONOS.length - 1; i++) {
        expect(ratio(hex(t, TONOS[i]), hex(t, TONOS[i + 1])), `${TONOS[i]} → ${TONOS[i + 1]}`).toBeGreaterThanOrEqual(1.05)
      }
    })

    it('el texto se lee sobre los cuatro tonos (4.5:1)', () => {
      for (const texto of ['--le-text', '--le-text-secondary', '--le-text-muted']) {
        for (const tono of TONOS) {
          expect(ratio(hex(t, texto), hex(t, tono)), `${texto} sobre ${tono}`).toBeGreaterThanOrEqual(4.5)
        }
      }
    })

    it('el color de cada campo, como icono, da 3:1 sobre los cuatro tonos', () => {
      for (const { id } of TRACK_GROUPS) {
        for (const tono of TONOS) {
          expect(ratio(hex(t, `--le-field-${id}`), hex(t, tono)), `${id} sobre ${tono}`).toBeGreaterThanOrEqual(3)
        }
      }
    })
  })

  // 52.2b: IconTile pinta el glifo del color del campo sobre ese mismo color
  // mezclado con s2. Cuanto más tinte, menos contraste: el % sale del CSS.
  it('el glifo de cada campo da 3:1 sobre su baldosa de IconTile, en los dos temas', () => {
    const css = readFileSync(join(SRC, 'components/common/IconTile.module.css'), 'utf8')
    const m = css.match(/color-mix\(in srgb, var\(--c\) (\d+)%, var\(--le-s2\)\)/)
    expect(m, 'IconTile ya no mezcla --c con s2').not.toBeNull()
    const p = Number(m![1]) / 100
    const mezcla = (a: string, b: string) => {
      const [x, y] = [parseInt(a.slice(1), 16), parseInt(b.slice(1), 16)]
      const c = [16, 8, 0].map((s) => Math.round(((x >> s) & 255) * p + ((y >> s) & 255) * (1 - p)))
      return '#' + c.map((v) => v.toString(16).padStart(2, '0')).join('')
    }
    for (const [tema, t] of TEMAS) {
      for (const { id } of TRACK_GROUPS) {
        const glifo = hex(t, `--le-field-${id}`)
        expect(ratio(glifo, mezcla(glifo, hex(t, '--le-s2'))), `${tema} ${id}`).toBeGreaterThanOrEqual(3)
      }
    }
  })

  it('el texto de marca se lee sobre s3 en oscuro, y en claro NO: por eso no va ahí', () => {
    expect(ratio(hex(OSCURO, '--le-brand-text'), hex(OSCURO, '--le-s3'))).toBeGreaterThanOrEqual(4.5)
    expect(ratio(hex(CLARO, '--le-brand-text'), hex(CLARO, '--le-s3'))).toBeLessThan(4.5)
  })

  it('el brillo superior es una línea de luz, no un borde', () => {
    expect(OSCURO['--le-shadow-inset']).toBe('inset 0 1px 0 var(--le-inner-light)')
    expect(OSCURO['--le-inner-light']).toContain('transparent')
    expect(bloque(TOKENS, ':root[data-theme="light"]')['--le-inner-light']).toContain('transparent')
  })
})

describe('52.1: la puerta del cristal', () => {
  // 53.1 (ADR-86 #3): la misma puerta apaga los halos neón.
  const SOLIDO = {
    '--le-glass-bg': 'var(--le-s1)',
    '--le-glass-filter': 'none',
    '--le-neon-glow': 'none',
    '--le-neon-glow-strong': 'none',
    '--le-cta-glow': 'none',
  }

  it('con el dial de efectos a 0 la barra es sólida', () => {
    expect(bloque(TOKENS, ':root[data-fx="0"]')).toEqual(SOLIDO)
  })

  it('con prefers-reduced-transparency la barra es sólida', () => {
    const i = TOKENS.indexOf('@media (prefers-reduced-transparency: reduce) {')
    expect(i).toBeGreaterThan(-1)
    expect(bloque(TOKENS.slice(i), '  :root')).toEqual(SOLIDO)
    // El claro redefine los halos con más especificidad que `:root`: la puerta
    // tiene que repetirse para él dentro de la misma media query.
    const claro = bloque(TOKENS.slice(i), '  :root[data-theme="light"]')
    for (const k of ['--le-neon-glow', '--le-neon-glow-strong', '--le-cta-glow']) expect(claro[k], k).toBe('none')
  })

  it('sin puerta, el cristal es translúcido y desenfoca', () => {
    expect(OSCURO['--le-glass-bg']).toContain('transparent')
    expect(OSCURO['--le-glass-filter']).toMatch(/^blur\(/)
  })

  // Los velos tras un modal u hoja oscurecen lo de detrás: no son una superficie.
  const VELOS = ['components/common/Modal.module.css', 'components/common/Sheet.module.css']

  function hojas(dir: string): string[] {
    return readdirSync(dir).flatMap((e) => {
      const full = join(dir, e)
      return statSync(full).isDirectory() ? hojas(full) : e.endsWith('.css') ? [full] : []
    })
  }

  it('todo backdrop-filter de la app pasa por --le-glass-filter (salvo los velos)', () => {
    const fuera: string[] = []
    for (const f of hojas(SRC)) {
      const rel = relative(SRC, f).split('\\').join('/')
      if (VELOS.includes(rel)) continue
      const css = readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
      // §7 de 52.1: también con espacio antes de «:» y como última declaración sin «;».
      for (const m of css.matchAll(/(?:-webkit-)?backdrop-filter\s*:\s*([^;}]+)/g)) {
        if (m[1].trim() !== 'var(--le-glass-filter)') fuera.push(`${rel}: ${m[0]}`)
      }
    }
    expect(fuera).toEqual([])
  })

  it('ningún componente pone backdropFilter en línea (salvo los velos)', () => {
    const tsx = (dir: string): string[] =>
      readdirSync(dir).flatMap((e) => {
        const full = join(dir, e)
        if (statSync(full).isDirectory()) return e === 'test' ? [] : tsx(full)
        return /\.tsx?$/.test(e) && !/\.test\.tsx?$/.test(e) ? [full] : []
      })
    const fuera = tsx(SRC)
      .map((f) => relative(SRC, f).split('\\').join('/'))
      .filter((rel) => !/components\/common\/(Modal|Sheet)\.tsx$/.test(rel))
      .filter((rel) => /backdropFilter|WebkitBackdropFilter/.test(readFileSync(join(SRC, rel), 'utf8')))
    expect(fuera).toEqual([])
  })
})
