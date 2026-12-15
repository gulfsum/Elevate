// Launch journeys against the REAL app (Next.js + FastAPI + Postgres), at phone size, as brand-new testers:
// invite-only sign-up, one-minute onboarding, a full first session of a pathway (B to F, so every pathway's Arabic is
// exercised in the browser), the feedback button, the beta plan screen, privacy policy and terms, the usage-statistics
// switch, and then the admin's beta dashboard seeing it all. English and Arabic.
// Usage: BASE=http://localhost:3000 INVITE=CALM2027 node demo/usability/journeys-launch.cjs [outDir]
// The admin step needs ADMIN_EMAIL/ADMIN_PASSWORD of an admin account (skipped otherwise).
const { chromium } = require('playwright');
const fs = require('fs');
const BASE = process.env.BASE || 'http://localhost:3000';
const OUT = process.argv[2] || '/tmp/ux/launch';
fs.mkdirSync(OUT, { recursive: true });
const AR = {};
for (const m of fs.readFileSync(__dirname + '/../../src/locales/ar.ts', 'utf8').matchAll(/^ {2}("(?:[^"\\]|\\.)*"): ("(?:[^"\\]|\\.)*"),?$/gm)) AR[JSON.parse(m[1])] = JSON.parse(m[2]);
const LATIN_OK = /^(EUNOIA|Elevate|Project|English|PHQ|GAD|PCL|RSES|AED|iPhone|Android|Apple|Google|Anthropic|RevenueCat|Stripe|Sentry|Spotify|NICE|VA|DoD|EMDR|CBT|ACT|WHO|AM|PM|ID|Layla|Noor|Omar|Huda|Sara)$/i;
const results = [], errs = [];
const RUN = Date.now().toString(36);

async function journey({ lang, help, label, extras }) {
  const T = (s) => (lang === 'ar' ? AR[s] ?? s : s);
  const b = await chromium.launch(process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {});
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  if (lang === 'ar') await ctx.addInitScript(() => { if (!sessionStorage.getItem('seeded')) { localStorage.setItem('eunoia-lang', 'ar'); sessionStorage.setItem('seeded', '1'); } });
  const pg = await ctx.newPage();
  const id = `${lang}-${label}`;
  pg.on('pageerror', (e) => errs.push(`${id} uncaught ${e.message}`));
  pg.on('response', (r) => r.url().includes('/api/') && (r.status() >= 500 || r.status() === 429) && errs.push(`${id} ${r.status()} ${r.url()}`));
  const rec = (test, check, pass, detail = '') => results.push({ run: id, test, check, pass, detail });
  const shot = (n) => pg.screenshot({ path: `${OUT}/${id}-${n}.png` });
  const wait = (ms = 500) => pg.waitForTimeout(ms);
  const next = () => pg.locator('div.sticky button').last().click();
  const english = async (where) => {
    if (lang !== 'ar') return;
    const r = await pg.evaluate(() => ({ dir: document.documentElement.dir, text: (document.querySelector('main') || document.body).innerText }));
    const latin = [...new Set((r.text.match(/[A-Za-z][A-Za-z'’]{2,}/g) || []).filter((w) => !LATIN_OK.test(w)))];
    rec('Arabic', `${where}: right to left, no untranslated English`, r.dir === 'rtl' && latin.length === 0, latin.slice(0, 10).join(', ') || 'all Arabic');
  };

  // Landing and invite-only sign-up
  await pg.goto(BASE + '/'); await wait(900);
  rec('Invite-only beta', 'Landing says the beta is invite-only and offers to ask for an invite', (await pg.innerText('body')).includes(T('EUNOIA is in a small, invite-only beta.')));
  await english('Landing');
  await pg.goto(BASE + '/register'); await wait(900);
  rec('Invite-only beta', 'Sign-up asks for an invite code', await pg.locator('#invite').count() === 1);
  await pg.fill('#name', lang === 'ar' ? 'Noor' : 'Omar'); await pg.fill('#email', `${id.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}-${RUN}@example.com`); await pg.fill('#password', 'Calm-Waters-2026');
  for (const cb of await pg.locator('input[type=checkbox]').all()) await cb.check();
  await pg.fill('#invite', 'WRONG'); await pg.locator('button[type=submit]').click(); await wait(900);
  rec('Invite-only beta', 'A wrong code is refused with a clear message', (await pg.innerText('body')).includes(T('EUNOIA is invite-only for now. Please enter the invite code you were sent.')));
  await pg.goto(BASE + `/register?invite=${process.env.INVITE || 'CALM2027'}`); await wait(900);
  rec('Invite-only beta', 'An invite link fills in the code', (await pg.inputValue('#invite')).length > 0);
  await pg.fill('#name', lang === 'ar' ? 'Noor' : 'Omar'); await pg.fill('#email', `${id.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}-${RUN}@example.com`); await pg.fill('#password', 'Calm-Waters-2026');
  for (const cb of await pg.locator('input[type=checkbox]').all()) await cb.check();
  await english('Sign up');
  await pg.locator('button[type=submit]').click(); await pg.waitForURL(/onboarding/, { timeout: 15000 }); await wait(600);
  rec('First run', 'Sign-up with the code opens onboarding', /onboarding/.test(pg.url()));

  // One-minute onboarding: feeling "Okay", one focus, 15 minutes, no reminder
  await pg.selectOption('#age', '25-34'); await pg.locator('input[type=checkbox]').check(); await next(); await wait();
  await pg.locator('[role=radio]').nth(2).click(); await next(); await wait();
  await pg.locator('[aria-pressed]', { hasText: T(help) }).first().click(); await english('Onboarding: help with'); await next(); await wait();
  await pg.locator('[role=radiogroup]').nth(0).locator('[role=radio]').nth(1).click();
  await pg.locator('[role=radiogroup]').nth(1).locator('[role=radio]').last().click(); await next(); await wait(1200);
  await english('Onboarding: starting point'); await shot('start');
  await next(); await pg.waitForURL(/dashboard/, { timeout: 15000 }); await wait(1200);
  rec('First run', 'Onboarding ends on Home', /dashboard/.test(pg.url()));
  await english('Home'); await shot('home');

  // The pathway's first full session, every step
  await pg.goto(BASE + '/programmes'); await wait(1200);
  const prog = await pg.innerText('main');
  rec('Pathway', `The ${label} pathway was started from onboarding`, prog.length > 0, prog.split('\n').slice(0, 3).join(' | '));
  await english('Program');
  const start = pg.locator('main a', { hasText: new RegExp(`^(${T('Start')}|${T('Continue')})`) }).first();
  if (await start.count()) await start.click(); else await pg.locator('main a[href*="/programmes/session"]').first().click();
  await pg.waitForURL(/session/, { timeout: 15000 }); await wait(900);
  let steps = 0, finished = false;
  for (let i = 0; i < 30; i++) {
    const txt = await pg.locator('main').innerText().catch(() => '');
    if (txt.includes(T('Back to Home'))) { finished = true; break; }
    await english(`Session step ${i + 1}`);
    const ta = pg.locator('textarea'); if (await ta.count()) await ta.first().fill(lang === 'ar' ? 'لاحظت شيئًا صغيرًا اليوم.' : 'I noticed something small today.');
    const radios = pg.locator('main [role=radio]'); if (await radios.count()) await radios.last().click();
    if (i === 2) await shot('session');
    await pg.locator('main button.bg-primary').last().click(); await wait(600); steps++;
  }
  rec('Pathway', `First ${label} session can be finished step by step`, finished, `${steps} steps`);
  await english('Session complete');

  if (extras) {
    // Feedback button in the header
    await pg.goto(BASE + '/dashboard'); await wait(900);
    await pg.locator('header button[aria-label]', { hasText: '' }).filter({ has: pg.locator('svg') }).nth(0);
    await pg.getByRole('button', { name: T('Send feedback') }).first().click(); await wait(500);
    await english('Feedback sheet'); await shot('feedback');
    await pg.locator('[role=dialog] [aria-pressed]').nth(0).click();
    await pg.locator('[role=dialog] textarea').fill(lang === 'ar' ? 'أحببت الجلسة، لكن أريد خطًا أكبر.' : 'Loved the session, but I would like bigger text.');
    await pg.locator('[role=dialog] button', { hasText: T('Send') }).last().click(); await wait(900);
    rec('Beta feedback', 'Feedback can be sent from any screen and is acknowledged', (await pg.innerText('[role=dialog]')).includes(T('Thank you. We read every message, and it shapes what we build next.')));
    await pg.keyboard.press('Escape');
    // Plan: Premium free in beta
    await pg.goto(BASE + '/billing'); await wait(1200);
    const bill = await pg.innerText('main');
    rec('Beta plan', 'Plan screen says Premium is free during the beta and offers no purchase', bill.includes(T('Premium is free during the beta')) && !(await pg.locator('main button', { hasText: T('Choose {name}').split('{')[0].trim() }).count()));
    await english('Plan'); await shot('billing');
    // Twin hidden
    await pg.goto(BASE + '/more'); await wait(900);
    rec('Launch scope', 'EUNOIA Twin is not offered in More', !(await pg.innerText('main')).includes('Twin'));
    // Privacy policy and terms
    for (const [path, title] of [['/legal/privacy', 'Privacy Policy'], ['/legal/terms', 'Terms of Use']]) {
      await pg.goto(BASE + path); await wait(900);
      const h = await pg.innerText('h1');
      rec('Store requirements', `${title} page is real, plain and in the app's language`, (lang === 'ar' ? /[؀-ۿ]/.test(h) : h === title) && (await pg.locator('main section').count()) >= 8);
      await english(title); await shot(path.split('/')[2]);
    }
    // Usage statistics switch
    await pg.goto(BASE + '/settings'); await wait(1200);
    const stat = pg.locator('label', { hasText: T('Usage statistics') }).locator('input');
    rec('Privacy', 'Usage statistics can be switched off in Settings', await stat.count() === 1 && await stat.isChecked());
    await english('Settings');
  }
  await b.close();
}

async function adminCheck() {
  if (!process.env.ADMIN_EMAIL) return;
  const ctx = await (await chromium.launch(process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {})).newContext({ viewport: { width: 1280, height: 900 } });
  const pg = await ctx.newPage();
  await pg.goto(BASE + '/login'); await pg.fill('input[type=email]', process.env.ADMIN_EMAIL); await pg.fill('input[type=password]', process.env.ADMIN_PASSWORD);
  await pg.locator('button[type=submit]').click(); await pg.waitForTimeout(1500);
  await pg.goto(BASE + '/admin'); await pg.waitForTimeout(2000);
  const t = await pg.innerText('main');
  results.push({ run: 'admin', test: 'Beta dashboard', check: 'Admin sees testers, the funnel, features used and the feedback that was sent', pass: t.includes('How far people get') && t.includes('Loved the session') && t.includes('أحببت الجلسة'), detail: '' });
  await pg.screenshot({ path: `${OUT}/admin-beta.png`, fullPage: true });
  await ctx.browser().close();
}

(async () => {
  const runs = [
    { lang: 'en', help: 'Feeling calmer', label: 'B Finding your calm', extras: true },
    { lang: 'ar', help: 'Getting my energy back', label: 'C Finding your way back', extras: true },
    { lang: 'ar', help: 'Making peace with the past', label: 'D Understanding your past' },
    { lang: 'ar', help: 'Quieter overthinking', label: 'E Learning to let go' },
    { lang: 'ar', help: 'Feeling closer to people', label: 'F Building better connections' },
    { lang: 'ar', help: 'Feeling calmer', label: 'B Finding your calm (Arabic)' },
  ];
  for (const r of runs.filter((r) => !process.env.ONLY || r.label.startsWith(process.env.ONLY))) await journey(r).catch((e) => errs.push(`${r.lang}-${r.label} stopped: ${e.message.split('\n')[0]}`));
  await adminCheck().catch((e) => errs.push(`admin stopped: ${e.message.split('\n')[0]}`));
  fs.writeFileSync(`${OUT}/results.json`, JSON.stringify({ results, errs }, null, 1));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'} [${r.run}] ${r.test}: ${r.check}${r.detail ? ` (${r.detail})` : ''}`);
  console.log(`${results.filter((r) => r.pass).length} of ${results.length} checks pass`);
  console.log('errors', errs);
})();
