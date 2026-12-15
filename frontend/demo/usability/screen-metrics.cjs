// Measures each main screen at phone size: how much is on it, and whether its main action is visible without scrolling.
const { chromium } = require('playwright');
const OUT = process.argv[2] || '/tmp/ux/before';
const THEME = process.argv[3] || 'light';
const fs = require('fs'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, colorScheme: THEME });
  if (THEME === 'dark') await ctx.addInitScript(() => localStorage.setItem('eunoia-theme', 'dark'));
  const pg = await ctx.newPage();
  const errs = [];
  pg.on('pageerror', e => errs.push('uncaught ' + e.message));
  pg.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await pg.goto('http://localhost:8765/');
  await pg.click('text=Skip to the app');
  await pg.waitForTimeout(800);
  const screens = [['Home', null, /Continue|Explore programmes|View your programme|Begin/], ['Program', 'Program', /Continue|Begin|Start/], ['Companion', 'Companion', /message|mind/i],
    ['Journal', 'Journal', /Write an entry/], ['Progress', 'Progress', /programme/i]];
  const rows = [];
  for (const [name, tab, primary] of screens) {
    if (tab) { await pg.locator('nav[aria-label="Main mobile"] a', { hasText: tab }).click(); await pg.waitForTimeout(900); }
    await pg.evaluate(() => window.scrollTo(0, 0));
    await pg.screenshot({ path: `${OUT}/${name.toLowerCase()}-fold.png` });
    const m = await pg.evaluate((src) => {
      const re = new RegExp(src.s, src.f);
      const navH = document.querySelector('nav[aria-label="Main mobile"]')?.getBoundingClientRect().height ?? 0;
      const fold = innerHeight - navH;
      const main = document.querySelector('main') || document.body;
      const vis = (el) => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && r.top < fold && r.bottom > 0 && cs.visibility !== 'hidden'; };
      const inter = [...main.querySelectorAll('a,button,textarea,input,select,summary')].filter(vis);
      const bg = (el) => getComputedStyle(el).backgroundColor;
      const filled = inter.filter((el) => { const c = bg(el); return c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent' && el.getBoundingClientRect().height >= 40 && el.getBoundingClientRect().width >= 200; });
      const cards = [...main.querySelectorAll('section, figure, details')].filter(vis).filter(s => !s.parentElement.closest('section'));
      const primaryEl = inter.find((el) => re.test(el.innerText || el.getAttribute('placeholder') || el.getAttribute('aria-label') || ''));
      const words = (main.innerText || '').split(/\s+/).length;
      const foldWords = [...main.querySelectorAll('*')].filter(e => e.children.length === 0 && vis(e)).map(e => e.innerText || '').join(' ').split(/\s+/).filter(Boolean).length;
      return { screens: +(document.documentElement.scrollHeight / innerHeight).toFixed(1), tapTargetsAboveFold: inter.length, wideFilledButtonsAboveFold: filled.length,
        blocksAboveFold: cards.length, wordsAboveFold: foldWords, wordsTotal: words, primaryVisible: !!primaryEl, primaryText: primaryEl ? (primaryEl.innerText || primaryEl.getAttribute('placeholder') || '').slice(0, 40) : null };
    }, { s: primary.source, f: primary.flags });
    rows.push({ screen: name, ...m });
    await pg.screenshot({ path: `${OUT}/${name.toLowerCase()}-full.png`, fullPage: true });
  }
  fs.writeFileSync(`${OUT}/metrics.json`, JSON.stringify({ rows, errs }, null, 1));
  console.table(rows);
  console.log('errors', errs);
  await b.close();
})();
