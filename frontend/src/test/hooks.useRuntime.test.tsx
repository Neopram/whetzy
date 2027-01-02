/**
 * Tests for src/hooks/useRuntime.ts
 *
 * The underlying runtimes (usePyodide, useSqlRuntime) are mocked at the
 * module boundary: usePyodide drives a real Pyodide WebWorker (excluded
 * from coverage, see vitest.config.ts) and useSqlRuntime already has its
 * own dedicated worker-level tests. What useRuntime itself is responsible
 * for — routing status/runCode to the right underlying runtime, disabling
 * the inactive one, and dispatching js through the opaque-origin iframe's
 * private MessageChannel — is what these tests exercise. The iframe handshake
 * is simulated here; browser E2E tests validate the real sandbox boundary and
 * execution isolation.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook } from '@testing-library/react';
import { useRuntime, runtimeForQuestion } from '../hooks/useRuntime';

const pyodideMock = vi.fn();
const sqlRuntimeMock = vi.fn();

vi.mock('../hooks/usePyodide', () => ({
  usePyodide: (disabled: boolean) => pyodideMock(disabled),
}));
vi.mock('../hooks/useSqlRuntime', () => ({
  useSqlRuntime: (disabled: boolean) => sqlRuntimeMock(disabled),
}));

type SandboxResult = { output: string; error: string | null; timedOut: boolean };

function mockSandboxFrameResponse(response: SandboxResult, autoRespond = true) {
  const channels: Array<{
    port1: {
      onmessage: ((event: MessageEvent) => void) | null;
      onmessageerror: ((event: MessageEvent) => void) | null;
      start: () => void;
      close: () => void;
    };
    port2: { close: () => void };
  }> = [];

  class FakeMessageChannel {
    readonly port1 = {
      onmessage: null as ((event: MessageEvent) => void) | null,
      onmessageerror: null as ((event: MessageEvent) => void) | null,
      start: vi.fn(),
      close: vi.fn(),
    };
    readonly port2 = { close: vi.fn() };

    constructor() {
      channels.push(this);
    }
  }

  const previousMessageChannel = globalThis.MessageChannel;
  vi.stubGlobal('MessageChannel', FakeMessageChannel);

  const framePostMessage = vi.fn(
    (_message: unknown, _targetOrigin: string, _ports: unknown[]) => {
      if (autoRespond) {
        queueMicrotask(() => {
          channels.at(-1)?.port1.onmessage?.({ data: response } as MessageEvent);
        });
      }
    },
  );

  const originalCreateElement = document.createElement.bind(document);
  const createElementSpy = vi.spyOn(document, 'createElement').mockImplementation(
    ((tagName: string, options?: ElementCreationOptions) => {
      const element = originalCreateElement(tagName, options);
      if (tagName.toLowerCase() === 'iframe') {
        Object.defineProperty(element, 'contentWindow', {
          configurable: true,
          value: { postMessage: framePostMessage },
        });
      }
      return element;
    }) as typeof document.createElement,
  );

  const appendSpy = vi.spyOn(document.body, 'append').mockImplementation(
    (...nodes: (Node | string)[]) => {
      for (const node of nodes) {
        if (typeof node !== 'string' && (node as Element).tagName === 'IFRAME') {
          const frame = node as HTMLIFrameElement;
          queueMicrotask(() => frame.onload?.(new Event('load')));
        }
      }
    },
  );

  return {
    framePostMessage,
    respond(index: number, value: SandboxResult = response) {
      channels[index]?.port1.onmessage?.({ data: value } as MessageEvent);
    },
    restore() {
      createElementSpy.mockRestore();
      appendSpy.mockRestore();
      vi.stubGlobal('MessageChannel', previousMessageChannel);
    },
  };
}

describe('useRuntime', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    pyodideMock.mockReturnValue({
      status: 'ready',
      runCode: vi.fn().mockResolvedValue({ output: 'py-out', error: null, timedOut: false }),
    });
    sqlRuntimeMock.mockReturnValue({
      status: 'loading',
      runCode: vi.fn().mockResolvedValue({ output: 'sql-out', error: null, timedOut: false }),
    });
  });

  it('routes to the python runtime and disables sql', () => {
    const { result } = renderHook(() => useRuntime('python'));
    expect(result.current.status).toBe('ready');
    expect(pyodideMock).toHaveBeenCalledWith(false);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(true);
  });

  it('python runCode delegates to usePyodide.runCode', async () => {
    const { result } = renderHook(() => useRuntime('python'));
    await expect(result.current.runCode('print(1)')).resolves.toEqual({
      output: 'py-out',
      error: null,
      timedOut: false,
    });
  });

  it('routes to the sql runtime and disables python', () => {
    const { result } = renderHook(() => useRuntime('sql'));
    expect(result.current.status).toBe('loading');
    expect(pyodideMock).toHaveBeenCalledWith(true);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(false);
  });

  it('sql runCode delegates to useSqlRuntime.runCode', async () => {
    const { result } = renderHook(() => useRuntime('sql'));
    await expect(result.current.runCode('SELECT 1')).resolves.toEqual({
      output: 'sql-out',
      error: null,
      timedOut: false,
    });
  });

  it('js runtime is always reported ready and disables both real runtimes', () => {
    const { result } = renderHook(() => useRuntime('js'));
    expect(result.current.status).toBe('ready');
    expect(pyodideMock).toHaveBeenCalledWith(true);
    expect(sqlRuntimeMock).toHaveBeenCalledWith(true);
  });

  it('js runCode devuelve lo que el codigo imprime por console por el canal aislado', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const sandbox = mockSandboxFrameResponse({ output: '1', error: null, timedOut: false });
    try {
      await expect(result.current.runCode('console.log(1)')).resolves.toEqual({
        output: '1',
        error: null,
        timedOut: false,
      });
      expect(sandbox.framePostMessage).toHaveBeenCalledWith(
        { code: 'console.log(1)', timeoutMs: 5000 },
        '*',
        [expect.anything()],
      );
    } finally {
      sandbox.restore();
    }
  });

  it('limits concurrent JavaScript exercises and releases the slot after completion', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const sandbox = mockSandboxFrameResponse(
      { output: 'finished', error: null, timedOut: false },
      false,
    );
    try {
      const firstRun = result.current.runCode("console.log('first')");
      const blockedRun = await result.current.runCode("console.log('second')");
      expect(blockedRun).toEqual({
        output: '',
        error: 'A JavaScript exercise is already running. Wait for it to finish and try again.',
        timedOut: false,
      });

      await Promise.resolve();
      expect(sandbox.framePostMessage).toHaveBeenCalledTimes(1);
      sandbox.respond(0);
      await expect(firstRun).resolves.toEqual({
        output: 'finished',
        error: null,
        timedOut: false,
      });

      const nextRun = result.current.runCode("console.log('third')");
      await Promise.resolve();
      expect(sandbox.framePostMessage).toHaveBeenCalledTimes(2);
      sandbox.respond(1);
      await expect(nextRun).resolves.toEqual({
        output: 'finished',
        error: null,
        timedOut: false,
      });
    } finally {
      sandbox.restore();
    }
  });

  it('releases the concurrency slot when the host watchdog times out', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const sandbox = mockSandboxFrameResponse(
      { output: 'recovered', error: null, timedOut: false },
      false,
    );
    try {
      const stalledRun = result.current.runCode("while (true) {}", 100);
      await Promise.resolve();
      expect(sandbox.framePostMessage).toHaveBeenCalledTimes(1);

      // The host watchdog fires 3 seconds after the requested worker timeout.
      await new Promise((resolve) => setTimeout(resolve, 3150));
      await expect(stalledRun).resolves.toEqual({
        output: '',
        error: 'Isolated runtime watchdog did not respond',
        timedOut: true,
      });

      const recoveredRun = result.current.runCode("console.log('recovered')", 100);
      await Promise.resolve();
      expect(sandbox.framePostMessage).toHaveBeenCalledTimes(2);
      sandbox.respond(1);
      await expect(recoveredRun).resolves.toEqual({
        output: 'recovered',
        error: null,
        timedOut: false,
      });
    } finally {
      sandbox.restore();
    }
  });

  it('js runCode devuelve el mensaje de error sin lanzar por el canal aislado', async () => {
    const { result } = renderHook(() => useRuntime('js'));
    const sandbox = mockSandboxFrameResponse({ output: '', error: 'boom', timedOut: false });
    try {
      const res = await result.current.runCode('throw new Error("boom")');
      expect(res.error).toBe('boom');
      expect(res.timedOut).toBe(false);
    } finally {
      sandbox.restore();
    }
  });
});

describe('runtimeForQuestion', () => {
  it('maps sql_exec to the sql runtime', () => {
    expect(runtimeForQuestion('sql_exec')).toBe('sql');
  });

  it('maps js_exec to the js runtime', () => {
    expect(runtimeForQuestion('js_exec')).toBe('js');
  });

  it('defaults every other question type to python', () => {
    expect(runtimeForQuestion('fill_blank_exec')).toBe('python');
    expect(runtimeForQuestion('fix_bug')).toBe('python');
    expect(runtimeForQuestion('multiple_choice')).toBe('python');
  });

  it('defaults to python when the question type is undefined', () => {
    expect(runtimeForQuestion(undefined)).toBe('python');
  });
});
