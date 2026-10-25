/**
 * Los specs de `e2e/` son módulos ES (`"type": "module"`): ahí no existen las
 * variables de CommonJS del directorio y del fichero. 47.9 metió una en
 * `e2e/admin.spec.ts` para leer el fixture; Playwright no pudo cargar el fichero
 * («ReferenceError … is not defined in ES module scope»), y ni vitest ni tsc lo
 * vieron, porque los dos lo aceptan. La ruta sale de `import.meta.url`.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const E2E = join(__dirname, '..', '..', 'e2e');

describe('e2e en módulos ES', () => {
  it('ningún spec usa las variables de CommonJS del directorio o del fichero', () => {
    const cjs = new RegExp(['__', 'dirname|__', 'filename'].join(''));
    const offenders = readdirSync(E2E)
      .filter((n) => n.endsWith('.ts'))
      .filter((n) => cjs.test(readFileSync(join(E2E, n), 'utf8')));
    expect(offenders).toEqual([]);
  });
});
