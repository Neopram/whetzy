/**
 * 47.5 (verificador §7, ronda 2): el dial de efectos promete «0 apaga el
 * movimiento» (producto.json, settings.fxNote), pero el hundido de 90 ms de los
 * botones y de todo lo que compone `pressable` no lleva `data-fx`, así que con
 * 0 seguía animándose. Con 0 el hundido es instantáneo: el estado se ve, no se
 * anima. La regla tiene más especificidad que la `transition` propia de cada
 * hoja (`.option` del Duelo, del Quiz…), así que gana aunque la redefinan.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const src = (p: string) => readFileSync(join(__dirname, '..', p), 'utf8');

describe('efectos 0: lo que se pulsa se hunde sin animarse', () => {
  it.each([
    ['components/common/Pressable.module.css', 'pressable'],
    ['components/common/Button.module.css', 'btn'],
  ])('%s', (file, cls) => {
    expect(src(file)).toMatch(new RegExp(`:global\\(:root\\[data-fx="0"\\]\\) \\.${cls} \\{\\s*transition: none;`));
  });

  // 53.4: el onboarding pasa a las baldosas de QuestionCard, que encogen al pulsarlas.
  it('las baldosas del patrón A (QuestionCard) tampoco se animan', () => {
    expect(src('components/common/QuestionCard.module.css')).toMatch(/:global\(:root\[data-fx="0"\]\) \.tile \{\s*transition: none;/);
  });
});
