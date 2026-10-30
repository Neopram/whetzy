// Render del reel v4: Chromium pinta video/reel4b.html fotograma a fotograma y ffmpeg lo
// codifica a H.264 1080×1920 a 30 fps con su pista de audio.
// Uso: node video/render4.js salida.mp4 [render|renderCut] [duración_s] [audio.wav] [--desde N --hasta M]
//   40 s: node video/render4.js entregados/whetzy-reel-v4-40s.mp4 render 40 video/audio4.wav
//   15 s: node video/render4.js entregados/whetzy-reel-v4-15s.mp4 renderCut 15 video/audio4_corte.wav
//   Prueba: node video/render4.js /ruta/carpeta png - - --t 1.5,4.5  (PNG sueltos, sin vídeo)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

(async () => {
  const [outArg, fn = 'render', durArg, audioArg] = process.argv.slice(2);
  const fps = 30;
  const tl = require(path.join(__dirname, 'tl4.json'));
  const iT = process.argv.indexOf('--t');
  const b = await chromium.launch({ args: ['--allow-file-access-from-files'] }); // la máscara CSS de Valeria lee un PNG local
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', (e) => console.log('ERR', e.message));
  p.on('console', (m) => { if (m.type() === 'error') console.log('CONSOLE', m.text()); });
  await p.goto('file://' + path.join(__dirname, 'reel4b.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => [...document.images].every((i) => !i.src || (i.complete && i.naturalWidth)));
  const pinta = async (t) => {
    await p.evaluate(([f, x]) => window[f](x), [fn, t]);
    await p.evaluate(() => (window.clipReady ? window.clipReady() : true));
  };
  if (iT > 0) { // fotogramas de prueba
    fs.mkdirSync(outArg, { recursive: true });
    for (const t of process.argv[iT + 1].split(',').map(Number)) {
      await pinta(t);
      const f = path.join(outArg, `${fn}-${t.toFixed(2)}.png`);
      await p.screenshot({ path: f });
      console.log(f);
    }
    await b.close();
    return;
  }
  const out = path.resolve(outArg);
  const dur = Number(durArg || tl.total);
  const audio = path.resolve(audioArg || path.join(__dirname, 'audio4.wav'));
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-i', audio,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(fps),
    '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let f = 0; f < Math.round(fps * dur); f++) {
    await pinta(f / fps);
    const buf = await p.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await b.close();
  console.log(out);
})();
