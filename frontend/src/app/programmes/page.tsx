"use client";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, ButtonLink, ErrorText, Field, Loading, Notice, Textarea, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Program() {
  return <AppShell><Suspense fallback={<Loading />}><ProgramInner /></Suspense></AppShell>;
}

const sessionHref = (id: string, s: any) => `/programmes/session?id=${id}&week=${s.week}&day=${s.day}`;

function ProgramInner() {
  const j = useApi<any>("/programmes/current/journey");
  const focus = useSearchParams().get("focus");
  const [library, setLibrary] = useState(!!focus);
  const [justStarted, setJustStarted] = useState(false);
  if (j.loading && !j.data) return <Loading />;
  if (!j.data || library)
    return <Library focus={focus} active={!!j.data} onBack={j.data ? () => setLibrary(false) : undefined} onStarted={() => { setJustStarted(true); setLibrary(false); j.reload(); }} />;
  return <Journey j={j.data} reload={j.reload} justStarted={justStarted} onLibrary={() => setLibrary(true)} />;
}

// ---------- the journey ----------

function Journey({ j, reload, justStarted, onLibrary }: { j: any; reload: () => void; justStarted: boolean; onLibrary: () => void }) {
  const n = j.next_session;
  const [open, setOpen] = useState<number>(n?.week ?? j.current_week);
  const [busy, setBusy] = useState(false);
  async function adjust(body: any) {
    if (body.action === "stop" && !confirm("Stop this programme? Everything you've completed is kept.")) return;
    setBusy(true);
    try { await post(`/programmes/${j.id}/adjust`, body); reload(); } finally { setBusy(false); }
  }
  const paused = j.status === "paused";
  return (
    <div className="flex flex-col gap-5 pb-4">
      {justStarted && <Notice tone="sage" title="Your programme is ready.">You&apos;ll always find it here, in the Program tab, and your next step is on Home.</Notice>}

      <header className="rise">
        <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">Your personal programme</p>
        <h1 className="mt-2 text-[34px] leading-tight">Your journey, one step at a time.</h1>
      </header>

      <section className="rounded-[1.4rem] bg-paper p-5" aria-label="Programme overview">
        <h2 className="font-display text-[24px] leading-snug">{j.title}</h2>
        {j.description && <p className="mt-1.5 text-[15px] text-ink-soft">{j.description}</p>}
        <p className="mt-3 text-[13px] text-muted">{j.length_weeks} weeks · Week {j.current_week} of {j.length_weeks}{j.kind ? ` · ${j.kind.split(".")[0]}` : ""}</p>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-beige" role="progressbar" aria-label="Programme completed" aria-valuenow={j.percent} aria-valuemin={0} aria-valuemax={100}>
          <div className="h-full rounded-full bg-sage transition-all" style={{ width: `${Math.max(j.percent, 2)}%` }} />
        </div>
        <div className="mt-2 flex justify-between text-[13px] text-ink-soft">
          <span>{j.percent}% completed</span>
          <span>{j.completed_sessions} of {j.total_sessions} sessions · {j.remaining_sessions} to go</span>
        </div>
      </section>

      {paused && (
        <Notice tone="amber" title="Your programme is paused.">
          Nothing is lost. <button className="underline" disabled={busy} onClick={() => adjust({ action: "resume" })}>Resume it</button> whenever you&apos;re ready.
        </Notice>
      )}

      {!paused && n && (
        <section className="rounded-[1.4rem] border border-sage/30 bg-beige/70 p-5" aria-label="Your next session">
          <div className="flex items-center justify-between">
            <p className="text-[12px] font-medium uppercase tracking-[0.14em] text-sage">{j.done_today ? "When you're ready" : "Your next session"}</p>
            <Badge tone="sage">{n.status === "in_progress" ? "Started" : "Ready"}</Badge>
          </div>
          {j.done_today && <p className="mt-2 text-[15px] text-ink-soft">You&apos;ve completed today&apos;s session. There&apos;s no need to do more today, but the next one is here if you&apos;d like it.</p>}
          <p className="mt-3 text-[13px] text-muted">Week {n.week} · {n.week_title}</p>
          <h2 className="mt-1 font-display text-[24px] leading-snug">{n.title}</h2>
          {n.summary && <p className="mt-1.5 line-clamp-3 text-[15px] text-ink-soft">{n.summary}</p>}
          <p className="mt-2 text-[13px] text-muted">{n.minutes_label} · {n.type}</p>
          <Link href={sessionHref(j.id, n)} className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full bg-cream px-5 text-[16px] font-medium text-forest">
            {n.status === "in_progress" ? "Continue session →" : j.done_today ? "Start the next session →" : "Begin today's session →"}
          </Link>
        </section>
      )}
      {!paused && !n && (
        <section className="rounded-[1.4rem] bg-beige/70 p-5">
          <h2 className="font-display text-[22px]">This week is complete.</h2>
          <p className="mt-1 text-[15px] text-ink-soft">The next week opens soon. You can revisit anything below in the meantime.</p>
        </section>
      )}

      <section aria-labelledby="journey-h">
        <h2 id="journey-h" className="mb-2 px-1 text-[12px] font-medium uppercase tracking-[0.14em] text-muted">Your journey</h2>
        <ol className="flex flex-col gap-2">
          {j.weeks.map((w: any) => (
            <li key={w.week} className="rounded-2xl bg-paper">
              <button onClick={() => setOpen(open === w.week ? 0 : w.week)} aria-expanded={open === w.week}
                className="flex min-h-14 w-full items-center gap-3 px-4 py-3 text-left">
                <WeekDot state={w.state} />
                <span className="min-w-0 flex-1">
                  <span className="block text-[15px] text-ink">Week {w.week} · {w.title}</span>
                  <span className="block text-[12px] text-muted">{w.state === "locked" ? `Opens in week ${w.week}` : `${w.done} of ${w.sessions.length} sessions`}</span>
                </span>
                <span aria-hidden="true" className={cx("text-muted transition-transform", open === w.week && "rotate-90")}>›</span>
              </button>
              {open === w.week && (
                <div className="px-4 pb-4">
                  <p className="text-[14px] text-ink-soft"><span className="text-muted">This week: </span>{w.objective}</p>
                  {w.intro && <p className="mt-1.5 text-[14px] text-muted">{w.intro}</p>}
                  <ul className="mt-3 flex flex-col">
                    {w.sessions.map((s: any) => (
                      <li key={s.day} className="flex min-h-12 items-center gap-3 border-t border-line py-2">
                        <span aria-hidden="true" className={cx("w-5 text-center", s.status === "done" ? "text-sage" : "text-muted")}>{s.status === "done" ? "✓" : s.status === "locked" ? "·" : s.next ? "◉" : "○"}</span>
                        <span className="min-w-0 flex-1"><span className="block truncate text-[14px] text-ink">{s.title}</span>
                          <span className="block text-[12px] text-muted">{s.type} · {s.minutes_label}</span></span>
                        {s.status === "done" ? <Link href={sessionHref(j.id, s)} className="text-[13px] text-muted underline-offset-2 hover:underline">Revisit</Link>
                          : s.status === "locked" ? <span className="text-[12px] text-muted">Later</span>
                          : !paused && <Link href={sessionHref(j.id, s)} className="text-[13px] text-sage">{s.status === "in_progress" ? "Continue" : "Start"}</Link>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </li>
          ))}
        </ol>
        <p className="mt-3 px-1 text-[13px] text-muted">Missed a day? That&apos;s fine. Sessions wait for you, and there are no streaks to keep.</p>
      </section>

      {j.professional_note && <Notice tone="amber">{j.professional_note}</Notice>}
      {j.personal_goals && <p className="px-1 text-[14px] text-ink-soft"><span className="text-muted">Your intention: </span>{j.personal_goals}</p>}

      <details className="rounded-2xl bg-paper/60 px-4 py-3 text-sm">
        <summary className="cursor-pointer text-ink-soft">Programme settings</summary>
        <div className="mt-3 flex flex-wrap gap-2">
          {paused ? <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "resume" })}>Resume</Button>
            : <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "pause" })}>Pause</Button>}
          {["light", "standard", "intensive"].filter((i) => i !== j.intensity).map((i) => (
            <Button key={i} size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "change_intensity", intensity: i })}>Switch to {i}</Button>))}
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "stop" })}>Stop programme</Button>
        </div>
        <p className="mt-3 text-[13px] text-muted">{j.kind ?? "Self-guided wellbeing programme. Educational, not clinical treatment."} If things feel heavy, <Link href="/help" className="underline">support is here</Link>.</p>
      </details>
      <button onClick={onLibrary} className="px-1 text-left text-sm text-sage">Explore other programmes →</button>
    </div>
  );
}

function WeekDot({ state }: { state: string }) {
  if (state === "done") return <span aria-label="Completed" className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-sage text-[13px] text-forest">✓</span>;
  if (state === "current") return <span aria-label="Current week" className="grid h-6 w-6 shrink-0 place-items-center rounded-full border-2 border-sage"><span className="h-2.5 w-2.5 rounded-full bg-sage" /></span>;
  return <span aria-label={state === "locked" ? "Later" : "Upcoming"} className={cx("h-6 w-6 shrink-0 rounded-full", state === "locked" ? "bg-beige" : "border-2 border-line")} />;
}

// ---------- the programme library ----------

function Library({ focus, active, onBack, onStarted }: { focus?: string | null; active: boolean; onBack?: () => void; onStarted: () => void }) {
  const rec = useApi<any>("/programmes/recommendations");
  const [pick, setPick] = useState<any>(null);
  const [usedFocus, setUsedFocus] = useState(false);
  if (rec.loading || !rec.data) return <Loading />;
  const r = rec.data;
  if (focus && !usedFocus && !pick) { const o = r.options.find((x: any) => x.focus === focus); if (o) { setUsedFocus(true); setPick(o); } }
  if (pick) return <Details o={pick} r={r} active={active} onBack={() => setPick(null)} onStarted={onStarted} />;
  return (
    <div className="flex flex-col gap-5 pb-4">
      {onBack && <button onClick={onBack} className="self-start text-sm text-muted">← Back to my programme</button>}
      <header className="rise">
        <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">Programmes</p>
        <h1 className="mt-2 text-[34px] leading-tight">{active ? "Other programmes" : "Let’s find a starting point."}</h1>
        <p className="mt-2 text-[16px] text-ink-soft">A programme is a gentle journey of short sessions, a few times a week, at your own pace. Choose whatever feels right. Nothing is assigned to you.</p>
      </header>
      {r.professional_support.length > 0 && <div className="flex flex-col gap-2">{r.professional_support.map((p: string) => <Notice key={p} tone={r.recent_safety_concern ? "alert" : "amber"}>{p}</Notice>)}</div>}
      <ul className="flex flex-col gap-3">
        {r.options.map((o: any) => (
          <li key={o.focus}>
            <button onClick={() => setPick(o)} className="w-full rounded-[1.4rem] bg-paper p-5 text-left transition-colors hover:bg-beige/60">
              <div className="flex items-center gap-2"><span className="font-display text-[20px] leading-snug">{o.short ?? o.name}</span>{o.recommended && <Badge tone="sage">Suggested</Badge>}</div>
              <p className="mt-1 text-[14px] text-ink-soft">{o.description}</p>
              {o.reasons.length > 0 && <p className="mt-2 text-[12px] text-muted">Why suggested: {o.reasons[0]}</p>}
              <p className="mt-3 text-[13px] text-sage">Learn more →</p>
            </button>
          </li>
        ))}
      </ul>
      <p className="px-1 text-[13px] text-muted">{r.note}</p>
    </div>
  );
}

function Details({ o, r, active, onBack, onStarted }: { o: any; r: any; active: boolean; onBack: () => void; onStarted: () => void }) {
  const [length, setLength] = useState<number | null>(null);
  const [intensity, setIntensity] = useState<string>(r.suggested_intensity);
  const [goals, setGoals] = useState("");
  const [ack, setAck] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const len = length ?? r.suggested_length;
  async function start() {
    setBusy(true); setError(null);
    try {
      await post("/programmes", { focus: o.focus, length_weeks: len, intensity, personal_goals: goals || null, acknowledged_professional_support: ack });
      onStarted();
    } catch (e) { setError(e instanceof ApiError ? e.message : "Couldn't start the programme."); } finally { setBusy(false); }
  }
  const per = { light: 3, standard: 5, intensive: 7 }[intensity] ?? 5;
  return (
    <div className="flex flex-col gap-5 pb-4">
      <button onClick={onBack} className="self-start text-sm text-muted">← All programmes</button>
      <header>
        <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">{o.kind?.startsWith("Self-guided wellbeing") ? "Self-guided wellbeing" : "Self-guided, with professional support"}</p>
        <h1 className="mt-2 text-[30px] leading-tight">{o.name}</h1>
        <p className="mt-2 text-[16px] text-ink-soft">{o.description}</p>
      </header>
      <section className="flex flex-col gap-4 rounded-[1.4rem] bg-paper p-5 text-[15px]">
        <div><h2 className="text-[12px] uppercase tracking-[0.14em] text-muted">Who it&apos;s for</h2><p className="mt-1 text-ink-soft">{o.for_whom}</p></div>
        <div><h2 className="text-[12px] uppercase tracking-[0.14em] text-muted">What to expect</h2><p className="mt-1 text-ink-soft">{o.expect}</p></div>
        <div><h2 className="text-[12px] uppercase tracking-[0.14em] text-muted">What it covers</h2>
          <ol className="mt-1 flex flex-col gap-0.5 text-ink-soft">{o.weekly_themes.map((t: string, i: number) => <li key={t}><span className="text-muted">Week {i + 1} · </span>{t}</li>)}</ol></div>
        <div><h2 className="text-[12px] uppercase tracking-[0.14em] text-muted">What kind of support this is</h2><p className="mt-1 text-ink-soft">{o.kind} It doesn&apos;t diagnose or cure anything. If you&apos;re struggling a lot, a doctor or counsellor can help alongside it.</p></div>
        {o.professional_note && <Notice tone="amber">{o.professional_note}</Notice>}
      </section>

      {active ? (
        <Notice>You already have a programme in progress. To start this one, finish or stop your current programme first, from Programme settings.</Notice>
      ) : r.allowed_lengths.length === 0 ? (
        <section className="rounded-[1.4rem] bg-paper p-5"><p className="mb-3 text-ink-soft">Personalised programmes are part of Premium and Elite.</p><ButtonLink href="/billing" size="sm">See plans</ButtonLink></section>
      ) : (
        <section className="flex flex-col gap-5 rounded-[1.4rem] bg-paper p-5">
          <fieldset><legend className="mb-2 text-sm font-medium">How long?</legend>
            <div className="flex flex-wrap gap-2">{[4, 8, 12, 24].map((L) => (
              <button key={L} disabled={!r.allowed_lengths.includes(L)} onClick={() => setLength(L)} aria-pressed={len === L}
                className={cx("min-h-11 rounded-full border px-4 text-sm disabled:opacity-40", len === L ? "border-cream bg-cream text-forest" : "border-line")}>
                {L} weeks{!r.allowed_lengths.includes(L) ? " · higher plan" : ""}</button>))}</div></fieldset>
          <fieldset><legend className="mb-2 text-sm font-medium">How often?</legend>
            <div className="flex flex-wrap gap-2">{[["light", "3 sessions a week"], ["standard", "5 a week"], ["intensive", "Every day"]].map(([k, l]) => (
              <button key={k} onClick={() => setIntensity(k)} aria-pressed={intensity === k} className={cx("min-h-11 rounded-full border px-4 text-sm", intensity === k ? "border-cream bg-cream text-forest" : "border-line")}>{l}</button>))}</div>
            <p className="mt-2 text-[13px] text-muted">About {per * (len ?? 8)} sessions of 5 to 20 minutes. You can change this later.</p></fieldset>
          <Field label="Your intention (optional)" htmlFor="goal"><Textarea id="goal" maxLength={1000} value={goals} onChange={(e) => setGoals(e.target.value)} placeholder="For example: be a little kinder to myself" /></Field>
          {r.recent_safety_concern && (
            <label className="flex gap-3 text-sm"><input type="checkbox" className="mt-1 accent-[#a3cbac]" checked={ack} onChange={(e) => setAck(e.target.checked)} />
              I have support from a person (for example a doctor, counsellor or someone I trust), and I&apos;ll use this programme alongside it.</label>)}
          <ErrorText error={error} />
          <Button onClick={start} loading={busy} disabled={!len} className="min-h-12 w-full bg-cream text-forest hover:bg-cream/90">Start this programme</Button>
        </section>
      )}
    </div>
  );
}
