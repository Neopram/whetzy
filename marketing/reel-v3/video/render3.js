// Render del reel v3: Chromium pinta video/reel3b.html fotograma a fotograma (render(t))
// y ffmpeg lo codifica a H.264 1080×1920 a 30 fps con la pista video/audio3.wav.
// Uso: node video/render3.js salida.mp4   (la duración sale de video/tl3.json)
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');

(async () => {
  const out = path.resolve(process.argv[2] || path.join(__dirname, '..', 'entregados', 'whetzy-reel-certificacion.mp4'));
  const fps = 30;
  const dur = require(path.join(__dirname, 'tl3.json')).total;
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
    '-i', path.join(__dirname, 'audio3.wav'),
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-r', String(fps),
    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto('file://' + path.join(__dirname, 'reel3b.html'));
  await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => [...document.images].every((i) => i.complete && i.naturalWidth));
  // Si la escena 1 lleva un clip (video/clips/estudiante.mp4), cada fotograma espera a que el clip esté en su sitio.
  for (let f = 0; f < fps * dur; f++) {
    await p.evaluate((t) => window.render(t), f / fps);
    await p.evaluate(() => (window.clipReady ? window.clipReady() : true));
    const buf = await p.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
  await b.close();
  console.log(out);
})();
