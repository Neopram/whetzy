// Unified runtime abstraction over Python (Pyodide), SQL (sql.js), and JS.
//
// Both usePyodide and useSqlRuntime are always called unconditionally (React
// hook rules). Each accepts a `disabled` flag so only the active runtime
// actually creates its worker. Passing the runtime type to this hook routes
// the returned { status, runCode } to the correct underlying runtime.
//
// Supported runtimes:
//   'python' — Pyodide WASM, used for fill_blank_exec and fix_bug questions
//   'sql'    — sql.js WASM (SQLite), used for sql_exec questions
//   'js'     — same-origin Web Worker: console captured and timeout via terminate;
//              worker-specific CSP blocks network, imported scripts and child workers

import { usePyodide } from './usePyodide';
import { useSqlRuntime } from './useSqlRuntime';
import type { RunResult } from './usePyodide';

export type RuntimeType = 'python' | 'sql' | 'js';

// The JS runtime is a same-origin dedicated Worker with a response CSP that
// blocks network access, imported scripts and nested workers. The result uses
// a transferred MessagePort so learner code cannot forge a host result via
// self.postMessage().
function runJs(code: string, timeoutMs = 5000): Promise<RunResult> {
  return new Promise<RunResult>((resolve) => {
    const worker = new Worker('/js-worker.js');
    const channel = new MessageChannel();
    let settled = false;
    const settle = (result: RunResult) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      worker.terminate();
      channel.port1.close();
      channel.port2.close();
      resolve(result);
    };
    const timer = setTimeout(() => {
      settle({ output: '', error: null, timedOut: true });
    }, timeoutMs);
    channel.port1.onmessage = (event: MessageEvent<RunResult>) => settle(event.data);
    channel.port1.onmessageerror = () =>
      settle({ output: '', error: 'Worker result could not be decoded', timedOut: false });
    worker.onerror = (event) =>
      settle({ output: '', error: event.message || 'Worker error', timedOut: false });
    channel.port1.start();
    worker.postMessage({ code }, [channel.port2]);
  });
}

export function useRuntime(type: RuntimeType) {
  const python = usePyodide(type !== 'python');
  const sql = useSqlRuntime(type !== 'sql');

  if (type === 'sql') return { status: sql.status, runCode: sql.runCode };
  if (type === 'js') {
    return {
      status: 'ready' as const,
      runCode: runJs,
    };
  }
  return { status: python.status, runCode: python.runCode };
}

/** Derive the runtime type from a question type string. */
export function runtimeForQuestion(questionType?: string): RuntimeType {
  if (questionType === 'sql_exec') return 'sql';
  if (questionType === 'js_exec') return 'js';
  return 'python';
}
