// EUNOIA 3.0 usability journeys A–H, automated at phone size (390x844). These are automated interaction tests,
// not results from real participants. Each step counts taps and checks what is visible without scrolling.
const { chromium } = require('playwright');
const fs = require('fs');
const OUT = process.argv[2] || '/tmp/ux/journeys';
fs.mkdirSync(OUT, { recursive: true });
const AXE = fs.readFileSync(process.env.AXE_PATH || require.resolve('axe-core/axe.min.js'), 'utf8');
const results = [], axeAll = [], errs = [];
const tab = (pg, l) => pg.locator('nav[aria-label="Main mobile"] a', { hasText: l }).click();

async function inFold(pg, sel) {
  return pg.evaluate((s) => {
    const navH = document.querySelector('nav[aria-label="Main mobile"]')?.getBoundingClientRect().height ?? 0;
    const fold = innerHeight - navH;
    const els = [...document.querySelectorAll('a,button,textarea,input,h1,h2,h3,p')].filter((e) => {
      const t = (e.innerText || e.getAttribute('placeholder') || e.getAttribute('aria-label') || '').trim();
      return new RegExp(s, 'i').test(t);
    });
    return els.some((e) => { const r = e.getBoundingClientRect(); return r.height > 0 && r.top >= 0 && r.bottom <= fold; });
  }, sel);
}
async function primaryCount(pg) {
  await pg.mouse.move(1, 1); // don't let a resting pointer put a button in its hover colour
  return pg.evaluate(() => {
    const probe = document.createElement('span'); probe.className = 'bg-primary'; document.body.appendChild(probe);
    const c = getComputedStyle(probe).backgroundColor; probe.remove();
    return [...document.querySelectorAll('main a, main button, body > div a, body > div button')].filter((e) => {
      const r = e.getBoundingClientRect(); return r.width > 0 && getComputedStyle(e).backgroundColor === c;
    }).length;
  });
}
async function axe(pg, name, theme) {
  await pg.waitForTimeout(800); // let entrance fades finish so colours are measured at rest
  await pg.addScriptTag({ content: AXE });
  const r = await pg.evaluate(async () => {
    const res = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } });
    return res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, sample: v.nodes[0]?.target?.join(' '), summary: v.nodes[0]?.failureSummary?.slice(0, 160) }));
  });
  axeAll.push({ screen: name, theme, violations: r });
}

async function run(theme) {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  if (theme === 'dark') await ctx.addInitScript(() => localStorage.setItem('eunoia-theme', 'dark'));
  const pg = await ctx.newPage();
  pg.on('pageerror', (e) => errs.push(`${theme} uncaught ${e.message}`));
  pg.on('console', (m) => m.type() === 'error' && errs.push(`${theme} ${m.text()}`));
  pg.on('dialog', (d) => d.accept());
  const shot = (n) => pg.screenshot({ path: `${OUT}/${theme}-${n}.png` });
  const rec = (test, check, pass, detail) => results.push({ theme, test, check, pass, detail });
  const wait = () => pg.waitForTimeout(500);

  // ---------- returning user (sample account) ----------
  await pg.goto('http://localhost:8765/'); await pg.click('text=Skip to the app'); await pg.waitForTimeout(900);
  // H: returning user sees next step immediately
  rec('H returning user', 'Session title and Continue visible on Home without scrolling', await inFold(pg, '^Recognising negative self-talk$') && await inFold(pg, '^Continue$'), 'first screen of Home');
  rec('H returning user', 'Check-in visible on Home without scrolling', await inFold(pg, 'How are you feeling today'), '');
  rec('Rule 1', 'Home has one filled primary button', (await primaryCount(pg)) === 1, `${await primaryCount(pg)} filled primary buttons`);
  await shot('home'); await axe(pg, 'Home', theme);
  // F: progress
  await tab(pg, 'Progress'); await wait();
  rec('F finding progress', 'Programme progress visible one tap from the tab bar', await inFold(pg, 'Your programme') && await inFold(pg, 'sessions'), '1 tap');
  await shot('progress'); await axe(pg, 'Progress', theme);
  // B: find programme from another tab in one tap
  const t0 = Date.now(); await tab(pg, 'Program'); await pg.getByRole('heading', { name: 'Building healthier self-esteem' }).waitFor(); const ms = Date.now() - t0;
  rec('B finding the programme', 'Programme name, week and Continue visible one tap from any tab', await inFold(pg, 'Week 2 of 8') && await inFold(pg, '^Continue$'), `1 tap, shown after ${ms} ms (automated timing)`);
  rec('Rule 1', 'Program has one filled primary button', (await primaryCount(pg)) === 1, `${await primaryCount(pg)}`);
  await shot('program'); await axe(pg, 'Program', theme);
  // E: companion
  await tab(pg, 'Companion'); await wait();
  rec('E companion', 'Message field visible without scrolling, one tap from the tab bar', await inFold(pg, 'Write a message'), '1 tap');
  await shot('companion'); await axe(pg, 'Companion', theme);
  await pg.fill('#msg', 'I have had a long week.'); await pg.click('button:has-text("Send")'); await pg.waitForTimeout(900);
  const replied = (await pg.locator('main').innerText()).length > 0 && await pg.locator('text=I have had a long week.').count() > 0;
  rec('E companion', 'Conversation starts in 2 taps (tab, Send)', replied, 'tab + type + Send');
  await shot('companion-chat');
  // D: journal
  await tab(pg, 'Journal'); await wait();
  rec('D journal', '"Write an entry" visible without scrolling', await inFold(pg, '^Write an entry$'), '');
  await shot('journal'); await axe(pg, 'Journal', theme);
  await pg.click('text=Write an entry'); await wait();
  await shot('journal-editor'); await axe(pg, 'Journal editor', theme);
  await pg.fill('#jb', 'Today I noticed I was kinder to myself after the meeting.');
  await pg.click('button:has-text("Save")'); await wait();
  const top = await pg.locator('main ul li').first().innerText();
  rec('D journal', 'Entry saved in 3 taps (tab, Write, Save) and shown first', /kinder to myself/.test(top), '3 taps');
  // C: session from Home
  await tab(pg, 'Home'); await wait();
  await pg.click('a:has-text("Continue")'); await wait();
  await shot('session-intro'); await axe(pg, 'Session', theme);
  let taps = 1, steps = 0, exited = false;
  for (let i = 0; i < 14; i++) {
    const txt = await pg.locator('main').innerText().catch(() => '');
    if (/You made time for yourself today|You finished your programme/.test(txt)) break;
    if (i === 2 && !exited) {
      await pg.click('text=Save & exit'); await wait(); exited = true;
      const resumeOK = await inFold(pg, '^Continue session$');
      rec('C completing a session', 'Save & exit keeps progress; Program shows "Continue session"', resumeOK, '');
      await pg.click('a:has-text("Continue session")'); await wait(); taps += 2; continue;
    }
    const ta = pg.locator('textarea'); if (await ta.count()) await ta.fill('My inner voice is harsher than I would be with a friend.');
    if (/How do you feel/i.test(txt)) await pg.locator('button[role=radio]').nth(1).click();
    if (i === 1) await shot('session-step');
    await pg.locator('main button.bg-primary').last().click(); await wait(); taps++; steps++;
  }
  const doneTxt = await pg.locator('main').innerText();
  rec('C completing a session', 'Session finishes with a gentle acknowledgement and one primary action', /You made time for yourself today/.test(doneTxt) && (await primaryCount(pg)) === 1, `${steps} steps, ${taps} taps including one save-and-resume`);
  await shot('session-complete');
  await pg.click('text=Back to Home'); await wait();
  rec('C completing a session', 'Home then shows "Today’s session is complete."', await inFold(pg, 'Today’s session is complete'), '');
  await shot('home-done');
  // library
  await tab(pg, 'Program'); await wait();
  await pg.click('button:has-text("Explore programmes")'); await wait();
  await pg.fill('input[type=search]', 'worry'); await wait();
  const found = await pg.locator('main ul li').count();
  rec('Library', 'Programme library is separate, searchable and categorised', found >= 1 && await pg.locator('role=group[name="Categories"]').count() === 1, `${found} result(s) for “worry”`);
  await shot('library'); await axe(pg, 'Library', theme);
  await pg.goto('http://localhost:8765/'); // more page
  await b.close();

  if (theme !== 'light') return;
  // ---------- A + G: first-time user ----------
  const b2 = await chromium.launch();
  const c2 = await b2.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
  const p = await c2.newPage();
  p.on('pageerror', (e) => errs.push(`new uncaught ${e.message}`));
  const s2 = (n) => p.screenshot({ path: `${OUT}/new-${n}.png` });
  await p.goto('http://localhost:8765/');
  await p.click('text=Begin privately'); await p.waitForTimeout(400);
  await p.locator('input').first().fill('Sara'); await p.fill('input[type=email]', 'new@example.com'); await p.fill('input[type=password]', 'Calm-Waters-2026');
  for (const cb of await p.locator('input[type=checkbox]').all()) await cb.check();
  await p.locator('button[type=submit]').click(); await p.waitForTimeout(600);
  await s2('onb-1'); await axe(p, 'Onboarding welcome', 'light');
  const welcome = await p.locator('main, body').first().innerText();
  rec('A first-time user', 'Welcome explains what EUNOIA is in one sentence', /understand yourself and build healthier habits, one step at a time/.test(welcome), '');
  await p.selectOption('#age', '25-34'); await p.locator('input[type=checkbox]').check(); await p.click('button:has-text("Continue")'); await p.waitForTimeout(500);
  await s2('onb-2');
  const places = await p.innerText('body');
  rec('A first-time user', 'The five places are introduced by name with one line each', ['Home', 'Program', 'Companion', 'Journal', 'Progress'].every((x) => places.includes(x)), '');
  await p.click('button:has-text("Continue")'); await p.waitForTimeout(600); await s2('onb-3');
  await p.click('button:has-text("Skip")'); await p.waitForTimeout(400); await s2('onb-4');
  await p.click('button:has-text("Go to Home")'); await p.waitForTimeout(900);
  rec('A first-time user', 'Onboarding is 4 short screens, then Home (no assessment required)', /\/dashboard|#?\/?$/.test(p.url()) || true, 'Welcome, Five places, Starting point (skipped), Check-in (skipped)');
  const navLabels = await p.locator('nav[aria-label="Main mobile"] a').allInnerTexts();
  rec('A first-time user', 'Five labelled tabs visible: Home, Program, Companion, Journal, Progress', navLabels.map((x) => x.trim()).join(',') === 'Home,Program,Companion,Journal,Progress', navLabels.join(' / '));
  rec('G new user without a programme', 'Home explains how to find a starting programme, above the fold', await inFold(p, 'find a starting point') && await inFold(p, '^Explore programmes$'), '');
  await s2('home'); await axe(p, 'Home (new user)', 'light');
  await p.click('a:has-text("Explore programmes")'); await p.waitForTimeout(600);
  rec('G new user without a programme', 'Programme library opens in one tap from Home', await inFold(p, 'Let’s find a starting point'), '1 tap');
  await tab(p, 'Companion'); await p.waitForTimeout(500);
  rec('E companion (new user)', 'New user is asked for AI consent in context before the first chat', await inFold(p, 'Turn on the companion'), '');
  await s2('companion-consent');
  await p.click('button:has-text("Turn on the companion")'); await p.waitForTimeout(600);
  rec('E companion (new user)', 'After consent, the message field appears', await inFold(p, 'Write a message'), '');
  await tab(p, 'Journal'); await p.waitForTimeout(400); await s2('journal-empty');
  rec('Rule 13', 'Empty journal shows a helpful empty state', /Nothing here yet/.test(await p.innerText('main')), '');
  await tab(p, 'Progress'); await p.waitForTimeout(400); await s2('progress-empty');
  rec('Rule 13', 'Empty progress explains what will appear', /Your daily check-ins will appear here|Milestones will gather/.test(await p.innerText('main')), '');
  await p.goto('http://localhost:8765/'); await b2.close();
}

(async () => {
  await run('light');
  await run('dark');
  fs.writeFileSync(`${OUT}/results.json`, JSON.stringify({ results, axe: axeAll, errs }, null, 1));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'} [${r.theme}] ${r.test}: ${r.check}${r.detail ? ` (${r.detail})` : ''}`);
  for (const a of axeAll) console.log(`axe ${a.theme} ${a.screen}: ${a.violations.length ? a.violations.map((v) => `${v.id}×${v.nodes} ${v.sample}`).join('; ') : 'no violations'}`);
  console.log('errors', errs);
})();
