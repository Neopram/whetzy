/**
 * Guardia de tipografía (48.2, ADR-79): tamaño, interlineado y tracking salen
 * de la escala de `design-tokens.css`, nunca de un literal. Antes había ~209
 * `font-size`, ~94 `line-height` y ~59 `letter-spacing` sueltos (0.875rem ×24,
 * 0.95rem ×14, 14px ×7…), y mínimos de 9 y 10 px. Una escala con 200 escapes
 * no es una escala.
 *
 * R1 `font-size`: `inherit`, `var(--le-fs-*)` o
 *    `clamp(var(--le-fs-*), Nvw, var(--le-fs-*))`.
 * R2 `line-height`: `inherit` o `var(--le-lh-*)`.
 * R3 `letter-spacing`: `inherit` o `var(--le-ls-*)`.
 * R4 todo token citado existe en `design-tokens.css`, y ningún `--le-fs-*`
 *    baja de 11 px (0.6875rem).
 * R5 lo mismo en los `.ts`/`.tsx` (`style={{…}}`, opciones y props JSX):
 *    `fontSize`, `lineHeight` y `letterSpacing` llevan `'var(--le-…)'`, no un
 *    número; donde la API pide px (Monaco), `tokenPx('--le-fs-…')`.
 * R6 el atajo `font:` solo como `inherit`: `font: 14px/1.5 …` colaría un
 *    tamaño y un interlineado sin pasar por R1 ni R2.
 *
 * Las excepciones van en `tipografia.excepciones.json` con su motivo; una
 * entrada que ya no casa con nada también es un fallo, para que no se pudran.
 * Los comentarios CSS no cuentan.
 */

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import excepciones from './tipografia.excepciones.json'

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const SRC = join(RAIZ, 'src')
const TOKENS = join(SRC, 'styles', 'design-tokens.css')

interface Excepcion { fichero: string; propiedad: string; valor: string; motivo: string }
interface Declaracion { fichero: string; linea: number; propiedad: string; valor: string }

function filesWith(dir: string, ext: string): string[] {
  const out: string[] = []
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry)
    if (statSync(full).isDirectory()) { if (entry !== 'test') out.push(...filesWith(full, ext)) }
    else if (entry.endsWith(ext)) out.push(full)
  }
  return out
}

/** Quita los comentarios sin mover las líneas (para citar `fichero:línea`). */
function sinComentarios(raw: string): string {
  return raw.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' '))
}

const DECLARACION = /(?<![\w-])(font-size|line-height|letter-spacing|font)\s*:\s*([^;}]+)/g

function declaraciones(file: string): Declaracion[] {
  const css = sinComentarios(readFileSync(file, 'utf8'))
  const out: Declaracion[] = []
  for (const m of css.matchAll(DECLARACION)) {
    out.push({
      fichero: relative(RAIZ, file).split('\\').join('/'),
      linea: css.slice(0, m.index).split('\n').length,
      propiedad: m[1],
      valor: m[2].replace(/\s*!important\s*$/, '').trim(),
    })
  }
  return out
}

const FS = String.raw`var\(--le-fs-[a-z0-9]+\)`
const PERMITIDO: Record<string, RegExp> = {
  'font-size': new RegExp(String.raw`^(inherit|${FS}|clamp\(\s*${FS}\s*,\s*[\d.]+vw\s*,\s*${FS}\s*\))$`),
  'line-height': /^(inherit|var\(--le-lh-[a-z]+\))$/,
  'letter-spacing': /^(inherit|var\(--le-ls-[a-z]+\))$/,
  font: /^inherit$/,
}

// `fontSize: 14` (objeto) y `fontSize={14}` (prop JSX).
const INLINE = /\b(fontSize|lineHeight|letterSpacing)\s*(?::\s*([^,}\n]+)|=\{([^}\n]+)\})/g
// `tokenPx('--le-fs-*')` para las APIs que piden px numéricos (Monaco).
const INLINE_OK = /^('(inherit|var\(--le-(fs|lh|ls)-[a-z0-9]+\))'|tokenPx\('--le-fs-[a-z0-9]+'\))$/

function inline(file: string): Declaracion[] {
  const tsx = readFileSync(file, 'utf8')
  return [...tsx.matchAll(INLINE)].map((m) => ({
    fichero: relative(RAIZ, file).split('\\').join('/'),
    linea: tsx.slice(0, m.index).split('\n').length,
    propiedad: m[1],
    valor: (m[2] ?? m[3]).trim(),
  }))
}

const esExcepcion = (d: Declaracion, e: Excepcion) =>
  e.fichero === d.fichero && e.propiedad === d.propiedad && e.valor === d.valor

const todas = filesWith(SRC, '.css').flatMap(declaraciones)
const enLinea = [...filesWith(SRC, '.tsx'), ...filesWith(SRC, '.ts')].flatMap(inline)
const lista = excepciones as Excepcion[]

describe('tipografía solo con tokens (48.2, ADR-79)', () => {
  it('encuentra declaraciones de verdad (la guardia no está vacía)', () => {
    expect(todas.filter((d) => d.propiedad === 'font-size').length).toBeGreaterThan(300)
  })

  it.each(['font-size', 'line-height', 'letter-spacing', 'font'])('%s: ningún literal fuera de la escala', (propiedad) => {
    const malas = todas
      .filter((d) => d.propiedad === propiedad && !PERMITIDO[propiedad].test(d.valor))
      .filter((d) => !lista.some((e) => esExcepcion(d, e)))
      .map((d) => `${d.fichero}:${d.linea}: ${d.propiedad}: ${d.valor}`)
    expect(malas, malas.join('\n')).toEqual([])
  })

  it('estilos en línea de los .tsx: también con tokens', () => {
    const malas = enLinea
      .filter((d) => !INLINE_OK.test(d.valor))
      .filter((d) => !lista.some((e) => esExcepcion(d, e)))
      .map((d) => `${d.fichero}:${d.linea}: ${d.propiedad}: ${d.valor}`)
    expect(malas, malas.join('\n')).toEqual([])
  })

  it('cada excepción casa con una declaración y dice por qué', () => {
    const muertas = lista.filter((e) => !e.motivo.trim() || ![...todas, ...enLinea].some((d) => esExcepcion(d, e)))
    expect(muertas).toEqual([])
  })

  it('todo token tipográfico citado existe, y ninguno baja de 11 px', () => {
    const tokens = readFileSync(TOKENS, 'utf8')
    const definidos = new Set([...tokens.matchAll(/(--le-(?:fs|lh|ls)-[a-z0-9]+)\s*:/g)].map((m) => m[1]))
    const citados = new Set(todas.flatMap((d) => [...d.valor.matchAll(/var\((--le-(?:fs|lh|ls)-[a-z0-9]+)\)/g)].map((m) => m[1])))
    expect([...citados].filter((t) => !definidos.has(t))).toEqual([])

    const pequeños = [...tokens.matchAll(/(--le-fs-[a-z0-9]+)\s*:\s*([\d.]+)(rem|px)/g)]
      .filter(([, , n, unidad]) => (unidad === 'px' ? Number(n) : Number(n) * 16) < 11)
      .map(([, nombre, n, unidad]) => `${nombre}: ${n}${unidad}`)
    expect(pequeños).toEqual([])
  })
})
