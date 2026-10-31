/**
 * Auditoría de UI del 31-10 (medido en un navegador a 390, 768 y 1280 px):
 *
 * La barra inferior es fija y se ve a todos los anchos, pero `.app-content` solo
 *    reservaba su hueco hasta 480 px, y el bloque `@supports` de global.css (mismo
 *    selector, más abajo) lo pisaba con 16 px: el final de Hoy y de Perfil quedaba
 *    bajo la barra. Ahora App.tsx marca `<main data-bottom-nav>` cuando pinta la barra
 *    (no en las pantallas inmersivas) y la última regla del fichero reserva su altura.
 *
 * Es una guarda sobre el código fuente: una regla cuyo orden importa solo se rompe de
 * verdad si algo la vigila. (La fila «Evaluar» de Rutas, que la auditoría también
 * señalaba, la reemplaza #384 con una fila compacta: no se arregla aquí.)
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
