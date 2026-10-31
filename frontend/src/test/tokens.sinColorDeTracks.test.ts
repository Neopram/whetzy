/**
 * 52.1 (ADR-82): el color va por campo, nunca por ruta.
 *
 * La dirección 52.0 pinta el icono o el nodo de una ruta con el color de su
 * campo (los cinco de `lib/trackGroups.ts`). Con 46 rutas, un color por ruta
 * sería un arcoíris sin significado, y verde, oro y rojo ya son de las bandas.
 * Esta guarda vigila que:
 *
 * - design-tokens.css define `--le-field-<campo>` para los cinco campos y
 *   ninguno más;
 * - fuera de design-tokens.css y `lib/trackGroups.ts` nadie escribe
 *   `--le-field-…` a mano: se pide con `fieldColorVar()`;
 * - ningún fichero define una variable de color por ruta ni asigna un color a
 *   un id `trackNN`.
 */

import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { CERT_FIELDS, TRACK_GROUPS, fieldColorVar } from '../lib/trackGroups'

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const SRC = join(RAIZ, 'src')
const TOKENS = 'styles/design-tokens.css'
const DONDE_SE_PIDE = 'lib/trackGroups.ts'

function fuentes(dir: string): string[] {
  return readdirSync(dir).flatMap((e) => {
    const full = join(dir, e)
    if (statSync(full).isDirectory()) return e === 'test' ? [] : fuentes(full)
    return /\.(css|ts|tsx)$/.test(e) && !/\.test\.tsx?$/.test(e) ? [full] : []
  })
}

const FICHEROS = fuentes(SRC).map((f) => ({
  rel: relative(SRC, f).split('\\').join('/'),
  texto: readFileSync(f, 'utf8'),
}))

describe('52.1: el color va por campo, no por ruta', () => {
  it('design-tokens.css define un color por cada campo y ninguno más', () => {
    const css = FICHEROS.find((f) => f.rel === TOKENS)!.texto
    const definidos = new Set([...css.matchAll(/(--le-field-[\w-]+):/g)].map((m) => m[1]))
    expect([...definidos].sort()).toEqual(TRACK_GROUPS.map((g) => `--le-field-${g.id}`).sort())
  })

  it('nadie escribe --le-field-… a mano: se pide con fieldColorVar()', () => {
    const aMano = FICHEROS.filter((f) => f.rel !== TOKENS && f.rel !== DONDE_SE_PIDE && f.texto.includes('--le-field-'))
    expect(aMano.map((f) => f.rel)).toEqual([])
  })

  it('ninguna variable de color por ruta', () => {
    const porRuta = FICHEROS.flatMap((f) =>
      [...f.texto.matchAll(/(--[\w-]*track[\w-]*)\s*:/gi)].map((m) => `${f.rel}: ${m[1]}`),
    )
    expect(porRuta).toEqual([])
  })

  it('ningún id trackNN lleva un color asignado', () => {
    const colorPorId = /['"]?track\d{2}['"]?\s*:\s*['"`](#[0-9A-Fa-f]{3,8}|var\(--|rgba?\(|hsla?\()/g
    const hallados = FICHEROS.flatMap((f) => [...f.texto.matchAll(colorPorId)].map((m) => `${f.rel}: ${m[0]}`))
    expect(hallados).toEqual([])
  })

  // 52.3.2: el catálogo pintaba un punto con `tr.color` (el hex de tracks.json):
  // un color por ruta que la guarda de arriba no veía por venir de la API.
  it('ningún estilo toma el color de una ruta de la API (`.color`)', () => {
    const delApi = /(background|color|borderColor|fill|stroke)\s*:\s*[\w.?]*\.color\b/g
    const hallados = FICHEROS.filter((f) => f.rel.endsWith('.tsx'))
      .flatMap((f) => [...f.texto.matchAll(delApi)].map((m) => `${f.rel}: ${m[0]}`))
    expect(hallados).toEqual([])
  })

  it('fieldColorVar da el color del campo de cada ruta, y el de marca si no tiene', () => {
    for (const { id, tracks } of TRACK_GROUPS) {
      for (const t of tracks) expect(fieldColorVar(t)).toBe(`var(--le-field-${id})`)
    }
    for (const [t, campo] of Object.entries(CERT_FIELDS)) expect(fieldColorVar(t)).toBe(`var(--le-field-${campo})`)
    expect(fieldColorVar('track99')).toBe('var(--le-brand)')
  })
})
