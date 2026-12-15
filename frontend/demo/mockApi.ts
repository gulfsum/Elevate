/**
 * In-browser stand-in for the Elevate API, used only by the clickable preview.
 * GET responses were recorded from the real backend for a seeded demo account (fixtures.json).
 * Writes are kept in memory for the session; nothing leaves the browser.
 */
import fx from "./fixtures.json";
import { getLocale } from "@/lib/i18n";

const F: any = structuredClone(fx);
const G: Record<string, any> = Object.fromEntries(Object.entries(F.gets).map(([k, v]: any) => [k, v.body]));
const STATUS: Record<string, number> = Object.fromEntries(Object.entries(F.gets).map(([k, v]: any) => [k, v.status]));
const demoUser = G["/auth/me"];
let user: any = null; // start signed out so the landing page and sign-up are visible
const sessions: Record<string, any> = {};
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2));
const now = () => new Date().toISOString();

class HttpError extends Error {
  constructor(public status: number, msg: string) { super(msg); }
}

// ---------- safety detection (ported rules from backend/app/modules/safety/detector.py) ----------
const LEVELS = ["none", "check_in", "elevated", "urgent"];
const W = "[\\p{L}\\p{N}_]";
const B = `(?:(?<=${W})(?!${W})|(?<!${W})(?=${W}))`;
const toJs = (p: string) => new RegExp(p.replace(/\\b/g, B), "giu");
const RULES: [string, string, RegExp[]][] = F.detector.rules.map(([c, l, ps]: any) => [c, l, ps.map(toJs)]);
const NEG = new RegExp(F.detector.negation.replace(/\\b/g, B), "iu");
// Same as backend detector._normalise_ar: strip harakat/tatweel, unify alef, ya, ta marbuta, hamza seats.
const normAr = (s: string) => s.replace(/[\u064B-\u0652\u0670\u0640]/g, "").replace(/[أإآ]/g, "ا").replace(/ى/g, "ي")
  .replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي");
function detect(text?: string | null) {
  if (!text) return null;
  const t = normAr(text.replace(/[’‘]/g, "'").replace(/\s+/g, " "));
  let level = "none";
  for (const [, lvl, pats] of RULES)
    for (const p of pats)
      for (const m of t.matchAll(p)) {
        const hit = NEG.test(t.slice(Math.max(0, (m.index ?? 0) - 30), m.index)) ? "check_in" : lvl;
        if (LEVELS.indexOf(hit) > LEVELS.indexOf(level)) level = hit;
      }
  return level === "none" ? null : F.safety[level];
}

// ---------- Arabic (ported from backend app/core/i18n.py, same dictionaries) ----------
const AR_EXACT: Record<string, string> = F.i18n.exact;
const AR_PATTERNS: [RegExp, string, string[]][] = Object.entries(AR_EXACT).flatMap(([k, v]) => {
  const names = [...k.matchAll(/\{(\w+)\}/g)].map((x) => x[1]);
  if (!names.length) return [];
  let rx = k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const n of names) rx = rx.replace(`\\{${n}\\}`, `(?<${n}>[\\s\\S]+?)`);
  return [[new RegExp(`^${rx}$`), v, names] as [RegExp, string, string[]]];
}).sort((x, y) => y[2].length - x[2].length);   // most specific first, as on the server
const AR_SKIP = new Set<string>(F.i18n.skip);
function trAr(text: string): string {
  if (!text) return text;
  const hit = AR_EXACT[text];
  if (hit !== undefined) return hit;
  for (const [rx, out, names] of AR_PATTERNS) {
    const m = text.match(rx);
    if (m) return names.reduce((o, n) => o.replace(`{${n}}`, trAr(m.groups![n])), out);
  }
  return text;
}
function localise(o: any): any {
  if (typeof o === "string") return trAr(o);
  if (Array.isArray(o)) return o.map(localise);
  if (o && typeof o === "object") {
    if (EN_THOUGHT && o.id === EN_THOUGHT.id && "text" in o && !("favourite_at" in o)) return { ...F.ar.thought, favourite: o.favourite };
    return Object.fromEntries(Object.entries(o).map(([k, v]) => [k, AR_SKIP.has(k) ? v : localise(v)]));
  }
  return o;
}
const EN_THOUGHT = F.gets["/thoughts/today"]?.body;
const wantsArabic = (p: string) => getLocale() === "ar" && F.i18n.paths.some((x: string) => p.startsWith(x));

// ---------- assessments ----------
const defn = (k: string) => F.instruments[k] || F.reflective[k];
function view(s: any) {
  const d = defn(s.key);
  const items = d.items;
  const v: any = {
    id: s.id, instrument_key: s.key, name: d.name, status: s.status, position: s.position, total: items.length,
    validated: !!F.instruments[s.key], instructions: d.instructions ?? d.description, timeframe: d.timeframe ?? null,
    options: d.options, question: null, can_complete: s.position >= items.length,
  };
  if (s.status === "paused_for_safety") v.safety_check = F.safety_check;
  else if (s.position < items.length) {
    const it = items[s.position];
    v.question = { key: it.key, text: it.text, number: s.position + 1, current_answer: s.answers[it.key] ?? null };
  }
  return v;
}
function score(key: string, answers: Record<string, number | null>) {
  const d = F.instruments[key];
  if (!d) {
    const themes: Record<string, number[]> = {};
    const protective = new Set<string>();
    for (const it of F.reflective[key].items) {
      if (it.protective) protective.add(it.theme);
      const v = answers[it.key];
      if (v != null) (themes[it.theme] ||= []).push(v);
    }
    const patterns: any[] = [], strengths: any[] = [], low: any[] = [];
    for (const [th, vals] of Object.entries(themes)) {
      const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
      const e = { theme: th, label: F.reflective[key].themes[th] ?? th };
      if (protective.has(th)) { if (avg >= 3) strengths.push(e); else if (avg <= 1) low.push(e); } else if (avg >= 3) patterns.push(e);
    }
    return { module: key, validated: false, complete: F.reflective[key].items.every((i: any) => answers[i.key] != null),
      patterns_to_explore: patterns, strengths, protective_areas_to_build: low,
      note: "Reflective questions written for Project Elevate. They are not a validated measure and do not produce a score or diagnosis. Themes reflect what you told us you experience often." };
  }
  const vals = d.options.map((o: any) => o.value);
  const [mx, mn] = [Math.max(...vals), Math.min(...vals)];
  const missing = d.items.filter((i: any) => answers[i.key] == null).map((i: any) => i.key);
  const flags = d.items.some((i: any) => i.safety_item && (answers[i.key] ?? 0) > 0) ? ["safety_item_positive"] : [];
  const r: any = { instrument: key, validated: true, complete: !missing.length, missing_items: missing, flags,
    disclaimer: F.disclaimer, timeframe: d.timeframe, max_score: d.items.length * mx };
  if (missing.length) return { ...r, total: null, band: null, band_description: null, subscales: {},
    note: "Some questions were skipped, so a validated total score can't be calculated." };
  const sv: Record<string, number> = {};
  for (const i of d.items) sv[i.key] = i.reverse ? mx + mn - (answers[i.key] as number) : (answers[i.key] as number);
  const total = Object.values(sv).reduce((a, b) => a + b, 0);
  const band = d.bands.find((b: any) => b.min <= total && total <= b.max);
  const subscales = Object.fromEntries(Object.entries(d.subscales || {}).map(([n, ks]: any) => [n, ks.reduce((a: number, k: string) => a + sv[k], 0)]));
  const rp = key === "phq9" ? total >= 15 || flags.length > 0 : key === "gad7" ? total >= 15 : key === "pcl5" ? total >= 31 : false;
  return { ...r, total, band: band?.label ?? null, band_description: band?.description ?? null, subscales, recommend_professional: rp,
    citation: d.citation, limitations: d.limitations };
}
function nextSteps(r: any) {
  const s: string[] = [];
  if (r.flags?.includes("safety_item_positive")) s.push("You mentioned thoughts of being better off dead or hurting yourself. Please consider talking to a doctor, counsellor or crisis line soon. Support options are always available from the Help button.");
  if (r.recommend_professional) s.push("Your answers suggest it could really help to talk with a qualified mental health professional, who can do a full assessment.");
  if (r.validated && r.total != null) s.push("You can retake this check every couple of weeks to see how things change over time.");
  if (!r.validated) s.push("Themes marked here can be good starting points for a programme, journaling or a conversation with a professional.");
  s.push("Choose a programme focus that fits your goals. You stay in control of what you work on.");
  return s;
}

// ---------- programme ----------
function recomputeToday() {
  const v = G["/programmes/current"];
  if (!v) return;
  let done = 0;
  v.weeks.forEach((w: any) => w.days.forEach((d: any) => d.activities.forEach((a: any) => (done += a.completed ? 1 : 0))));
  v.completed_activities = done;
  const base = { programme_id: v.id, focus_name: v.focus_name };
  for (const w of v.weeks) {
    if (w.week < v.current_week) continue;
    for (const d of w.days)
      if (!d.activities.every((a: any) => a.completed))
        return (G["/programmes/current/today"] = { ...base, week: w.week, week_title: w.title, objective: w.objective, day: d.day, activities: d.activities });
    if (w.week === v.current_week)
      return (G["/programmes/current/today"] = { ...base, week: w.week, week_title: w.title, objective: w.objective, day: null, activities: [], week_complete: true });
  }
}

// ---------- companion sample replies (clearly labelled as a preview in the UI) ----------
function sampleReply(text: string) {
  if (/[\u0600-\u06FF]/.test(text))
    return "شكرًا لأنك شاركتني هذا. أنا هنا لأساعدك على التفكير فيه بهدوء، من دون أي حكم. ما الجزء الأهم بالنسبة لك الآن؟";
  const t = text.toLowerCase();
  if (/sleep|night|switch off|bed/.test(t))
    return "That replaying loop at night is exhausting, and it's very common when something felt unfinished. One thing that sometimes helps is giving the thoughts a place to go before bed: a few lines on paper about what happened and what, if anything, you want to do about it tomorrow. Then, when it comes back, you can remind yourself it's written down. What part of it keeps pulling you back?";
  if (/work|manager|boss|meeting|job/.test(t))
    return "It sounds like work is taking up a lot of space in your head right now. Would it help to separate what actually happened from the story your mind is telling about it? Sometimes writing the two side by side makes the difference clearer. What's the part that worries you most?";
  if (/anx|worr|panic|nervous/.test(t))
    return "Thank you for putting that into words. Worry often feels urgent even when nothing needs solving right now. A slow breath out, longer than the breath in, can take the edge off in the moment. When the worry shows up, what does it usually say?";
  if (/sad|down|low|empty|tired/.test(t))
    return "I'm sorry it feels heavy at the moment. Low mood often makes everything look harder than it is, and small steps count more than they seem to. Is there one small thing, even five minutes, that usually helps you feel a bit more like yourself?";
  return "Thank you for sharing that. I'm here to help you think it through, not to judge. What feels most important about it for you right now?";
}

// The recorded conversation came from the dev mock; show a representative sample reply instead.
for (const [k, v] of Object.entries(G)) {
  if (!k.startsWith("/companion/conversations/")) continue;
  const msgs = (v as any).messages;
  for (let i = 1; i < msgs.length; i++) if (msgs[i].role === "assistant") msgs[i].content = sampleReply(msgs[i - 1].content);
}


// ---------- EUNOIA 2.0-2.3 ----------
// Twin people in the preview are illustrative, not real members.
G["/twin"] && (G["/twin"].demo_label = "Illustrative demo");
const markDemo = (x: any) => { if (x && typeof x === "object" && "nickname" in x && "compatibility" in x) x.demo = true; };
function walk(o: any, f: (x: any) => void) {
  if (!o || typeof o !== "object") return;
  f(o);
  for (const v of Array.isArray(o) ? o : Object.values(o)) walk(v, f);
}
for (const [k, v] of Object.entries(G)) if (k.startsWith("/twin")) walk(v, markDemo);
const setSaved = (key: string, saved: boolean) =>
  walk(G, (x) => { if (x.key === key && "saved" in x && "artist" in x) x.saved = saved; });
const findTrack = (key: string) => { let t: any = null; walk(G, (x) => { if (!t && x.key === key && "artist" in x) t = x; }); return t; };
const textResponses: Record<string, string> = F.texts ?? {};
const monthOf = (p: string) => p.split("/")[2];
const twinPeople = () => {
  const out: any[] = [];
  walk(G, (x) => { if (x && x.nickname && x.compatibility) out.push(x); });
  return out;
};

// ---------- EUNOIA 4.0 helpers ----------
function refreshPatterns() {
  const E = G["/inner-map/entries"] ?? [], P = G["/inner-map/patterns"];
  if (!P) return;
  const n = E.length;
  const count = (key: string, list: any[]) => { const c: Record<string, number> = {}; for (const x of list) for (const t of new Set<string>(x[key] ?? [])) c[t] = (c[t] || 0) + 1; return Object.entries(c).sort((a, b) => b[1] - a[1]); };
  if (n < 5) { Object.assign(P, { ready: false, entries: n, needed: 5 - n, suggestions: [] }); return; }
  const out: any[] = [];
  for (const [e, c] of count("emotions", E).slice(0, 2)) {
    if (c < 2) break;
    const top = count("situation_tags", E.filter((x: any) => (x.emotions ?? []).includes(e))).find(([, k]) => k >= 2);
    out.push({ kind: "suggestion", text: `'${e}' came up in ${c} of your ${n} entries${top ? `, most often around '${top[0]}'.` : "."}` });
  }
  const h = count("helped_tags", E)[0];
  if (h && h[1] >= 2) out.push({ kind: "suggestion", text: `'${h[0]}' helped in ${h[1]} entries. It might be worth keeping close.` });
  Object.assign(P, { ready: true, entries: n, needed: 0, suggestions: out });
}
function addReflection(week: number, a: Record<string, any>) {
  const J = G["/programmes/current/journey"];
  const labels: [string, string][] = [["lead", ""], ["learned", "What I learned: "], ["helped", "What helped: "], ["difficult", "What was difficult: "], ["change", "What I'd change: "], ["next", "Next week: "]];
  const summary = labels.filter(([k]) => typeof a[k] === "string" && a[k].trim()).map(([k, l]) => l + a[k].trim()).join("\n") || null;
  const list = (G["/reflections/weekly"] ||= []);
  const old = list.find((r: any) => r.week === week);
  const row = { id: old?.id ?? uid(), week, pathway: J.focus, pathway_name: J.title, week_title: J.weeks[week - 1]?.title, summary, answers: a, skipped: !summary, created_at: now() };
  if (old) Object.assign(old, row); else list.unshift(row);
}

let anotherIdx = -1;
let SAVED_JOURNEY: any = null, SAVED_CURRENT: any = null;
// Someone who signs up in the preview starts fresh: no programme yet, their own name, and a clean first week if they start one.
let PERSONAL: any = null;
function startFresh(name: string) {
  const J = G["/programmes/current/journey"];
  if (J) {
    for (const w of J.weeks) for (const s of w.sessions) {
      s.status = w.week <= 2 ? "available" : "locked";
      for (const suffix of ["", "?variant=short", "?variant=full"]) {
        const S = G[`/programmes/${J.id}/sessions/${w.week}/${s.day}${suffix}`];
        if (S) { S.completed = false; S.locked = w.week > 2; S.progress = { step: 0, answers: {}, status: "new" }; }
      }
    }
    J.done_today = false;
    G["/programmes/current"]?.weeks.forEach((w: any) => w.days.forEach((d: any) => d.activities.forEach((a: any) => (a.completed = false))));
    SAVED_JOURNEY = J; SAVED_CURRENT = G["/programmes/current"];
  }
  G["/programmes/current/journey"] = null; G["/programmes/current"] = null;
  for (const t of [G["/today"], ...Object.values(F.after ?? {}).map((v: any) => v["/today"])]) {
    if (!t) continue;
    t.name = name; t.programme = { state: "none" }; t.letter = null; t.wrapped = null; t.comfort = null;
    if (t.journey) t.journey = { ...t.journey, day: 1, new_today: null };   // a new person is on day 1
  }
  if (G["/today"]) G["/today"].checkin = null;
  // A new person sees an empty, private space: none of the sample person's history.
  G["/companion/conversations"] = []; G["/mood"] = []; G["/activities/completed"] = []; G["/activities/saved"] = [];
  for (const k of Object.keys(G)) {
    if (k === "/journal" || k.startsWith("/journal?")) G[k] = [];
    if (k.startsWith("/journal/calendar")) G[k] = { ...G[k], days: {} };
  }
  if (G["/letters"]) G["/letters"] = { ...G["/letters"], archive: [] };
  if (G["/wrapped"]) G["/wrapped"] = { ...G["/wrapped"], archive: [] };
  // 4.0: a new person's Inner Map, Support Circle, plan and reflections start empty.
  G["/inner-map/entries"] = []; if (G["/inner-map/patterns"]) G["/inner-map/patterns"].observations = []; refreshPatterns();
  if (G["/support-circle"]) G["/support-circle"].contacts = [];
  if (G["/plan"]) G["/plan"] = { ...G["/plan"], data: {}, updated_at: null, suggestions: { exercises: [], people: [] } };
  G["/reflections/weekly"] = [];
  // ...and an empty Comfort List (the sample person's places and films are theirs).
  if (G["/comfort"]) G["/comfort"] = { ...G["/comfort"], items: [] };
  G["/comfort/suggestion"] = null;
  if (SAVED_JOURNEY) { SAVED_JOURNEY.adaptive = { action: "continue", variant: "full", message: null }; }
}
function sessionInfo(week: number, day: number) {
  const J = G["/programmes/current/journey"];
  const S = G[`/programmes/${J.id}/sessions/${week}/${day}`];
  const intro = S?.steps?.[0] ?? {};
  const main = S?.steps?.find((x: any) => ["learn", "practice", "question"].includes(x.type)) ?? {};
  return { week_title: intro.week_title, objective: intro.objective, summary: main.text ?? main.instructions?.[0] ?? main.prompt ?? "" };
}
function recomputeJourney() {
  const J = G["/programmes/current/journey"];
  if (!J) return;
  let done = 0, total = 0, next: any = null;
  for (const w of J.weeks) {
    for (const s of w.sessions) {
      total++; delete s.next;
      if (s.status === "done") done++;
      else if (!next && (s.status === "available" || s.status === "in_progress")) { next = s; s.next = true; }
    }
    w.done = w.sessions.filter((s: any) => s.status === "done").length;
  }
  for (const w of J.weeks)
    w.state = w.done === w.sessions.length ? "done" : next && w.week === next.week ? "current" : w.sessions.every((s: any) => s.status === "locked") ? "locked" : "upcoming";
  Object.assign(J, { completed_sessions: done, total_sessions: total, remaining_sessions: total - done, percent: Math.round((100 * done) / total),
    next_session: next ? { ...next, ...sessionInfo(next.week, next.day) } : null, current_week: next?.week ?? J.current_week });
  const T = G["/today"]?.programme;
  if (T && T.state !== "none") {
    Object.assign(T, { state: J.status === "paused" ? "paused" : J.done_today ? "done_today" : next ? "next" : "week_done", week: J.current_week,
      percent: J.percent, completed_sessions: done, session: next ? { week: next.week, day: next.day, title: next.title, type: next.type, minutes_label: next.minutes_label, status: next.status } : null });
  }
  for (const [, v] of Object.entries(F.after ?? {})) if ((v as any)["/today"]) (v as any)["/today"].programme = structuredClone(T);
}

// ---------- request handler ----------
function handle(method: string, path: string, body: any): any {
  const [p, qs = ""] = path.split("?");
  const q = new URLSearchParams(qs);
  const m = (re: RegExp) => p.match(re);
  let mm: RegExpMatchArray | null = null;

  if (p === "/health") return { status: "ok" };
  // Launch beta: same switches as production (Premium free, Twin off); invite codes are off so anyone can try the preview.
  if (p === "/beta/status") return { invite_only: false, premium_free: true, twin: false };
  if (p === "/beta/events") return { recorded: (body?.events ?? []).length };
  if (p === "/beta/waitlist") return { status: "added" };
  if (p === "/subscriptions/plans" || p.startsWith("/safety/resources")) return G[p] ?? G["/safety/resources"];
  if (p === "/auth/login") { user = { ...demoUser }; return user; }
  if (p === "/auth/register") { user = { ...demoUser, display_name: body.display_name || "Layla", email: body.email, onboarding_completed: false }; return user; }
  if (p === "/auth/logout") { user = null; return { ok: true }; }
  if (p === "/auth/refresh") { if (!user) throw new HttpError(401, "Please sign in."); return user; }
  if (p === "/safety/self-report") return { safety: F.safety.urgent };
  if (!user) throw new HttpError(401, "Please sign in.");

  if (p === "/auth/me") return user;
  if (p === "/beta/feedback") { (window as any).__feedback = [...((window as any).__feedback ?? []), body]; return { status: "received" }; }
  if (p === "/users/onboarding") {
    PERSONAL = { focus_areas: body.current_challenges ?? [], daily_minutes: body.daily_minutes ?? null, checkin_time: null };
    user = { ...user, display_name: body.display_name, onboarding_completed: true }; G["/users/me"] = { ...G["/users/me"], ...body, ...user };
    startFresh(body.display_name);
    G["/users/me"].consents = { ...G["/users/me"].consents, ai_processing: !!body.consent_ai_processing, research_and_model_training: false, email_reminders: false };
    if (G["/companion/status"]) G["/companion/status"].ai_consent = !!body.consent_ai_processing;
    return G["/users/me"];
  }
  if (p === "/users/me" && method === "PATCH") { G["/users/me"] = { ...G["/users/me"], ...body }; user = { ...user, ...body }; return G["/users/me"]; }
  if (p === "/users/consents") {
    if (body.consent_type) G["/users/me"].consents[body.consent_type] = !!body.granted; else Object.assign(G["/users/me"].consents, body.consents ?? body);
    if (body.consent_type === "ai_processing" && G["/companion/status"]) G["/companion/status"].ai_consent = !!body.granted;
    return G["/users/me"].consents;
  }
  if (p === "/users/me/export") return { note: "In the real app this downloads all your data as JSON.", profile: G["/users/me"] };
  if (p === "/users/me/delete" || p === "/auth/change-password") throw new HttpError(400, "This is turned off in the preview.");
  if (p.startsWith("/subscriptions/") && method === "POST") throw new HttpError(400, "Purchases aren't open yet. During the beta, Premium is free.");
  if (p === "/subscriptions/me") return { ...G[p], effective_plan: "premium", beta: true, payments_mode: "none" };

  // mood
  if (p === "/mood" && method === "POST") {
    const e = { id: uid(), entry_date: now().slice(0, 10), created_at: now(), ...body };
    G["/mood/today"].entries.unshift(e);
    return { entry: e, safety: detect(body.note) };
  }
  // journal
  if (p === "/journal" && method === "GET") {
    const needle = (q.get("q") || "").toLowerCase();
    return G["/journal"].filter((e: any) => (!q.get("tag") || e.tags?.includes(q.get("tag"))) && (!q.get("kind") || (e.kind || "free") === q.get("kind"))
      && (q.get("favourite") !== "true" || e.favourite) && (!q.get("day") || e.created_at.slice(0, 10) === q.get("day"))
      && (!needle || `${e.title ?? ""} ${e.body} ${e.prompt ?? ""}`.toLowerCase().includes(needle)));
  }
  if (p === "/journal/calendar") {
    const days: Record<string, number> = {};
    for (const e of G["/journal"]) { const d = e.created_at.slice(0, 10); if (d.startsWith(q.get("month") || "")) days[d] = (days[d] || 0) + 1; }
    return { month: q.get("month"), days };
  }
  mm = m(/^\/journal\/([^/]+)\/favourite$/);
  if (mm) {
    for (const e of G["/journal"]) if (e.id === mm[1]) e.favourite = body.favourite;
    if (G[`/journal/${mm[1]}`]) G[`/journal/${mm[1]}`].favourite = body.favourite;
    return { ok: true, favourite: body.favourite };
  }
  if (p === "/journal" && method === "POST") {
    const e = { id: uid(), created_at: now(), updated_at: now(), tags: [], ...body };
    G["/journal"].unshift(e); G[`/journal/${e.id}`] = e;
    return { entry: e, safety: detect(`${body.title ?? ""} ${body.body}`) };
  }
  if (m(/^\/journal\/[^/]+$/) && method === "PUT") { Object.assign(G[p], body, { updated_at: now() }); return { entry: G[p], safety: detect(body.body) }; }
  if (m(/^\/journal\/[^/]+$/) && method === "DELETE") { G["/journal"] = G["/journal"].filter((e: any) => `/journal/${e.id}` !== p); delete G[p]; return { ok: true }; }

  // companion
  if (p === "/companion/conversations" && method === "POST") {
    const c = { id: uid(), title: "New conversation", updated_at: now() };
    G["/companion/conversations"].unshift(c); G[`/companion/conversations/${c.id}`] = { ...c, messages: [] };
    return c;
  }
  if (m(/^\/companion\/conversations\/[^/]+$/) && method === "DELETE") {
    G["/companion/conversations"] = G["/companion/conversations"].filter((c: any) => `/companion/conversations/${c.id}` !== p);
    return { ok: true };
  }
  if (m(/^\/companion\/conversations\/[^/]+\/messages$/)) {
    const key = p.replace(/\/messages$/, "");
    const conv = G[key];
    const safety = detect(body.content);
    const um = { id: uid(), role: "user", content: body.content, created_at: now(), provider: null, references: [], feedback: null };
    const urgent = safety?.level === "urgent";
    const reply = { id: uid(), role: "assistant", content: urgent ? safety.message : sampleReply(body.content), created_at: now(),
      provider: urgent ? "safety" : "development-mock", references: [], feedback: null };
    conv.messages.push(um, reply);
    const meta = G["/companion/conversations"].find((c: any) => `/companion/conversations/${c.id}` === key);
    if (meta && meta.title === "New conversation") meta.title = body.content.slice(0, 60);
    if (!urgent) G["/companion/status"].used_this_month += 1;
    return { user_message: um, reply, safety, references: [] };
  }
  if (m(/^\/companion\/messages\/[^/]+\/feedback$/)) return { ok: true };

  // assessments
  if (p === "/assessments/sessions" && method === "POST") {
    const d = defn(body.instrument_key);
    if (!d) throw new HttpError(404, "Not found");
    if (d.opt_in_warning && !body.acknowledged_opt_in) throw new HttpError(409, d.opt_in_warning);
    const s = { id: uid(), key: body.instrument_key, status: "in_progress", position: 0, answers: {} as Record<string, number | null> };
    sessions[s.id] = s;
    return view(s);
  }
  mm = m(/^\/assessments\/sessions\/([^/]+)\/(answer|back|safety-check|complete|abandon)$/);
  if (mm) {
    const s = sessions[mm[1]];
    if (!s) throw new HttpError(404, "Assessment not found");
    const d = defn(s.key);
    if (mm[2] === "answer") {
      s.answers[body.item_key] = body.value; s.position += 1;
      const item = d.items[s.position - 1];
      let safety = null;
      if (item.safety_item && (body.value ?? 0) > 0) { s.status = "paused_for_safety"; safety = F.safety.elevated; }
      return { ...view(s), safety };
    }
    if (mm[2] === "back") { s.position = Math.max(0, s.position - 1); return view(s); }
    if (mm[2] === "safety-check") { s.status = "in_progress"; return { ...view(s), safety: body.response === "safe" ? F.safety.elevated : F.safety.urgent }; }
    if (mm[2] === "abandon") { delete sessions[s.id]; return { ok: true }; }
    const r = score(s.key, s.answers);
    const id = uid();
    const name = d.name;
    G[`/assessments/results/${id}`] = { id, created_at: now(), name, ...r, suggested_next: [], next_steps: nextSteps(r) };
    G["/assessments/results"].unshift({ id, instrument_key: s.key, name, total: r.total ?? null, band: r.band ?? null, validated: r.validated, created_at: now() });
    const cat = G["/assessments/catalog"].find((c: any) => c.key === s.key);
    if (cat) cat.last_completed_at = now();
    return { result_id: id, ...r, next_steps: nextSteps(r) };
  }

  // programmes
  mm = m(/^\/programmes\/([^/]+)\/complete$/);
  if (mm) {
    const w = G["/programmes/current"].weeks.find((x: any) => x.week === body.week);
    const a = w?.days.find((x: any) => x.day === body.day)?.activities[body.activity_index];
    if (a) a.completed = true;
    recomputeToday();
    return { ok: true, safety: detect(body.reflection) };
  }
  if (m(/^\/programmes\/[^/]+\/adjust$/)) {
    if (body.action === "stop") throw new HttpError(400, "Stopping is turned off in the preview.");
    const st = body.action === "pause" ? "paused" : body.action === "resume" ? "active" : null;
    if (st) { G["/programmes/current"].status = st; G["/programmes/current/journey"].status = st; recomputeJourney(); }
    if (body.intensity) throw new HttpError(400, "Changing how often is turned off in the preview.");
    if (body.action === "preferences") {
      const J = G["/programmes/current/journey"];
      const { action: _a, ...prefs } = body;
      J.preferences = { ...(J.preferences ?? {}), ...Object.fromEntries(Object.entries(prefs).filter(([, v]) => v !== null && v !== undefined)) };
      const short = J.preferences.session_length === "short" || J.preferences.slow_down;
      J.adaptive = short ? { action: "offer_short", variant: "short", message: "A shorter version of today's session is ready if you'd like it. About 5 minutes.", offer_professional: false }
        : { action: "continue", variant: "full", message: null };
      if (G["/today"]?.programme) G["/today"].programme.adaptive = J.adaptive;
      for (const k of Object.keys(G)) if (k.startsWith(`/programmes/${J.id}/sessions/`) && !k.includes("?") && G[k].kind === "method") {
        const want = J.preferences.session_length === "short" ? "short" : "full";
        if (G[`${k}?variant=${want}`]) G[k] = structuredClone(G[`${k}?variant=${want}`]);
      }
      return { ...G["/programmes/current"], preferences: J.preferences };
    }
    return G["/programmes/current"];
  }
  if (p === "/programmes" && method === "POST") {
    if (G["/programmes/current/journey"]) throw new HttpError(409, "You already have a programme in progress. Stop or complete it first.");
    if (body.focus !== SAVED_JOURNEY?.focus) throw new HttpError(409, "In the preview, only Pathway A (Finding Yourself Again) has sample sessions. In the app, every pathway can be started.");
    G["/programmes/current/journey"] = SAVED_JOURNEY; G["/programmes/current"] = SAVED_CURRENT;
    G["/today"].programme = { state: "next", programme_id: SAVED_JOURNEY.id, title: SAVED_JOURNEY.title, length_weeks: SAVED_JOURNEY.length_weeks };
    recomputeJourney();
    return SAVED_CURRENT;
  }
  if (p === "/thoughts/another" && getLocale() === "ar") { anotherIdx = (anotherIdx + 1) % F.ar.another.length; return F.ar.another[anotherIdx]; }
  if (p === "/thoughts/another") { anotherIdx = (anotherIdx + 1) % (F.another?.length || 1); return F.another[anotherIdx]; }

  // ---- Program: sessions (one step per screen), saved progress, completion ----
  mm = m(/^\/programmes\/([^/]+)\/sessions\/(\d+)\/(\d+)(\/progress|\/complete)?$/);
  if (mm) {
    const key = `/programmes/${mm[1]}/sessions/${mm[2]}/${mm[3]}`;
    const S = G[key];
    if (!S) throw new HttpError(404, "Session not found");
    const J = G["/programmes/current/journey"];
    const sess = J.weeks[+mm[2] - 1]?.sessions.find((x: any) => x.day === +mm![3]);
    if (!mm[4]) return G[`${key}?${qs}`] ?? S;
    if (S.locked) throw new HttpError(409, "This week hasn't started yet. Take it one step at a time.");
    if (J.status === "paused") throw new HttpError(409, "This programme is paused. Resume it from the Program tab to continue.");
    if (mm[4] === "/progress") {
      S.progress = { step: body.step, answers: body.answers ?? {}, status: S.completed ? "completed" : "in_progress" };
      if (sess && sess.status !== "done" && body.step > 0) sess.status = "in_progress";
      recomputeJourney();
      return { ok: true, step: body.step };
    }
    S.completed = true;
    S.progress = { step: 0, answers: body.answers ?? {}, status: "completed" };
    if (S.kind === "weekly_review") addReflection(+mm[2], body.answers ?? {});
    if (sess) sess.status = "done";
    const cur = G["/programmes/current"];
    cur?.weeks[+mm[2] - 1]?.days[+mm[3] - 1]?.activities.forEach((a: any) => (a.completed = true));
    J.done_today = true;
    recomputeJourney();
    const text = Object.values(body.answers ?? {}).filter((v) => typeof v === "string").join(" ");
    return { ok: true, programme_completed: false, journey: structuredClone(J), safety: detect(text) };
  }
  if (p === "/programmes/goals/all" && method === "POST") {
    const g = { id: uid(), title: body.title, target_date: body.target_date ?? null, status: "active", completed_at: null };
    G[p].unshift(g); return g;
  }
  mm = m(/^\/programmes\/goals\/all\/([^/]+)$/);
  if (mm) { const g = G["/programmes/goals/all"].find((x: any) => x.id === mm![1]); Object.assign(g, body, body.status === "completed" ? { completed_at: now() } : {}); return g; }


  // ---- Today: one-tap check-in (responses recorded for each feeling) ----
  if (p === "/mood/quick") {
    const f = F.quick?.[body.feeling] ? body.feeling : "okay";
    const keep = { letter: G["/today"]?.letter, wrapped: G["/today"]?.wrapped, personal: G["/today"]?.personal };
    for (const [k, v] of Object.entries(F.after[f])) G[k] = structuredClone(v);
    Object.assign(G["/today"], keep);
    if (PERSONAL) { G["/comfort/suggestion"] = null; G["/today"].comfort = null; }   // a new person has no Comfort List yet
    return { ...F.quick[f], safety: detect(body.note) };
  }
  mm = m(/^\/thoughts\/([^/]+)\/favourite$/);
  if (mm) {
    const fav = method === "PUT";
    walk(G, (x) => { if (x.id === mm![1] && "favourite" in x && "text" in x) x.favourite = fav; });
    const t = G["/thoughts/today"];
    if (fav && t?.id === mm[1] && !G["/thoughts/favourites"].some((x: any) => x.id === t.id)) G["/thoughts/favourites"].unshift({ ...t, favourite: true });
    if (!fav) G["/thoughts/favourites"] = G["/thoughts/favourites"].filter((x: any) => x.id !== mm![1]);
    return { ok: true };
  }
  mm = m(/^\/activities\/([^/]+)\/feedback$/);
  if (mm) {
    const key = mm[1];
    const list = (G["/activities/saved"] ??= []);
    if (body.action === "saved" && !list.some((a: any) => a.key === key)) {
      let found: any = null;
      walk(G, (x) => { if (!found && x && x.key === key && "title" in x && "category" in x) found = x; });
      if (found) list.unshift(structuredClone(found));
    }
    if (body.action === "unsaved") G["/activities/saved"] = list.filter((a: any) => a.key !== key);
    return { ok: true };
  }
  if (p === "/users/me/preferences" && method === "PUT") {
    const cur = G[p] || {};
    for (const [k, v] of Object.entries(body)) cur[k] = v && typeof v === "object" && !Array.isArray(v) ? { ...cur[k], ...v } : v;
    G[p] = cur;
    if (PERSONAL && cur.notifications) PERSONAL.checkin_time = cur.notifications.enabled && cur.notifications.checkin_reminder ? cur.notifications.checkin_time ?? "20:30" : null;
    return { preferences: cur };
  }

  // ---- Your Soundtrack ----
  mm = m(/^\/soundtrack\/saved\/([^/]+)$/);
  if (mm) {
    const saved = method === "PUT";
    setSaved(mm[1], saved);
    const list = G["/soundtrack/saved"] ?? [];
    G["/soundtrack/saved"] = saved ? [{ ...findTrack(mm[1]), saved: true }, ...list.filter((t: any) => t.key !== mm![1])] : list.filter((t: any) => t.key !== mm![1]);
    return { ok: true, saved };
  }
  mm = m(/^\/soundtrack\/today\/replace\/([^/]+)$/);
  if (mm) {
    const today = G["/soundtrack"].today;
    const inList = new Set(today.tracks.map((t: any) => t.key));
    const pool = [...(G["/soundtrack/discover"]?.tracks ?? []), ...Object.entries(G).filter(([k]) => k.startsWith("/soundtrack/moods/")).flatMap(([, v]: any) => v.tracks)];
    const next = pool.find((t: any) => !inList.has(t.key));
    if (next) today.tracks = today.tracks.map((t: any) => (t.key === mm![1] ? next : t));
    return today;
  }
  if (m(/^\/soundtrack\/tracks\/[^/]+\/opened$/)) return { ok: true };
  if (p === "/soundtrack/preferences") { G["/soundtrack"].preferences = body.preferences; G["/soundtrack"].setup = { done: true, completed: true }; return { ok: true, preferences: body.preferences }; }
  if (p === "/soundtrack/preferences/skip") { G["/soundtrack"].setup = { done: true, completed: false }; return { ok: true }; }
  if (p.startsWith("/soundtrack/connect/") || p.startsWith("/soundtrack/today/save-to/"))
    throw new HttpError(400, "Connecting Spotify is turned off in the preview. In the app, this signs you in with Spotify and saves today's playlist to your account.");

  // ---- My Comfort List ----
  const C = G["/comfort"];
  if (p === "/comfort/items" && method === "POST") {
    const it = { id: uid(), notes: null, photo: null, favourite: false, private: false, easy_to_reach: false, created_at: now(), ...body };
    C.items.unshift(it); return { item: it, safety: detect(`${body.title} ${body.description ?? ""} ${body.notes ?? ""}`) };
  }
  mm = m(/^\/comfort\/items\/([^/]+)(\/favourite|\/revisited)?$/);
  if (mm) {
    const it = C.items.find((x: any) => x.id === mm![1]);
    if (mm[2] === "/revisited") return { ok: true };
    if (method === "DELETE") { C.items = C.items.filter((x: any) => x.id !== mm![1]); return { ok: true }; }
    if (it) Object.assign(it, body);
    return { item: it, safety: detect(`${body.title ?? ""} ${body.description ?? ""} ${body.notes ?? ""}`) };
  }
  if (p === "/comfort/categories" && method === "POST") {
    const c = { key: `custom-${uid()}`, title: body.name, hint: "Your own category.", icon: "✨", custom: true };
    C.categories.push(c); return c;
  }
  mm = m(/^\/comfort\/categories\/([^/]+)$/);
  if (mm) {
    if (method === "DELETE") C.categories = C.categories.filter((c: any) => c.key !== mm![1]);
    else { const c = C.categories.find((x: any) => x.key === mm![1]); if (c) c.title = body.name; }
    return { ok: true };
  }

  // ---- A Letter to Myself ----
  const L = G["/letters"];
  if (p === "/letters/permission") { L.permission = { enabled: true, sources: body.sources, style: body.style }; return { ok: true }; }
  if (p === "/letters/permission/revoke") { L.permission.enabled = false; if (body.delete_letters) L.archive = []; return { ok: true }; }
  if (p === "/letters/exclusions") {
    walk(G, (x) => { if (x.source_type === body.source_type && x.source_id === body.source_id && "excluded" in x) x.excluded = body.excluded; });
    return { ok: true };
  }
  if (p === "/letters/generate") {
    const mo = body.month || L.suggested_month;
    const lt = G[`/letters/${mo}`];
    if (!lt) throw new HttpError(422, "There isn't enough from that month to write a letter yet.");
    if (!L.archive.some((x: any) => x.month === mo)) L.archive.unshift({ ...lt });
    return lt;
  }
  mm = m(/^\/letters\/(\d{4}-\d{2})\/export$/);
  if (mm) return textResponses[p] ?? "";
  mm = m(/^\/letters\/(\d{4}-\d{2})$/);
  if (mm && method === "PUT") { Object.assign(G[p], { sections: body.sections, intentions: body.intentions, edited: true }); return G[p]; }
  if (mm && method === "DELETE") { L.archive = L.archive.filter((x: any) => x.month !== mm![1]); return { ok: true }; }

  // ---- Monthly Wrapped ----
  const Wr = G["/wrapped"];
  if (p === "/wrapped/preferences") { Object.assign(Wr, { enabled: true, selected: body.sources }); return { ok: true }; }
  if (p === "/wrapped/preferences/off") { Wr.enabled = false; return { ok: true }; }
  if (p === "/wrapped/generate") {
    const w = G[`/wrapped/${body.month || Wr.suggested_month}`];
    if (!w) throw new HttpError(422, "Wrapped needs a few check-ins from that month first.");
    return w;
  }
  mm = m(/^\/wrapped\/(\d{4}-\d{2})\/(save|share)$/);
  if (mm) {
    const w = G[`/wrapped/${mm[1]}`];
    if (mm[2] === "save") { w.saved = true; const a = Wr.archive.find((x: any) => x.month === mm![1]); if (a) a.saved = true; return { ok: true }; }
    const ok = new Set(w.slides.filter((x: any) => x.shareable).map((x: any) => x.key));
    const bad = body.slides.filter((k: string) => !ok.has(k));
    if (bad.length) throw new HttpError(422, "Those slides are private and can't be shared: " + bad.join(", "));
    w.shared_slides = body.slides; return { shared_slides: body.slides };
  }
  mm = m(/^\/wrapped\/(\d{4}-\d{2})\/card\/([^/]+)$/);
  if (mm) {
    if (!(G[`/wrapped/${mm[1]}`].shared_slides ?? []).includes(mm[2])) throw new HttpError(403, "Choose this slide to share first.");
    return F.cards[p];
  }
  mm = m(/^\/wrapped\/(\d{4}-\d{2})$/);
  if (mm && method === "DELETE") { Wr.archive = Wr.archive.filter((x: any) => x.month !== mm![1]); return { ok: true }; }

  // ---- EUNOIA Twin (illustrative people only) ----
  const T = G["/twin"];
  if (p === "/twin/activate" || p === "/twin/profile" && method === "PUT") {
    const { consent, birth_date, ...rest } = body;
    Object.assign(T.profile, rest); T.status = "active"; return { ok: true };
  }
  if (p === "/twin/profile" && method === "DELETE") throw new HttpError(400, "Deleting is turned off in the preview. In the app, this removes your Twin profile, connections and messages for good.");
  if (p === "/twin/city/detect") return { city: "abu_dhabi", label: "Abu Dhabi", note: "Only your city is kept. Your exact location is never stored." };
  if (p === "/twin/pause") { T.profile.discoverable = !body.paused; G["/twin/discover"].paused = !!body.paused; return { ok: true }; }
  mm = m(/^\/twin\/profiles\/([^/]+)\/action$/);
  if (mm) {
    const D = G["/twin/discover"];
    const person = D.profiles.find((x: any) => x.id === mm![1]);
    if (body.action === "skip") D.profiles = D.profiles.filter((x: any) => x.id !== mm![1]);
    if (body.action === "save" && person && !G["/twin/saved"].some((x: any) => x.id === person.id)) G["/twin/saved"].unshift(person);
    return { ok: true };
  }
  if (p === "/twin/requests" && method === "POST") {
    G["/twin/requests"].outgoing ??= [];
    const person = twinPeople().find((x) => x.id === body.to_id);
    G["/twin/requests"].outgoing.unshift({ id: uid(), to: person, created_at: now(), status: "pending" });
    return { ok: true, status: "pending" };
  }
  mm = m(/^\/twin\/requests\/([^/]+)\/(accept|decline|withdraw)$/);
  if (mm) {
    const R = G["/twin/requests"];
    const rq = R.incoming.find((x: any) => x.id === mm![1]);
    R.incoming = R.incoming.filter((x: any) => x.id !== mm![1]);
    T.pending_requests = R.incoming.length;
    if (rq && mm[2] === "accept") {
      const id = uid();
      G["/twin/connections"].unshift({ id, person: { ...rq.from, connected: true }, since: now(), last_message: null, unread: 0 });
      G[`/twin/connections/${id}/messages`] = { active: true, safety_tips: G[`/twin/connections/${G["/twin/connections"][1]?.id}/messages`]?.safety_tips ?? [], messages: [] };
    }
    return { ok: true };
  }
  mm = m(/^\/twin\/connections\/([^/]+)\/messages$/);
  if (mm && method === "POST") {
    if (/(\+?\d[\d\s-]{7,}\d|@|https?:\/\/|www\.|snap|insta|whatsapp|telegram)/i.test(body.body))
      throw new HttpError(422, "For everyone's safety, please keep contact details and links out of messages until you know each other well.");
    const msg = { id: uid(), mine: true, body: body.body, at: now() };
    G[p].messages.push(msg);
    const cn = G["/twin/connections"].find((x: any) => x.id === mm![1]);
    if (cn) cn.last_message = body.body;
    return msg;
  }
  const dropPerson = (pid: string) => {
    G["/twin/connections"] = G["/twin/connections"].filter((x: any) => x.person.id !== pid);
    G["/twin/discover"].profiles = G["/twin/discover"].profiles.filter((x: any) => x.id !== pid);
    G["/twin/saved"] = G["/twin/saved"].filter((x: any) => x.id !== pid);
    G["/twin/requests"].incoming = G["/twin/requests"].incoming.filter((x: any) => x.from.id !== pid);
  };
  mm = m(/^\/twin\/connections\/([^/]+)$/);
  if (mm && method === "DELETE") { G["/twin/connections"] = G["/twin/connections"].filter((x: any) => x.id !== mm![1]); return { ok: true }; }
  mm = m(/^\/twin\/block\/([^/]+)$/);
  if (mm) {
    if (method === "DELETE") { G["/twin/blocks"] = G["/twin/blocks"].filter((x: any) => x.id !== mm![1]); return { ok: true }; }
    const person = twinPeople().find((x) => x.id === mm![1]);
    dropPerson(mm[1]);
    G["/twin/blocks"].push({ id: mm[1], nickname: person?.nickname ?? "Someone", blocked_at: now() });
    return { ok: true };
  }
  if (p === "/twin/report") return { ok: true, message: "Thank you. Our team reviews every report. In the preview, nothing is sent." };
  if (p === "/twin/export") return { note: "In the app this downloads all your Twin data as JSON.", profile: T.profile };

  // ---- Women's Wellness (cycle) ----
  const Cy = G["/wellness/cycle"];
  if (p === "/wellness/cycle/enable") { Cy.enabled = true; return { ok: true }; }
  if (p === "/wellness/cycle/disable") { Cy.enabled = false; if (body.delete_data) { Cy.periods = []; Cy.logs = []; } return { ok: true }; }
  if (p === "/wellness/cycle/periods" && method === "POST") { const x = { id: uid(), notes: null, ...body }; Cy.periods.unshift(x); return x; }
  mm = m(/^\/wellness\/cycle\/periods\/([^/]+)$/);
  if (mm) {
    if (method === "DELETE") Cy.periods = Cy.periods.filter((x: any) => x.id !== mm![1]);
    else Object.assign(Cy.periods.find((x: any) => x.id === mm![1]) ?? {}, body);
    return { ok: true };
  }
  if (p === "/wellness/cycle/logs" && method === "POST") { const x = { id: uid(), ...body }; (Cy.logs ||= []).unshift(x); return x; }

  // ---------- EUNOIA 4.0 ----------
  if (p === "/moment/check") return { safety: detect(body.text) };
  if (p === "/inner-map/entries" && method === "POST") {
    const e = { id: uid(), created_at: now(), ...body };
    G["/inner-map/entries"].unshift(e); refreshPatterns();
    return { ...e, safety: detect(Object.values(body).filter((v) => typeof v === "string").join(" ")) };
  }
  mm = m(/^\/inner-map\/entries\/([^/]+)$/);
  if (mm) {
    const list = G["/inner-map/entries"];
    if (method === "DELETE") G["/inner-map/entries"] = list.filter((x: any) => x.id !== mm![1]);
    else Object.assign(list.find((x: any) => x.id === mm![1]) ?? {}, body);
    refreshPatterns();
    return { ok: true, ...(list.find((x: any) => x.id === mm![1]) ?? {}), safety: method === "PUT" ? detect(Object.values(body).filter((v) => typeof v === "string").join(" ")) : null };
  }
  if (p === "/inner-map" && method === "DELETE") { G["/inner-map/entries"] = []; G["/inner-map/patterns"].observations = []; refreshPatterns(); return { ok: true }; }
  if (p === "/inner-map/observations" && method === "POST") {
    const o = { id: uid(), text: body.text, source: "user", created_at: now() };
    G["/inner-map/patterns"].observations.unshift(o); return { ...o, safety: detect(body.text) };
  }
  mm = m(/^\/inner-map\/observations\/([^/]+)$/);
  if (mm) {
    const P = G["/inner-map/patterns"];
    if (method === "DELETE") P.observations = P.observations.filter((x: any) => x.id !== mm![1]);
    else Object.assign(P.observations.find((x: any) => x.id === mm![1]) ?? {}, { text: body.text });
    return { ok: true };
  }
  if (p === "/support-circle" && method === "POST") {
    const c = { id: uid(), ...body, relationship_label: G["/support-circle"].relationships[body.relationship] };
    G["/support-circle"].contacts.push(c); G["/plan"].suggestions.people = G["/support-circle"].contacts.filter((x: any) => x.in_plan).map((x: any) => x.name);
    return c;
  }
  mm = m(/^\/support-circle\/([^/]+)$/);
  if (mm) {
    const S = G["/support-circle"];
    if (method === "DELETE") S.contacts = S.contacts.filter((x: any) => x.id !== mm![1]);
    else Object.assign(S.contacts.find((x: any) => x.id === mm![1]) ?? {}, body, { relationship_label: S.relationships[body.relationship] });
    G["/plan"].suggestions.people = S.contacts.filter((x: any) => x.in_plan).map((x: any) => x.name);
    return { ok: true };
  }
  if (p === "/plan" && method === "PUT") { G["/plan"].data = body.data; G["/plan"].updated_at = now(); return { ok: true, data: body.data, safety: detect(Object.values(body.data).join(" ")) }; }
  if (p === "/plan" && method === "DELETE") { G["/plan"].data = {}; G["/plan"].updated_at = null; return { ok: true }; }
  mm = m(/^\/reflections\/weekly\/([^/]+)$/);
  if (mm) {
    if (method === "DELETE") G["/reflections/weekly"] = G["/reflections/weekly"].filter((x: any) => x.id !== mm![1]);
    else Object.assign(G["/reflections/weekly"].find((x: any) => x.id === mm![1]) ?? {}, { summary: body.summary });
    return { ok: true, safety: method === "PUT" ? detect(body.summary) : null };
  }

  if (method === "GET" && (STATUS[p] ?? 200) >= 400) throw new HttpError(STATUS[p], G[p]?.detail ?? "Not available.");
  if (method === "GET" && p === "/today" && PERSONAL) {
    G["/today"].personal = PERSONAL;
    // Same rule as the server: about 5 minutes a day -> offer the shorter version of the next core session.
    const pr = G["/today"].programme;
    if (pr?.state === "next" && pr.session?.type === "Core session" && (PERSONAL.daily_minutes ?? 15) <= 5 && [undefined, null, "continue"].includes(pr.adaptive?.action))
      pr.adaptive = { ...(pr.adaptive ?? {}), action: "offer_short", variant: "short", message: "You said you have about 5 minutes on most days, so here's the shorter version." };
  }
  if (method === "GET" && p in G) return q.toString() && `${p}?${qs}` in G ? G[`${p}?${qs}`] : G[p];
  if (method === "GET") throw new HttpError(404, "Not available in the preview.");
  return { ok: true };
}

export function installMockApi() {
  const real = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    if (!url.startsWith("/api")) return real(input, init);
    const method = (init?.method || "GET").toUpperCase();
    const body = init?.body ? JSON.parse(String(init.body)) : {};
    await new Promise((r) => setTimeout(r, 120));
    try {
      let data = structuredClone(handle(method, url.slice(4), body));
      if (wantsArabic(url.slice(4).split("?")[0])) data = localise(data);
      return new Response(JSON.stringify(data ?? null), { status: 200, headers: { "content-type": "application/json" } });
    } catch (e) {
      const status = e instanceof HttpError ? e.status : 500;
      return new Response(JSON.stringify({ detail: e instanceof Error ? e.message : "Error" }), { status, headers: { "content-type": "application/json" } });
    }
  };
}

export function signInAsDemo() {
  user = { ...demoUser };
}
