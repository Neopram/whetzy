/**
 * 50.1 (ADR-81 #1): lo que se ve al compartir whetzy.com dice lo mismo que la
 * portada. Tras 49.3 el hero pasó a «Prepárate para tu certificación…», pero la
 * imagen OG (`scripts/generate-icons.mjs`) y las etiquetas de `index.html`
 * siguieron con «Aprende Python, IA y ciberseguridad…» (medido en producción el
 * 2026-10-27). La fuente es el titular de i18n; aquí se compara con él.
 */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import es from '../i18n/es/common.json'
import en from '../i18n/en/common.json'

const FRONT = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const html = readFileSync(join(FRONT, 'index.html'), 'utf8')
const og = readFileSync(join(FRONT, 'scripts', 'generate-icons.mjs'), 'utf8')

const meta = (attr: 'name' | 'property', key: string) =>
  html.match(new RegExp(`<meta ${attr}="${key}" content="([^"]*)"`))?.[1]

describe('vista previa al compartir (50.1)', () => {
  it('index.html: título, og y twitter llevan el titular del hero en español', () => {
    const hero = es.landing.heroTitle
    expect(html.match(/<title>([^<]*)<\/title>/)?.[1]).toContain(hero)
    expect(meta('property', 'og:title')).toContain(hero)
    expect(meta('name', 'twitter:title')).toContain(hero)
    for (const d of [meta('name', 'description'), meta('property', 'og:description'), meta('name', 'twitter:description')]) {
      expect(d).toBeTruthy()
      expect(d).not.toMatch(/Aprende lo que importa|gamificación/)
    }
  })

  it('la imagen OG lleva el titular en los dos idiomas', () => {
    expect(og).toContain(es.landing.heroTitle)
    expect(og).toContain(en.landing.heroTitle)
    expect(og).not.toMatch(/justo en el borde de lo que ya sabes/)
  })

  it('el título de la pestaña de la portada no promete otra cosa', () => {
    for (const t of [es.landing.metaTitle, en.landing.metaTitle, es.docTitle.landing, en.docTitle.landing]) {
      expect(t).not.toMatch(/Aprende lo que importa|Learn what matters|ciberseguridad|cybersecurity/)
    }
  })
})
