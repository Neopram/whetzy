const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + __dirname + '/reel.html');
  await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth));
  const ts = process.argv.slice(2).map(Number);
  for (const t of ts) { await p.evaluate((t) => window.render(t), t); await p.screenshot({ path: `${__dirname}/prev-${t}.jpg`, type: 'jpeg', quality: 80 }); }
  await b.close();
})();
