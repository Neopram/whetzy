/**
 * 47.2 (ADR-72 #3): el dial de efectos 0–4. Es intensidad visual: no toca el
 * sonido ni la vibración, que siguen con sus interruptores. Por defecto 3; con
 * «reducir movimiento» del sistema nunca pasa de 1. Se guarda con el resto de
 * preferencias (versión 3 del store) y se refleja en `<html data-fx>` para que
 * el CSS apague lo marcado con `data-fx`.
 */
import { afterEach, describe, expect, it } from 'vitest';
import { applyFxLevel, effectiveFxLevel } from '../lib/fxLevel';
import { useAppStore } from '../stores/useAppStore';

afterEach(() => {
  useAppStore.setState({ fxLevel: 3 });
  delete document.documentElement.dataset.fx;
});

describe('fxLevel', () => {
  it('por defecto 3', () => {
    expect(useAppStore.getState().fxLevel).toBe(3);
  });

  it('se cambia con setFxLevel y se queda entre 0 y 4', () => {
    const { setFxLevel } = useAppStore.getState();
    setFxLevel(0);
    expect(useAppStore.getState().fxLevel).toBe(0);
    setFxLevel(9 as never);
    expect(useAppStore.getState().fxLevel).toBe(4);
    setFxLevel(-2 as never);
    expect(useAppStore.getState().fxLevel).toBe(0);
  });

  it('no toca el sonido ni la vibración', () => {
    useAppStore.setState({ soundEnabled: true, hapticEnabled: true });
    useAppStore.getState().setFxLevel(0);
    const s = useAppStore.getState();
    expect([s.soundEnabled, s.hapticEnabled]).toEqual([true, true]);
  });

  it('con movimiento reducido, como mucho 1', () => {
    expect(effectiveFxLevel(4, true)).toBe(1);
    expect(effectiveFxLevel(0, true)).toBe(0);
    expect(effectiveFxLevel(3, false)).toBe(3);
  });

  it('applyFxLevel lo deja en <html data-fx>', () => {
    applyFxLevel(2);
    expect(document.documentElement.dataset.fx).toBe('2');
  });

  it('se guarda con las preferencias y una versión 2 migra a 3', async () => {
    const persist = (useAppStore as unknown as { persist: { getOptions: () => {
      version: number;
      partialize: (s: unknown) => Record<string, unknown>;
      migrate: (s: unknown, v: number) => Record<string, unknown>;
    } } }).persist.getOptions();
    expect(persist.version).toBe(3);
    expect(persist.partialize(useAppStore.getState())).toHaveProperty('fxLevel', 3);
    expect(persist.migrate({ soundEnabled: true, soundChosen: true }, 2)).toMatchObject({ fxLevel: 3, soundEnabled: true });
  });
});
