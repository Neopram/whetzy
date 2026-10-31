// ADR-88 #4: convierte las láminas derivadas (docs/design/neon/derivadas/*.html) en PNG.
// Uso: node scripts/disenio/render_laminas.cjs [nombre.html …]   (sin argumentos, todas)
// Necesita Playwright con Chromium (en la sesión cloud ya está instalado).
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const DIR = path.join(__dirname, '..', '..', 'docs', 'design', 'neon', 'derivadas');
const pedidas = process.argv.slice(2);
const htmls = (pedidas.length ? pedidas : fs.readdirSync(DIR).filter((f) => f.endsWith('.html'))).map((f) => path.basename(f));

(async () => {
  const b = await chromium.launch();
  for (const f of htmls) {
    const p = await b.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    await p.goto('file://' + path.join(DIR, f), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    const out = path.join(DIR, f.replace(/\.html$/, '.png'));
    await p.screenshot({ path: out, fullPage: true });
    console.log(out);
    await p.close();
  }
  await b.close();
})();
