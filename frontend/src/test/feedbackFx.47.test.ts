/**
 * 47.2 (ADR-72, PLAN_UI_AVANZADA §8): el bus gana tres momentos de nivel 2,
 * todos con un dato del servidor detrás (un canje hecho, una banda que subió,
 * un ascenso de liga aplicado), y `tap` pasa a usarse. `tap` es nivel 0: no
 * suena (presupuesto §6.0) y en web no vibra; solo en nativo da un impacto
 * ligero.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { _resetFeedbackFx, armFeedbackFx, emit, TIER, TIER_BUDGET } from '../lib/feedbackFx';
import { useAppStore } from '../stores/useAppStore';

let oscillators = 0;
class FakeParam { value = 0; setValueAtTime() { return this; } exponentialRampToValueAtTime() { return this; } }
class FakeNode {
  frequency = new FakeParam(); gain = new FakeParam(); type = ''; buffer: unknown = null;
  connect(n: unknown) { return n; } start() { /* */ } stop() { /* */ }
}
class FakeAudioContext {
  currentTime = 0; sampleRate = 8000; state = 'running'; destination = {};
  createOscillator() { oscillators++; return new FakeNode(); }
  createGain() { return new FakeNode(); }
  createBiquadFilter() { return new FakeNode(); }
  createBufferSource() { return new FakeNode(); }
  createBuffer(_c: number, len: number) { return { getChannelData: () => new Float32Array(len) }; }
  resume() { return Promise.resolve(); }
}
const vibrate = vi.fn(() => true);

beforeEach(() => {
  _resetFeedbackFx();
  oscillators = 0;
  vibrate.mockClear();
  vi.stubGlobal('AudioContext', FakeAudioContext);
  Object.defineProperty(navigator, 'vibrate', { value: vibrate, configurable: true, writable: true });
  useAppStore.setState({ soundEnabled: true, hapticEnabled: true });
  armFeedbackFx();
  window.dispatchEvent(new Event('pointerdown'));
});
afterEach(() => vi.unstubAllGlobals());

describe('feedbackFx — momentos de la serie 47', () => {
  it.each(['purchase', 'unlock', 'league_move'] as const)('%s es nivel 2, suena y vibra corto', (type) => {
    expect(TIER[type]).toBe(2);
    const r = emit({ type });
    expect(r).toEqual({ tier: 2, sounded: true, vibrated: true });
    expect(oscillators).toBeGreaterThanOrEqual(2);
    expect(oscillators).toBeLessThanOrEqual(4);
    expect(vibrate).toHaveBeenCalledWith([30]);
  });

  it('tap no suena ni vibra en web', () => {
    expect(TIER_BUDGET[TIER.tap].sound).toBe(false);
    expect(emit({ type: 'tap' })).toEqual({ tier: 0, sounded: false, vibrated: false });
    expect(oscillators).toBe(0);
    expect(vibrate).not.toHaveBeenCalled();
  });
});
