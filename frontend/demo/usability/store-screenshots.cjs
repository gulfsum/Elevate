// Store screenshots from the clickable preview (sample data for a person in week 2 of a pathway).
// Usage: serve demo/dist at http://localhost:8765, then: node demo/usability/store-screenshots.cjs [outDir]
// iPhone 6.9" (1290x2796) and Android phone (1080x2160), English and Arabic. The preview banner is hidden.
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2] || __dirname + '/../../../docs/store';
const SCREENS = [['home', '/dashboard'], ['program', '/programmes'], ['session', '/programmes'], ['moment', '/moment'],
  ['journal', '/journal'], ['progress', '/progress']];
const DEVICES = [['iphone', { width: 430, height: 932 }], ['android', { width: 360, height: 720 }]];
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {});
  for (const lang of ['en', 'ar']) for (const [dev, viewport] of DEVICES) {
    const ctx = await b.newContext({ viewport, deviceScaleFactor: 3 });
    await ctx.addInitScript((l) => localStorage.setItem('eunoia-lang', l), lang);
    const pg = await ctx.newPage();
    await pg.goto(process.env.BASE || 'http://localhost:8765/'); await pg.waitForTimeout(800);
    await pg.evaluate(() => [...document.querySelectorAll('button')].find((x) => x.closest('.bg-ink') && x.textContent.trim())?.click());
    await pg.waitForTimeout(1200);
    for (const [name, path] of SCREENS) {
      await pg.evaluate((h) => { const a = document.createElement('a'); a.href = h; document.body.appendChild(a); a.click(); a.remove(); }, path);
      await pg.waitForTimeout(1300);
      if (name === 'session') { await pg.locator('main a[href*="/programmes/session"]').first().click(); await pg.waitForTimeout(1300); }
      await pg.addStyleTag({ content: '.bg-ink.text-ivory.text-xs{display:none!important}' });
      await pg.evaluate(() => window.scrollTo(0, 0)); await pg.waitForTimeout(200);
      await pg.screenshot({ path: `${OUT}/${dev}-${lang}-${SCREENS.findIndex((s) => s[0] === name) + 1}-${name}.png` });
    }
    await ctx.close();
  }
  await b.close();
  console.log('saved to', OUT);
})();
