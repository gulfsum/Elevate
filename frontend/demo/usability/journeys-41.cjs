// EUNOIA 4.1 journeys: first-run onboarding (K1), Arabic first run and tour (K2), reminders + widget (K3), at phone size
// (390x844), in English and Arabic. Automated interaction tests, not results from real participants.
// Usage: node demo/usability/journeys-41.cjs [outDir]   (preview served at http://localhost:8765, see README.md)
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2] || '/tmp/ux/journeys-41';
fs.mkdirSync(OUT, { recursive: true });
const AXE = fs.readFileSync(process.env.AXE_PATH || require.resolve('axe-core/axe.min.js'), 'utf8');
// English -> Arabic from the app's own dictionary, so the same journey drives both languages.
const AR = {};
for (const m of fs.readFileSync(__dirname + '/../../src/locales/ar.ts', 'utf8').matchAll(/^ {2}("(?:[^"\\]|\\.)*"): ("(?:[^"\\]|\\.)*"),?$/gm)) AR[JSON.parse(m[1])] = JSON.parse(m[2]);
const results = [], axeAll = [], errs = [];
// Latin words allowed on Arabic screens: the brand, instrument names, and names people typed.
const LATIN_OK = /^(EUNOIA|Elevate|Project|English|Twin|PHQ|GAD|PCL|RSES|Sara|Layla|AED|iPhone|Android|Spotify|Apple|Music|YouTube|WHO|AM|PM)$/i;

async function axe(pg, name, lang) {
  await pg.waitForTimeout(700);
  await pg.addScriptTag({ content: AXE });
  const r = await pg.evaluate(async () => {
    const res = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } });
    return res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, sample: v.nodes[0]?.target?.join(' '), summary: v.nodes[0]?.failureSummary?.slice(0, 160) }));
  });
  axeAll.push({ screen: name, lang, violations: r });
}
async function inFold(pg, re) {
  return pg.evaluate((s) => {
    const navH = [...document.querySelectorAll('nav')].map((n) => n.getBoundingClientRect()).filter((r) => r.height > 0 && r.bottom >= innerHeight - 2).map((r) => r.height)[0] ?? 0;
    const els = [...document.querySelectorAll('a,button,h1,h2,h3,p,section')].filter((e) => new RegExp(s, 'i').test((e.innerText || '').trim()));
    return els.some((e) => { const r = e.getBoundingClientRect(); return r.height > 0 && r.top >= 0 && r.bottom <= innerHeight - navH + 1; });
  }, re);
}
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

async function firstRun(lang) {
  const T = (s) => (lang === 'ar' ? AR[s] ?? s : s);
  const b = await chromium.launch(process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {});
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  if (lang === 'ar') await ctx.addInitScript(() => { if (!sessionStorage.getItem('seeded')) { localStorage.setItem('eunoia-lang', 'ar'); sessionStorage.setItem('seeded', '1'); } });
  const pg = await ctx.newPage();
  pg.on('pageerror', (e) => errs.push(`${lang} uncaught ${e.message}`));
  pg.on('console', (m) => m.type() === 'error' && !/Failed to load resource/.test(m.text()) && errs.push(`${lang} ${m.text()}`));
  pg.on('response', (r) => r.status() === 404 && errs.push(`${lang} 404 ${r.url()}`));
  const shot = (n) => pg.screenshot({ path: `${OUT}/${lang}-${n}.png` });
  const rec = (test, check, pass, detail = '') => results.push({ lang, test, check, pass, detail });
  const wait = (ms = 500) => pg.waitForTimeout(ms);
  const next = () => pg.locator('div.sticky button').last().click();
  const go = async (path) => { await pg.evaluate((h) => { const a = document.createElement('a'); a.href = h; document.body.appendChild(a); a.click(); a.remove(); }, path); await wait(800); };
  const tab = (l) => pg.locator('nav[aria-label] a:visible', { hasText: T(l) }).first().click();
  async function rtlChecks(screen) {
    if (lang !== 'ar') return;
    const r = await pg.evaluate(() => ({ dir: document.documentElement.dir, lang: document.documentElement.lang, over: document.documentElement.scrollWidth - innerWidth,
      text: document.body.innerText }));
    const latin = [...new Set((r.text.match(/[A-Za-z][A-Za-z'’]{2,}/g) || []).filter((w) => !LATIN_OK.test(w)))];
    rec('K2 Arabic', `${screen}: right to left, Arabic, no sideways scroll`, r.dir === 'rtl' && r.lang === 'ar' && r.over <= 0, `dir=${r.dir}, overflow ${r.over}px`);
    rec('K2 Arabic', `${screen}: no untranslated English`, latin.length === 0, latin.length ? latin.slice(0, 12).join(', ') : 'all Arabic');
  }

  await pg.goto('http://localhost:8765/'); await wait(700);
  await shot('landing'); await rtlChecks('Landing');
  await pg.click(`text=${T('Begin privately')}`); await wait(400);
  await pg.locator('input').first().fill(lang === 'ar' ? 'Layla' : 'Sara'); await pg.fill('input[type=email]', `new-${lang}@example.com`); await pg.fill('input[type=password]', 'Calm-Waters-2026');
  for (const cb of await pg.locator('input[type=checkbox]').all()) await cb.check();
  await shot('register'); await rtlChecks('Sign up');
  const t0 = Date.now();
  await pg.locator('button[type=submit]').click(); await wait(700);

  // Step 1: welcome, language, age, not-an-emergency
  const w = await pg.innerText('body');
  rec('K1 first run', 'Welcome says it takes about a minute and offers both languages', w.includes(T('about a minute')) && w.includes('English') && w.includes('العربية'));
  await shot('onb-1'); await axe(pg, 'Onboarding: welcome', lang); await rtlChecks('Onboarding: welcome');
  await pg.selectOption('#age', '25-34'); await pg.locator('input[type=checkbox]').check(); await next(); await wait();
  // Step 2: feeling (one tap)
  rec('K1 first run', 'Asks how they feel right now, with five one-tap choices', await pg.locator('[role=radiogroup] [role=radio]').count() === 5);
  await pg.locator('[role=radio]').nth(3).click(); await wait(300);   // "Not great"
  rec('K1 first run', 'A hard feeling gets a gentle note that points to help', (await pg.innerText('main, body')).includes(T("Thank you for saying so. We'll keep things gentle today. If you're not safe right now, tap “Get help” at the top.")));
  await shot('onb-2'); await axe(pg, 'Onboarding: feeling', lang); await rtlChecks('Onboarding: feeling');
  await next(); await wait();
  // Step 3: what would help (up to three)
  const chips = pg.locator('[aria-pressed]');
  for (const i of [0, 1, 4, 5]) await chips.nth(i).click({ trial: false }).catch(() => {});
  const chosen = await pg.locator('[aria-pressed=true]').count();
  rec('K1 first run', 'Up to three focus areas can be chosen (a fourth is disabled)', chosen === 3, `${chosen} chosen after tapping four`);
  await shot('onb-3'); await axe(pg, 'Onboarding: help with', lang); await rtlChecks('Onboarding: help with');
  await next(); await wait();
  // Step 4: time + reminder
  await pg.locator('[role=radiogroup]').nth(0).locator('[role=radio]').nth(0).click();   // 5 minutes
  await pg.locator('[role=radiogroup]').nth(1).locator('[role=radio]').nth(0).click();   // evening
  await shot('onb-4'); await axe(pg, 'Onboarding: time and reminder', lang); await rtlChecks('Onboarding: time and reminder');
  await next(); await wait(900);
  // Step 5: starting point
  const sp = await pg.innerText('body');
  rec('K1 first run', 'Starting point follows the feeling ("Start small today") and suggests a pathway', sp.includes(T('Start small today')) && (await pg.locator('[role=switch]').count()) === 1);
  rec('K1 first run', 'Reminder choice is confirmed in words with the time', sp.includes(lang === 'ar' ? '٨:٣٠' : '8:30') || sp.includes('8:30') || sp.includes('20:30'), '');
  await shot('onb-5'); await axe(pg, 'Onboarding: starting point', lang); await rtlChecks('Onboarding: starting point');
  await next(); await wait(1200);
  const secs = ((Date.now() - t0) / 1000).toFixed(1);
  rec('K1 first run', 'Five short screens, then Home (automated time, a person reads more slowly)', /dashboard/.test(pg.url()) || await pg.locator('[data-testid=home-line]').count() === 1, `${secs} s of automated taps, 9 taps`);

  // Home shaped by the answers
  rec('K1 Home shaped by onboarding', 'Home line meets the feeling', (await pg.innerText('[data-testid=home-line]')).trim() === T("Let's keep today gentle. Small is more than enough."));
  rec('K1 Home shaped by onboarding', 'A gentle card offers a pause and the companion (hard feeling)', await pg.locator('[data-testid=gentle-card]').count() === 1);
  const st = await pg.locator('[data-testid=starting-point]').innerText().catch(() => '');
  rec('K1 Home shaped by onboarding', '"Set up for you" shows focus, minutes and reminder, with Change', st.includes(T('Change')) && /5/.test(st) && /8:30|20:30/.test(st), st.replace(/\s+/g, ' ').slice(0, 140));
  rec('K1 Home shaped by onboarding', 'The suggested pathway started; the first session is one tap away', await inFold(pg, esc(T('Start'))) || await inFold(pg, esc(T('Continue'))), '');
  await shot('home'); await axe(pg, 'Home (after onboarding)', lang); await rtlChecks('Home (after onboarding)');
  await pg.mouse.wheel(0, 900); await wait(400); await shot('home-2'); await pg.mouse.wheel(0, -2000);

  // First session (short version offered because 5 minutes + not great), finish, back Home
  const start = pg.locator('main a').filter({ hasText: new RegExp(`^(${esc(T('Start'))}|${esc(T('Continue'))}|${esc(T('Start the shorter version'))})`) }).first();
  if (await start.count()) await start.click(); else await pg.locator('main a.bg-primary, main a[class*=bg-primary]').first().click();
  await wait(800);
  await shot('session-intro'); await axe(pg, 'Session intro', lang); await rtlChecks('Session intro');
  let steps = 0;
  for (let i = 0; i < 25; i++) {
    const txt = await pg.locator('main').innerText().catch(() => '');
    if (txt.includes(T('You made time for yourself today.')) || txt.includes(T('You made time for yourself today. Next time:'))) break;
    const ta = pg.locator('textarea'); if (await ta.count()) await ta.first().fill(lang === 'ar' ? 'لاحظت أنني كنت قاسيًا على نفسي، والنظرة الأعدل أن شيئًا واحدًا فقط لم ينجح.' : 'I noticed I was hard on myself. A fairer view is that one thing went wrong.');
    const radios = pg.locator('main [role=radio]'); if (await radios.count()) await radios.last().click();
    if (i === 1) { await shot('session-step'); await rtlChecks('Session step'); }
    await pg.locator('main button.bg-primary').last().click(); await wait(500); steps++;
  }
  const done = await pg.locator('main').innerText();
  rec('K1 first session', 'First session can be finished and ends gently', done.includes(T('You made time for yourself today.')) || done.includes(T('You made time for yourself today. Next time:')), `${steps} steps`);
  await shot('session-done'); await rtlChecks('Session complete');
  await pg.click(`text=${T('Back to Home')}`); await wait(800);
  rec('K1 first session', 'Back on Home, today shows as done', (await pg.innerText('main')).includes(T('Today’s session is complete.')) || (await pg.innerText('main')).includes(T('Today’s session is complete')), '');
  await shot('home-done');

  // Every tab once
  for (const l of ['Program', 'Companion', 'Journal', 'Progress']) {
    await tab(l); await wait(600);
    await shot(`tab-${l.toLowerCase()}`); await axe(pg, l, lang); await rtlChecks(l);
  }
  // More -> Reminders & widget (K3)
  await go('/more'); await shot('more'); await axe(pg, 'More', lang); await rtlChecks('More');
  rec('K3 reminders', '"Reminders & widget" is under More (not a new tab)', await pg.locator('main a', { hasText: T('Reminders & widget') }).count() === 1 && await pg.locator('nav[aria-label] a:visible').count() === 5);
  await pg.locator('main a', { hasText: T('Reminders & widget') }).click(); await wait(800);
  const rm = await pg.innerText('main');
  rec('K3 reminders', 'Evening check-in is on at the time chosen in onboarding', (await pg.getAttribute('#r-checkin', 'aria-checked')) === 'true' && (await pg.inputValue('#r-checkin-t').catch(() => '')) === '20:30');
  rec('K3 reminders', 'Page says reminders never mention feelings on the lock screen', rm.includes(T('Off unless you want them. Never about streaks, and they never say how you feel on your lock screen.')));
  await shot('reminders'); await axe(pg, 'Reminders & widget', lang); await rtlChecks('Reminders & widget');
  await pg.click('#r-weekend'); await wait(400);
  rec('K3 reminders', 'Quiet weekends can be switched on in one tap', (await pg.getAttribute('#r-weekend', 'aria-checked')) === 'true');
  await pg.locator('main button', { hasText: T('Show me what it looks like') }).click(); await wait(500);
  const banner = pg.locator('button[role=status]');
  rec('K3 reminders', 'Preview shows a soft check-in notification', await banner.count() === 1 && (await banner.innerText()).includes('EUNOIA'), (await banner.innerText().catch(() => '')).replace(/\s+/g, ' ').slice(0, 120));
  await shot('reminder-banner');
  await banner.click(); await wait(900);
  rec('K3 reminders', 'Tapping it opens Home with the check-in ready', await pg.locator('[role=radiogroup]').count() >= 1, '');
  await shot('reminder-tapped');
  await go('/reminders'); await pg.locator('text=' + T('Daily Thought widget')).scrollIntoViewIfNeeded(); await wait(400);
  const wd = await pg.innerText('main');
  rec('K3 widget', 'Widget preview shows today’s thought in small and medium sizes', (await pg.locator('[data-widget]').count()) >= 2 || wd.includes(T('A thought for today')), '');
  if (lang === 'ar') rec('K3 widget', 'Widget shows the Arabic Daily Thought', /[؀-ۿ]{3,}/.test(await pg.locator('[data-widget]').first().innerText().catch(() => '')), '');
  await shot('widget'); await axe(pg, 'Widget preview', lang);
  // Switch language from More (both directions work without reloading)
  await go('/more');
  const other = lang === 'ar' ? 'English' : 'العربية';
  await pg.locator('[role=radio]', { hasText: other }).first().click(); await wait(900);
  const dir = await pg.evaluate(() => document.documentElement.dir);
  rec('K2 language switch', `Switching to ${other} in More flips the whole app at once`, dir === (lang === 'ar' ? 'ltr' : 'rtl'), `dir=${dir}`);
  await shot('switched');
  await b.close();
}

(async () => {
  for (const l of ['en', 'ar']) await firstRun(l).catch((e) => errs.push(`${l} journey stopped: ${e.message.split('\n')[0]}`));
  fs.writeFileSync(`${OUT}/results.json`, JSON.stringify({ results, axe: axeAll, errs }, null, 1));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'} [${r.lang}] ${r.test}: ${r.check}${r.detail ? ` (${r.detail})` : ''}`);
  for (const a of axeAll) console.log(`axe ${a.lang} ${a.screen}: ${a.violations.length ? a.violations.map((v) => `${v.id}×${v.nodes} ${v.sample}`).join('; ') : 'no violations'}`);
  console.log('errors', errs);
})();
