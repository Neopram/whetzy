/**
 * Guardia de contraste sobre los tokens, no sobre capturas.
 *
 * El modo oscuro es el tema por defecto de la app, y en el se colaron cuatro
 * combinaciones ilegibles a la vez (medidas en produccion el 2026-09-20):
 * el idioma seleccionado en el registro a 1.08:1, las pildoras de misiones y
 * racha a 1.1:1, el dia de hoy a 1.7:1 y el logo y la pestana activa a 2.75:1.
 *
 * Todas venian del mismo error: usar un token que sigue al tema (`--le-text`)
 * encima de una tinta que **no** sigue al tema, o usar un color de relleno
 * (`--le-brand-deep`) como si fuera un glifo. Este test fija las parejas.
 */

import { readdirSync, readFileSync, type Dirent } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

// `__dirname` no existe en el modulo ESM que compila `tsc -b`.
const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..', '..')

function bloque(css: string, selector: string): Record<string, string> {
  const inicio = css.indexOf(`${selector} {`)
  if (inicio < 0) throw new Error(`no está el bloque ${selector}`)
  const cuerpo = css.slice(inicio, css.indexOf('\n}\n', inicio))
  const mapa: Record<string, string> = {}
  for (const m of cuerpo.matchAll(/(--le-[\w-]+):\s*(#[0-9A-Fa-f]{3,8})\s*;/g)) {
    mapa[m[1]] = m[2]
  }
  return mapa
}

function tokens(): Record<string, string> {
  // Solo el primer bloque `:root { … }`: desde la serie 34 es el tema oscuro
  // Obsidian, el que ve un usuario por defecto. El claro vive aparte, en
  // `:root[data-theme="light"]`, y solo si el usuario lo elige.
  return bloque(readFileSync(join(RAIZ, 'src/styles/design-tokens.css'), 'utf8'), ':root')
}

/** El tema claro redefine solo parte de los tokens: lo que no toca hereda del oscuro. */
function tokensClaro(): Record<string, string> {
  const css = readFileSync(join(RAIZ, 'src/styles/design-tokens.css'), 'utf8')
  return { ...bloque(css, ':root'), ...bloque(css, ':root[data-theme="light"]') }
}

function luminancia(hex: string): number {
  const h = hex.replace('#', '')
  const pleno = h.length === 3 ? h.split('').map((c) => c + c).join('') : h.slice(0, 6)
  const n = parseInt(pleno, 16)
  const canal = (v: number) => {
    const s = v / 255
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
  }
  return 0.2126 * canal((n >> 16) & 255) + 0.7152 * canal((n >> 8) & 255) + 0.0722 * canal(n & 255)
}

function ratio(a: string, b: string): number {
  const l1 = luminancia(a)
  const l2 = luminancia(b)
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)
}

function hojasDeEstilo(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e: Dirent) =>
    e.isDirectory()
      ? hojasDeEstilo(join(dir, e.name))
      : e.name.endsWith('.css')
        ? [join(dir, e.name)]
        : [],
  )
}

/** Texto sobre una tinta clara FIJA (igual en ambos temas) -> color fijo. */
const SOBRE_TINTA_FIJA: Array<[string, string, string]> = [
  ['idioma seleccionado en el registro', '--le-brand-on-tint', '--le-brand-light'],
  ['pildora de racha', '--le-success-on-tint', '--le-green-light'],
  ['pildora de misiones', '--le-warning-text', '--le-orange-light'],
]

describe('texto sobre tintas que no cambian con el tema', () => {
  const t = tokens()

  it.each(SOBRE_TINTA_FIJA)('%s cumple AA', (_nombre, texto, fondo) => {
    expect(t[texto], `falta ${texto}`).toBeDefined()
    expect(t[fondo], `falta ${fondo}`).toBeDefined()
    expect(ratio(t[texto], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })

})

describe('texto de la app sobre fondo y superficie (tema oscuro por defecto)', () => {
  const t = tokens()
  const TEXTOS = ['--le-text', '--le-text-secondary', '--le-text-muted', '--le-danger-text', '--le-success-text', '--le-warning-text', '--le-brand-text']
  const FONDOS = ['--le-bg', '--le-surface', '--le-bg-elevated']

  it.each(TEXTOS.flatMap((x) => FONDOS.map((f) => [x, f])))('%s sobre %s cumple AA', (texto, fondo) => {
    expect(ratio(t[texto], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })
})

describe('color de marca como glifo en el tema oscuro', () => {
  const t = tokens()

  it('--le-brand-text se lee sobre la superficie oscura', () => {
    expect(ratio(t['--le-brand-text'], t['--le-surface'])).toBeGreaterThanOrEqual(4.5)
  })

  it('--le-brand-deep NO, que es por lo que no debe usarse como texto', () => {
    expect(ratio(t['--le-brand-deep'], t['--le-surface'])).toBeLessThan(4.5)
  })

  it('ninguna hoja usa --le-brand-deep como `color`', () => {
    const culpables: string[] = []
    for (const f of hojasDeEstilo(join(RAIZ, 'src'))) {
      const nombre = f.split(/[\\/]/).pop() ?? f
      for (const linea of readFileSync(f, 'utf8').split('\n')) {
        // `border-color:` y `box-shadow:` son rellenos y siguen valiendo; lo que
        // no puede ser es un glifo, que en la superficie oscura queda a 2.75:1.
        if (/(^|[^-])color:\s*var\(--le-brand-deep\)/.test(linea)) {
          culpables.push(`${nombre}: ${linea.trim()}`)
        }
      }
    }
    // HomeScreen lo pone sobre un `background: #fff` explicito, donde da 5.19:1.
    expect(culpables.filter((c) => !c.startsWith('HomeScreen.module.css'))).toEqual([])
  })
})

describe('rellenos que llevan texto encima', () => {
  const t = tokens()
  // Como en la landing: sobre cian, verde, rojo o morado el texto es oscuro
  // (--le-text-inverse). El blanco sobre el cian se queda en 2,4:1.
  // brand-2 y brand-dark son el hover y el degradado de los botones de marca.
  const RELLENOS = ['--le-brand', '--le-brand-2', '--le-brand-dark', '--le-green', '--le-green-dark', '--le-danger', '--le-red', '--le-orange', '--le-purple', '--le-gold']

  it.each(RELLENOS)('--le-text-inverse sobre %s cumple AA', (fondo) => {
    expect(ratio(t['--le-text-inverse'], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })

  // 53.1: la píldora del botón principal y de la pestaña activa (degradado cian).
  it.each(['--le-cta-top', '--le-cta-bottom'])('--le-text-inverse sobre %s (píldora neón) cumple AA', (fondo) => {
    expect(ratio(t['--le-text-inverse'], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })

  it('el blanco NO sirve sobre el cian de marca: por eso ningún botón lo usa', () => {
    expect(ratio('#FFFFFF', t['--le-brand'])).toBeLessThan(4.5)
  })
})

describe('la llama de la racha (TopBar, --le-gold) se distingue de la barra', () => {
  // Un icono no es texto: WCAG 1.4.11 pide 3:1 contra lo que tiene al lado.
  it.each([
    ['oscuro', tokens()],
    ['claro', tokensClaro()],
  ])('tema %s', (_tema, t) => {
    expect(ratio(t['--le-gold'], t['--le-bg'])).toBeGreaterThanOrEqual(3)
  })
})

describe('tema claro (Perfil → tema claro)', () => {
  // Hasta el cambio a los colores del logo (2026-10-13) el claro solo se medía
  // a mano: un acento claro nuevo podía dejar el texto de marca a 3:1 sin que
  // nada saltara.
  const t = tokensClaro()
  const TEXTOS = ['--le-text', '--le-text-secondary', '--le-text-muted', '--le-danger-text', '--le-success-text', '--le-warning-text', '--le-brand-text']
  const FONDOS = ['--le-bg', '--le-surface']

  it.each(TEXTOS.flatMap((x) => FONDOS.map((f) => [x, f])))('%s sobre %s cumple AA', (texto, fondo) => {
    expect(ratio(t[texto], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })

  // En claro --le-text-inverse es blanco: los rellenos tienen que oscurecerse.
  it.each(['--le-brand', '--le-brand-2', '--le-brand-dark', '--le-green', '--le-danger', '--le-purple', '--le-cta-top', '--le-cta-bottom'])('--le-text-inverse sobre %s cumple AA', (fondo) => {
    expect(ratio(t['--le-text-inverse'], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })

  it.each([
    ['--le-brand-on-tint', '--le-brand-light'],
    ['--le-purple-on-tint', '--le-purple-light'],
  ])('%s sobre %s cumple AA', (texto, fondo) => {
    expect(ratio(t[texto], t[fondo])).toBeGreaterThanOrEqual(4.5)
  })
})

describe('46.4: pares de los ficheros que dejaron theme/tokens.css', () => {
  // `--le-surface-2` sustituye a `--bg-dark-tertiary`: cabecera de tabla, pestaña
  // activa, tarjeta de perfil y onboarding pintan texto encima.
  const temas: Array<[string, Record<string, string>]> = [
    ['oscuro', tokens()],
    ['claro', tokensClaro()],
  ]

  describe.each(temas)('tema %s', (_tema, t) => {
    const TEXTOS = ['--le-text', '--le-text-secondary', '--le-text-muted']
    it.each(TEXTOS)('%s sobre --le-surface-2 cumple AA', (texto) => {
      expect(ratio(t[texto], t['--le-surface-2'])).toBeGreaterThanOrEqual(4.5)
    })

    // `color: var(--le-brand)` (enlaces al pasar el ratón, pestaña activa),
    // `--le-red` (errores del playground y admin), `--le-blue` (degradado del
    // avatar): como glifo sobre fondo y superficie. Sobre --le-surface-2 el
    // cian claro se queda en 4,39:1, pero ningún texto de marca se pinta ahí:
    // las pestañas y opciones activas llevan un tinte translúcido sobre --le-bg.
    const GLIFOS = ['--le-brand', '--le-red']
    const SUPERFICIES = ['--le-bg', '--le-surface']
    it.each(GLIFOS.flatMap((g) => SUPERFICIES.map((s) => [g, s])))('%s sobre %s cumple AA', (g, s) => {
      expect(ratio(t[g], t[s])).toBeGreaterThanOrEqual(4.5)
    })

    it('el texto del banner (blanco) se lee sobre --le-brand-deep', () => {
      expect(ratio('#FFFFFF', t['--le-brand-deep'])).toBeGreaterThanOrEqual(4.5)
    })
  })

  it('el placeholder de Monaco (fijo, igual en los dos temas) cumple AA', () => {
    const t = tokens()
    expect(ratio(t['--le-editor-loading-text'], t['--le-editor-loading-bg'])).toBeGreaterThanOrEqual(4.5)
  })
})

/**
 * 53.13 b: StatusChip. Su fondo es un porcentaje del propio color del texto
 * sobre la superficie (`color-mix(… currentColor N %, transparent)`), y eso
 * baja el contraste justo donde el texto es más claro que su tinte. El e2e
 * `axe-rutas` lo cazó el 2026-11-07 en tema claro (`--le-brand-text` y
 * `--le-band-developing`, 4,27:1 sobre su tinte); esta guarda lo ve en segundos.
 * Lee del CSS tanto el token de cada estado como el porcentaje del tinte, y
 * comprueba las dos superficies de cada tema.
 */
describe('53.13 b: StatusChip, texto sobre su propio tinte', () => {
  const css = readFileSync(join(RAIZ, 'src/components/common/StatusChip.module.css'), 'utf8')
  const ESTADOS = ['success', 'progress', 'warning', 'error', 'info']
  const porcentaje = Number(css.match(/background:\s*color-mix\(in srgb,\s*currentColor\s+(\d+)%/)?.[1])
  const tokenDe = (estado: string) =>
    css.match(new RegExp(`\\.${estado}\\s*\\{\\s*color:\\s*var\\((--le-[\\w-]+)\\)`))?.[1]

  /** Mezcla sRGB como `color-mix(in srgb, fg p%, bg)`. */
  function mezcla(fg: string, bg: string, p: number): string {
    const c = (h: string) => { const n = parseInt(h.replace('#', '').slice(0, 6), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255] }
    const [f, b] = [c(fg), c(bg)]
    return '#' + f.map((v, i) => Math.round(v * p + b[i] * (1 - p)).toString(16).padStart(2, '0')).join('')
  }

  it('el CSS declara un tinte en porcentaje y un token por estado', () => {
    expect(porcentaje).toBeGreaterThan(0)
    for (const e of ESTADOS) expect(tokenDe(e), `estado ${e}`).toBeDefined()
  })

  for (const [tema, t] of [['oscuro', tokens()], ['claro', tokensClaro()]] as const) {
    for (const estado of ESTADOS) {
      it(`${estado} se lee sobre su tinte en el tema ${tema} (≥ 4,5:1)`, () => {
        const token = tokenDe(estado) as string
        const fg = t[token]
        expect(fg, `${token} tiene que ser un color hexadecimal en el tema ${tema}`).toBeDefined()
        for (const base of ['--le-bg', '--le-surface']) {
          const fondo = mezcla(fg, t[base], porcentaje / 100)
          expect(ratio(fg, fondo), `${token} sobre su tinte encima de ${base}`).toBeGreaterThanOrEqual(4.5)
        }
      })
    }
  }
})

/**
 * 53.13 b: campos (Select e IconInput). WCAG 1.4.11: el borde de un campo es lo
 * único que marca dónde acaba, así que se distingue del fondo con 3:1. El
 * `--le-neon-line` que usa el registro es translúcido y daba 1,7:1 en claro y
 * 2,9:1 en oscuro (revisión adversaria del 2026-11-07). Aquí el borde tiene que
 * ser un token de color sólido que se pueda medir: uno translúcido no se puede
 * comprobar y falla a propósito.
 */
describe('53.13 b: el borde de los campos se distingue del fondo (WCAG 1.4.11)', () => {
  const css = readFileSync(join(RAIZ, 'src/components/common/Field.module.css'), 'utf8')
  const token = css.match(/\.control\s*\{[^}]*?border:\s*1px solid var\((--le-[\w-]+)\)/)?.[1]

  it('el CSS declara el borde del campo con un token', () => {
    expect(token).toBeDefined()
  })

  for (const [tema, t] of [['oscuro', tokens()], ['claro', tokensClaro()]] as const) {
    for (const base of ['--le-bg', '--le-surface']) {
      it(`el borde sobre ${base} en el tema ${tema} (≥ 3:1)`, () => {
        const borde = t[token as string]
        expect(borde, `${token} tiene que ser un color hexadecimal sólido en el tema ${tema}, no un color-mix translúcido`).toBeDefined()
        expect(ratio(borde, t[base])).toBeGreaterThanOrEqual(3)
      })
    }
  }
})
