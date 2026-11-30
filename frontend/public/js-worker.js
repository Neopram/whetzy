// Dedicated JavaScript exercise worker.
//
// Its response carries a restrictive CSP (also defined in public/_headers and
// vite.config.ts): eval is allowed for exercises, but network connections,
// imported scripts and nested workers are not. Results travel over a transferred
// MessagePort so student code cannot forge a host result via self.postMessage.

self.onmessage = async function (event) {
  const resultPort = event.ports && event.ports[0];
  if (!resultPort) return;

  const logs = [];
  const log = (...args) => {
    logs.push(args.map((value) => {
      if (typeof value !== 'object' || value === null) return String(value);
      try {
        const json = JSON.stringify(value);
        return json === undefined ? String(value) : json;
      } catch {
        return '[unserializable object]';
      }
    }).join(' '));
  };
  const safeConsole = {
    log,
    error: log,
    warn: log,
    info: log,
    debug: log,
  };

  let error = null;
  try {
    const execute = new Function(
      'console',
      `return (async function () {\\n${String(event.data && event.data.code || '')}\\n}).call(undefined)`,
    );
    await execute(safeConsole);
  } catch (caught) {
    error = caught instanceof Error ? caught.message : String(caught);
  }

  resultPort.postMessage({
    output: logs.join('\\n'),
    error,
    timedOut: false,
  });
  resultPort.close();
};
