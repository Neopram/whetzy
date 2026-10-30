const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.goto('file://' + __dirname + '/reel3b.html');
  await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => [...document.images].every(i => i.complete && i.naturalWidth));
  for (const t of process.argv.slice(2).map(Number)) { await p.evaluate((t) => window.render(t), t); await p.screenshot({ path: `${__dirname}/p3-${t}.jpg`, type: 'jpeg', quality: 80 }); }
  await b.close();
})();
