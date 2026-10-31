/**
 * 53.1 (ADR-86): el acabado neón de docs/design/neon/ vive en los tokens y las
 * piezas comunes lo toman de ahí. Si alguien quita un token de un tema, o el
 * botón principal vuelve al cian plano, esto salta. Los halos y su puerta los
 * vigila tokens.superficies; el texto sobre la píldora, tokens.contraste; las
 * barras y Card, marco.52.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = join(__dirname, '..')
const TOKENS = readFileSync(join(SRC, 'styles/design-tokens.css'), 'utf8')
const sinComentarios = (c: string) => c.replace(/\/\*[\s\S]*?\*\//g, '')

function bloque(css: string, selector: string): Record<string, string> {
  const inicio = css.indexOf(`${selector} {`)
  if (inicio < 0) throw new Error(`no está el bloque ${selector}`)
  const cuerpo = css.slice(inicio, css.indexOf('\n}', inicio))
  const mapa: Record<string, string> = {}
  for (const m of cuerpo.matchAll(/(--le-[\w-]+):\s*([^;]+);/g)) mapa[m[1]] = m[2].trim()
  return mapa
}

const OSCURO = bloque(TOKENS, ':root')
const CLARO = bloque(TOKENS, ':root[data-theme="light"]')

describe('53.1: los tokens neón', () => {
  it.each([
    '--le-neon', '--le-neon-line', '--le-neon-line-strong', '--le-neon-glow', '--le-neon-glow-strong',
    '--le-card-bg', '--le-cta-top', '--le-cta-bottom', '--le-cta-bg', '--le-cta-glow', '--le-bg-aura',
  ])('%s existe en el tema oscuro', (t) => {
    expect(OSCURO[t], t).toBeTruthy()
  })

  // El claro hereda lo que no redefine; estos dependen del color y se ajustan.
  it.each(['--le-neon', '--le-neon-line', '--le-neon-glow', '--le-neon-glow-strong', '--le-card-bg', '--le-cta-top', '--le-cta-bottom', '--le-cta-glow', '--le-bg-aura'])(
    '%s se redefine en el tema claro',
    (t) => {
      expect(CLARO[t], t).toBeTruthy()
      expect(CLARO[t]).not.toBe(OSCURO[t])
    },
  )

  it('la línea pasa por color-mix con transparente, no por rgba', () => {
    expect(OSCURO['--le-neon-line']).toContain('transparent')
    expect(CLARO['--le-neon-line']).toContain('transparent')
  })

  // 53.15: el dueño eligió el 2026-10-31 la opción A, «idéntico a los PNG», frente a la
  // regla de la guía v2 (ADR-87 #7, «halo solo en foco»): toda tarjeta lleva línea y halo
  // azul, y el foco, el halo cian más fuerte.
  it('toda tarjeta lleva halo azul (decisión A); el foco, el cian más fuerte', () => {
    for (const tema of [OSCURO, CLARO]) {
      expect(tema['--le-neon-glow']).toContain('var(--le-neon)')
      expect(tema['--le-neon-glow-strong']).toContain('var(--le-brand)')
    }
  })
})

describe('53.1: las piezas comunes toman el neón de los tokens', () => {
  const css = (f: string) => sinComentarios(readFileSync(join(SRC, f), 'utf8'))

  it('el botón principal es la píldora cian con halo', () => {
    const r = css('components/common/Button.module.css').match(/\n\.primary\s*{([^}]*)}/)?.[1] ?? ''
    expect(r).toContain('background: var(--le-cta-bg);')
    expect(r).toContain('border-radius: var(--le-radius-full);')
    expect(r).toContain('var(--le-cta-glow)')
  })

  it('el fondo de la página lleva el halo de arriba', () => {
    const r = css('styles/global.css').match(/\nbody\s*{([^}]*)}/)?.[1] ?? ''
    expect(r).toContain('background-image: var(--le-bg-aura);')
  })
})
