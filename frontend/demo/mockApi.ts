/**
 * In-browser stand-in for the Elevate API, used only by the clickable preview.
 * GET responses were recorded from the real backend for a seeded demo account (fixtures.json).
 * Writes are kept in memory for the session; nothing leaves the browser.
 */
import fx from "./fixtures.json";

const F: any = structuredClone(fx);
const G: Record<string, any> = Object.fromEntries(Object.entries(F.gets).map(([k, v]: any) => [k, v.body]));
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
function detect(text?: string | null) {
  if (!text) return null;
  const t = text.replace(/[’‘]/g, "'").replace(/\s+/g, " ");
  let level = "none";
  for (const [, lvl, pats] of RULES)
    for (const p of pats)
      for (const m of t.matchAll(p)) {
        const hit = NEG.test(t.slice(Math.max(0, (m.index ?? 0) - 30), m.index)) ? "check_in" : lvl;
        if (LEVELS.indexOf(hit) > LEVELS.indexOf(level)) level = hit;
      }
  return level === "none" ? null : F.safety[level];
}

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

// ---------- request handler ----------
function handle(method: string, path: string, body: any): any {
  const [p, qs = ""] = path.split("?");
  const q = new URLSearchParams(qs);
  const m = (re: RegExp) => p.match(re);

  if (p === "/health") return { status: "ok" };
  if (p === "/subscriptions/plans" || p.startsWith("/safety/resources")) return G[p] ?? G["/safety/resources"];
  if (p === "/auth/login") { user = { ...demoUser }; return user; }
  if (p === "/auth/register") { user = { ...demoUser, display_name: body.display_name || "Layla", email: body.email, onboarding_completed: false }; return user; }
  if (p === "/auth/logout") { user = null; return { ok: true }; }
  if (p === "/auth/refresh") { if (!user) throw new HttpError(401, "Please sign in."); return user; }
  if (p === "/safety/self-report") return { safety: F.safety.urgent };
  if (!user) throw new HttpError(401, "Please sign in.");

  if (p === "/auth/me") return user;
  if (p === "/users/onboarding") { user = { ...user, display_name: body.display_name, onboarding_completed: true }; G["/users/me"] = { ...G["/users/me"], ...body, ...user }; return G["/users/me"]; }
  if (p === "/users/me" && method === "PATCH") { G["/users/me"] = { ...G["/users/me"], ...body }; user = { ...user, ...body }; return G["/users/me"]; }
  if (p === "/users/consents") { Object.assign(G["/users/me"].consents, body.consents ?? body); return G["/users/me"].consents; }
  if (p === "/users/me/export") return { note: "In the real app this downloads all your data as JSON.", profile: G["/users/me"] };
  if (p === "/users/me/delete" || p === "/auth/change-password") throw new HttpError(400, "This is turned off in the preview.");
  if (p.startsWith("/subscriptions/") && method === "POST") throw new HttpError(400, "Payments are turned off in the preview. In the real app this opens Stripe checkout (in-app purchase on iPhone).");

  // mood
  if (p === "/mood" && method === "POST") {
    const e = { id: uid(), entry_date: now().slice(0, 10), created_at: now(), ...body };
    G["/mood/today"].entries.unshift(e);
    return { entry: e, safety: detect(body.note) };
  }
  // journal
  if (p === "/journal" && method === "GET") return q.get("tag") ? G["/journal"].filter((e: any) => e.tags?.includes(q.get("tag"))) : G["/journal"];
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
  let mm = m(/^\/assessments\/sessions\/([^/]+)\/(answer|back|safety-check|complete|abandon)$/);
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
  if (m(/^\/programmes\/[^/]+\/adjust$/)) { Object.assign(G["/programmes/current"], body); return G["/programmes/current"]; }
  if (p === "/programmes" && method === "POST") throw new HttpError(409, "You already have an active programme. Pause or finish it first.");
  if (p === "/programmes/goals/all" && method === "POST") {
    const g = { id: uid(), title: body.title, target_date: body.target_date ?? null, status: "active", completed_at: null };
    G[p].unshift(g); return g;
  }
  mm = m(/^\/programmes\/goals\/all\/([^/]+)$/);
  if (mm) { const g = G["/programmes/goals/all"].find((x: any) => x.id === mm![1]); Object.assign(g, body, body.status === "completed" ? { completed_at: now() } : {}); return g; }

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
      const data = structuredClone(handle(method, url.slice(4), body));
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
