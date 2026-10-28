/**
 * 50.1 (ADR-81 #1), verificador §7 ronda 1: ningún campo de texto con un tamaño
 * que en el móvil quede por debajo de 16 px (iOS acerca la pantalla al
 * enfocarlo). El e2e `campos-16px.spec.ts` mide lo que visita; esta guarda lee
 * todo el CSS, así que también ve lo que el e2e no visita. A la primera se
 * escaparon los formularios de instructor (`.formGroup input`, 15 px) y los del
 * panel del dueño (`font: inherit`); `.referral-section input` (13 px) también
 * salía, aunque hoy ningún .tsx usa esa clase.
 *
 * Una regla «apunta a un campo» si su selector nombra `input`, `textarea` o
 * `select` (también como descendiente) o una clase que algún `.tsx` pone en uno
 * de ellos. Su `font-size` efectivo (el último, contando `font:`) tiene que ser
 * `--le-fs-field`, `--le-fs-fieldsm`, `--le-fs-input` o un token de ≥ 16 px.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'

const SRC = join(dirname(fileURLToPath(import.meta.url)), '..')

function walk(dir: string, ext: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) walk(p, ext, out)
    else if (p.endsWith(ext)) out.push(p)
  }
  return out
}

// Tamaño en px de cada --le-fs-* que es un número (design-tokens.css).
const tokens = readFileSync(join(SRC, 'styles', 'design-tokens.css'), 'utf8')
const PX = new Map([...tokens.matchAll(/(--le-fs-[a-z0-9]+)\s*:\s*([\d.]+)(rem|px)/g)]
  .map(([, name, n, unit]) => [name, unit === 'rem' ? Number(n) * 16 : Number(n)]))
const FIELD_TOKENS = new Set(['--le-fs-field', '--le-fs-fieldsm', '--le-fs-input'])

/**
 * Los atributos de cada <input>/<textarea>/<select> de texto de un .tsx. Se lee
 * hasta el `>` que cierra la etiqueta fuera de llaves: con una regex `[^>]*` el
 * `=>` de un `onChange={(e) => …}` cortaba la etiqueta antes de `className`, y
 * los campos de DeleteAccount quedaban fuera (verificador §7 de 50.1, ronda 2).
 */
function fieldTags(s: string): string[] {
  const out: string[] = []
  for (const m of s.matchAll(/<(input|textarea|select)\b/g)) {
    let depth = 0
    let i = m.index! + m[0].length
    for (; i < s.length; i++) {
      const ch = s[i]
      if (ch === '{') depth++
      else if (ch === '}') depth--
      else if (ch === '>' && depth === 0) break
    }
    const attrs = s.slice(m.index! + m[0].length, i)
    if (!/type="(checkbox|radio|range|hidden|file|color)"/.test(attrs)) out.push(attrs)
  }
  return out
}

/** Clases que algún .tsx pone en un campo de texto, por fichero CSS ('*' = globales). */
function fieldClasses(): Map<string, Set<string>> {
  const out = new Map<string, Set<string>>()
  const add = (key: string, cls: string) => {
    if (!out.has(key)) out.set(key, new Set())
    out.get(key)!.add(cls)
  }
  for (const f of walk(SRC, '.tsx')) {
    if (f.includes(join('src', 'test'))) continue
    const s = readFileSync(f, 'utf8')
    const mods = new Map([...s.matchAll(/import (\w+) from '([^']+\.module\.css)'/g)]
      .map(([, alias, path]) => [alias, resolve(dirname(f), path)]))
    for (const attrs of fieldTags(s)) {
      for (const [, alias, cls] of attrs.matchAll(/(\w+)\.(\w+)/g)) {
        const css = mods.get(alias)
        if (css) add(css, cls)
      }
      for (const [, list] of attrs.matchAll(/className="([^"]+)"/g)) {
        for (const cls of list.split(/\s+/)) add('*', cls)
      }
    }
  }
  return out
}

/** Un `fontSize` en línea en un campo se salta todo el CSS: no se admite. */
function inlineSizes(): string[] {
  const hits: string[] = []
  for (const f of walk(SRC, '.tsx')) {
    if (f.includes(join('src', 'test'))) continue
    for (const attrs of fieldTags(readFileSync(f, 'utf8'))) {
      if (/fontSize|font-size/.test(attrs)) hits.push(relative(SRC, f))
    }
  }
  return hits
}

/** El tamaño que deja la regla: la última declaración `font-size` o `font`. */
function effectiveSize(body: string): string | null {
  let last: string | null = null
  for (const [, prop, value] of body.matchAll(/(?<![\w-])(font-size|font)\s*:\s*([^;]+)/g)) {
    if (prop === 'font-size') last = value.trim()
    else last = value.trim() === 'inherit' ? 'inherit' : (value.match(/var\(--le-fs-[a-z0-9]+\)/)?.[0] ?? value.trim())
  }
  return last
}

function sizeOk(value: string): boolean {
  const token = value.match(/^var\((--le-fs-[a-z0-9]+)\)$/)?.[1]
  if (!token) return false
  return FIELD_TOKENS.has(token) || (PX.get(token) ?? 0) >= 16
}

type Hit = { where: string; selector: string; size: string }

function scan(classes: Map<string, Set<string>>): { hits: Hit[]; fieldRules: number } {
  const hits: Hit[] = []
  let fieldRules = 0
  for (const f of walk(SRC, '.css')) {
    const isGlobal = f.endsWith(join('styles', 'global.css'))
    const own = new Set([...(classes.get(f) ?? []), ...(f.endsWith('.module.css') ? [] : classes.get('*') ?? [])])
    const css = readFileSync(f, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
    for (const m of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
      const selector = m[1].trim().split(/\s+/).join(' ')
      if (selector.startsWith('@')) continue
      const parts = selector.split(',').map((p) => p.trim())
      const targets = parts.some((p) => !/:(focus|hover|disabled|placeholder)/.test(p) && (
        /(^|[\s>+~])(input|textarea|select)\b/.test(p) ||
        [...p.matchAll(/\.([\w-]+)/g)].some(([, c]) => own.has(c) && p.endsWith(`.${c}`))))
      if (!targets) continue
      const size = effectiveSize(m[2])
      if (size === null) continue
      fieldRules++
      // La única excepción: la regla base de global.css (`inherit`), que los
      // @media de 16 px (estrecho y táctil) sustituyen.
      if (isGlobal && size === 'inherit' && selector === 'input, textarea, select') continue
      if (!sizeOk(size)) hits.push({ where: `${relative(SRC, f)}:${css.slice(0, m.index).split('\n').length}`, selector, size })
    }
  }
  return { hits, fieldRules }
}

describe('campos de texto a 16 px en el móvil (50.1)', () => {
  const classes = fieldClasses()

  it('la guarda ve campos: clases de AuthScreen y reglas con tamaño', () => {
    const auth = [...classes.entries()].find(([f]) => f.endsWith('AuthScreen.module.css'))
    expect(auth?.[1].has('input')).toBe(true)
    expect(scan(classes).fieldRules).toBeGreaterThan(10)
  })

  it('la guarda lee las etiquetas enteras: los cuatro campos de DeleteAccount llevan su clase', () => {
    const del = [...classes.entries()].find(([f]) => f.endsWith('DeleteAccountScreen.module.css'))
    expect(del?.[1].has('input')).toBe(true)
  })

  it('ningún campo lleva un tamaño de letra en línea', () => {
    expect(inlineSizes()).toEqual([])
  })

  it('en una pantalla táctil, a cualquier ancho, los campos y sus tokens suben a 16 px', () => {
    const g = readFileSync(join(SRC, 'styles', 'global.css'), 'utf8')
    const coarse = g.match(/@media \(pointer: coarse\) \{([\s\S]*?)\n\}/)?.[1] ?? ''
    expect(coarse).toMatch(/input, select, textarea \{[^}]*font-size: var\(--le-fs-input\)/)
    expect(coarse).toMatch(/--le-fs-field: var\(--le-fs-input\)/)
    expect(coarse).toMatch(/--le-fs-fieldsm: var\(--le-fs-input\)/)
  })

  it('ninguna regla de un campo deja un tamaño por debajo de 16 px', () => {
    const { hits } = scan(classes)
    expect(hits, hits.map((h) => `${h.where} ${h.selector} → ${h.size}`).join('\n')).toEqual([])
  })
})
