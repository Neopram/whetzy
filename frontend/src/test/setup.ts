import '@testing-library/jest-dom';
import { configure } from '@testing-library/react';

// `findBy*`/`waitFor` esperan 1 s por defecto. Con la máquina cargada (vitest
// corre ficheros en paralelo; 4 núcleos) el primer render de un fichero, que
// paga la importación en frío, tarda más: `homeScreen.lever46` salió rojo 2 de
// 2 con la CPU saturada (1,4 y 1,7 s) y verde solo. Un test que falla al azar
// no puede ser una puerta (CLAUDE.md), así que el plazo sube a 5 s: lo que de
// verdad no aparece sigue fallando, solo que tarda 5 s en decirlo.
configure({ asyncUtilTimeout: 5000 });

// Polyfill localStorage for jsdom
const store: Record<string, string> = {};
const localStorageMock = {
  getItem: (key: string) => store[key] ?? null,
  setItem: (key: string, value: string) => { store[key] = value; },
  removeItem: (key: string) => { delete store[key]; },
  clear: () => { Object.keys(store).forEach(k => delete store[k]); },
  get length() { return Object.keys(store).length; },
  key: (i: number) => Object.keys(store)[i] ?? null,
};
Object.defineProperty(globalThis, 'localStorage', { value: localStorageMock });

// jsdom trae ni Worker ni MessageChannel; este doble mantiene el contrato de
// runJs y usa el puerto transferido para devolver el resultado. Ejecuta en el
// mismo hilo y **NO prueba aislamiento ni CSP**: eso se verifica en E2E real.

// jsdom does not expose MessageChannel in every supported Node/jsdom pairing.
// This paired-port double is sufficient for the FakeWorker below; browser E2E
// uses the real browser MessageChannel and transfer semantics.
if (typeof globalThis.MessageChannel === 'undefined') {
  class FakeMessagePort {
    onmessage: ((event: MessageEvent) => void) | null = null;
    onmessageerror: ((event: MessageEvent) => void) | null = null;
    peer: FakeMessagePort | null = null;
    closed = false;

    postMessage(data: unknown): void {
      if (this.closed || !this.peer || this.peer.closed) return;
      const receiver = this.peer;
      queueMicrotask(() => {
        if (!receiver.closed) receiver.onmessage?.({ data } as MessageEvent);
      });
    }

    start(): void {}
    close(): void { this.closed = true; }
  }

  class FakeMessageChannel {
    readonly port1 = new FakeMessagePort() as unknown as MessagePort;
    readonly port2 = new FakeMessagePort() as unknown as MessagePort;

    constructor() {
      (this.port1 as unknown as FakeMessagePort).peer = this.port2 as unknown as FakeMessagePort;
      (this.port2 as unknown as FakeMessagePort).peer = this.port1 as unknown as FakeMessagePort;
    }
  }

  Object.defineProperty(globalThis, 'MessageChannel', {
    value: FakeMessageChannel,
    writable: true,
    configurable: true,
  });
}

class FakeWorker {
  onmessage: ((e: { data: unknown }) => void) | null = null;
  onerror: ((e: { message?: string }) => void) | null = null;
  terminated = false;

  postMessage(data: { code: string }, transfer?: Transferable[]): void {
    const resultPort = transfer?.[0] as MessagePort | undefined;
    const logs: string[] = [];
    const log = (...args: unknown[]) => {
      logs.push(args.map(x => (typeof x === 'object' && x !== null ? JSON.stringify(x) : String(x))).join(' '));
    };
    const console_ = { log, error: log, warn: log, info: log, debug: log };
    void (async () => {
      let error: string | null = null;
      try {
        const execute = new Function(
          'console',
          `return (async function() {\n${data.code}\n}).call(undefined)`,
        );
        await execute(console_);
      } catch (err) {
        error = err instanceof Error ? err.message : String(err);
      }
      queueMicrotask(() => {
        if (this.terminated) return;
        resultPort?.postMessage({ output: logs.join('\n'), error, timedOut: false });
      });
    })();
  }

  terminate(): void {
    this.terminated = true;
  }
}

// `configurable: true` es obligatorio: hooks.useSqlRuntime.test.tsx sustituye
// este doble por el suyo con `vi.stubGlobal('Worker', ...)`, y stubGlobal usa
// defineProperty — con la propiedad no configurable, sus 14 tests se caen.
Object.defineProperty(globalThis, 'Worker', {
  value: FakeWorker,
  writable: true,
  configurable: true,
});

// Siempre, no solo si falta: jsdom 30 trae su propio createObjectURL y revienta
// (`reading '_buffer'`) con el Blob que construye useRuntime. El FakeWorker no
// lee la URL, así que el doble basta.
URL.createObjectURL = () => 'blob:fake';
URL.revokeObjectURL = () => undefined;
