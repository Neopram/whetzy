/**
 * Auditoría de UI del 31-10 (medido en un navegador a 390, 768 y 1280 px):
 *
 * 1. La barra inferior es fija y se ve a todos los anchos, pero `.app-content` solo
 *    reservaba su hueco hasta 480 px, y el bloque `@supports` de global.css (mismo
 *    selector, más abajo) lo pisaba con 16 px: el final de Hoy y de Perfil quedaba
 *    bajo la barra. Ahora App.tsx marca `<main data-bottom-nav>` cuando pinta la barra
 *    (no en las pantallas inmersivas) y la última regla del fichero reserva su altura.
 * 2. La fila «Evaluar» de Rutas sangra hasta el borde de la pantalla. Desde 53.13
 *    (ADR-87 #5) el body deja 20 px a cada lado, y el margen negativo de antes solo
 *    salía de `.screen`: las tarjetas se cortaban 20 px dentro del borde.
 *
 * Son guardas sobre el código fuente de los dos ficheros: un número que vive en dos
 * sitios (el 20 de global.css y el de la fila) o una regla cuyo orden importa solo se
 * rompe de verdad si algo lo vigila.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const SRC = join(__dirname, '..');
const leer = (ruta: string) => readFileSync(join(SRC, ruta), 'utf8');

describe('el hueco de la barra inferior', () => {
  const css = leer('styles/global.css');
  const regla = css.indexOf('.app-content[data-bottom-nav]');

  it('hay una regla para `.app-content[data-bottom-nav]` que reserva la altura de la barra y su margen', () => {
    expect(regla).toBeGreaterThan(-1);
    const cuerpo = css.slice(regla, css.indexOf('}', regla));
    expect(cuerpo).toContain('--le-nav-height');
    expect(cuerpo).toContain('--le-space-xs');
    expect(cuerpo).toContain('safe-area-inset-bottom');
  });

  it('va después de todas las demás reglas de `padding-bottom` de `.app-content`, o la pisarían', () => {
    // Pesa más (selector con atributo), pero el orden es la segunda red: así la guarda
    // también falla si alguien copia la regla vieja debajo de ella.
    const otras = [...css.matchAll(/\.app-content\s*\{[^}]*padding-bottom[^}]*\}/g)].map((m) => m.index ?? -1);
    expect(otras.length).toBeGreaterThan(0);
    for (const i of otras) expect(i).toBeLessThan(regla);
  });

  it('no queda una reserva de la barra limitada a un ancho (la de 480 px que el @supports pisaba)', () => {
    const enMedia = css.match(/@media \(max-width: 480px\)\s*\{[\s\S]*?\n\}/)?.[0] ?? '';
    expect(enMedia).not.toMatch(/\.app-content\s*\{[^}]*--le-nav-height/);
  });

  it('App.tsx marca <main> con la misma condición con la que pinta <BottomNav />', () => {
    const app = leer('App.tsx');
    expect(app).toMatch(/<main className="app-content" data-bottom-nav=\{IMMERSIVE_SCREENS\.has\(currentScreen\) \? undefined : ''\}>/);
    expect(app).toContain('{!IMMERSIVE_SCREENS.has(currentScreen) && <BottomNav />}');
  });
});

describe('la fila «Evaluar» de Rutas', () => {
  const global = leer('styles/global.css');
  const tracks = leer('pages/TracksScreen.module.css');
  // El margen lateral del body: `max(20px, env(safe-area-inset-left))`.
  const margenBody = Number(global.match(/padding-left:\s*max\((\d+)px,\s*env\(safe-area-inset-left\)\)/)?.[1]);
  const exams = tracks.slice(tracks.indexOf('.exams {'), tracks.indexOf('.exams::-webkit-scrollbar'));

  it('el margen del body se lee de global.css', () => {
    expect(margenBody).toBeGreaterThan(0);
  });

  it('el sangrado suma el relleno de .screen y el margen lateral del body, a cada lado', () => {
    for (const lado of ['left', 'right']) {
      expect(exams).toContain(`max(${margenBody}px, env(safe-area-inset-${lado}, 0px))`);
    }
    expect(exams).toContain('var(--le-space-md)');
  });

  it('los márgenes negativos y el relleno usan los mismos dos valores, para que las tarjetas queden en la columna', () => {
    for (const lado of ['start', 'end']) {
      expect(exams).toContain(`margin-inline-${lado}: calc(-1 * var(--exams-bleed-${lado}))`);
      expect(exams).toContain(`padding-inline-${lado}: var(--exams-bleed-${lado})`);
    }
    expect(exams).toContain('scroll-padding-inline-start: var(--exams-bleed-start)');
  });
});
