"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Button, ButtonLink, Chip, Disclosure, EmptyState, ErrorText, Field, Input, Loading, Notice, PageHeader, ProgressBar, Textarea, cx } from "@/components/ui";
import { MiniLink, sessionHref } from "@/components/today";
import { AdaptiveNote, ReviewBadge, TechniqueChip } from "@/components/healing";
import { ApiError, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Program() {
  return <AppShell><Suspense fallback={<Loading />}><ProgramInner /></Suspense></AppShell>;
}

const CATEGORY: Record<string, string> = {
  finding_yourself: "Self-worth", finding_calm: "Stress and worry", finding_way_back: "Mood and energy",
  understanding_past: "Feeling safe", letting_go: "Stress and worry", better_connections: "Relationships",
  self_esteem: "Confidence", anxiety: "Worry and stress", stress_burnout: "Worry and stress", low_mood: "Mood and emotions",
  emotional_regulation: "Mood and emotions", relationships: "Relationships", trauma_stabilisation: "Feeling safe",
};

function ProgramInner() {
  const j = useApi<any>("/programmes/current/journey");
  const focus = useSearchParams().get("focus");
  const [library, setLibrary] = useState(!!focus);
  const [justStarted, setJustStarted] = useState(false);
  if (j.loading && !j.data) return <Loading label={tr("Loading your programme")} />;
  if (!j.data || library)
    return <Library focus={focus} active={!!j.data} onBack={j.data ? () => setLibrary(false) : undefined} onStarted={() => { setJustStarted(true); setLibrary(false); j.reload(); }} />;
  return <Journey j={j.data} reload={j.reload} justStarted={justStarted} onLibrary={() => setLibrary(true)} />;
}

// ---------- the journey: the person's own programme, always first ----------

function Journey({ j, reload, justStarted, onLibrary }: { j: any; reload: () => void; justStarted: boolean; onLibrary: () => void }) {
  const n = j.next_session;
  const [busy, setBusy] = useState(false);
  async function adjust(body: any) {
    if (body.action === "stop" && !confirm(tr("Stop this programme? Everything you've completed is kept."))) return;
    setBusy(true);
    try { await post(`/programmes/${j.id}/adjust`, body); reload(); } finally { setBusy(false); }
  }
  const paused = j.status === "paused";
  const current = j.weeks.find((w: any) => w.week === (n?.week ?? j.current_week)) ?? j.weeks[0];
  const done = j.weeks.filter((w: any) => w.state === "done" && w.week !== current.week);
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("Your programme")} subtitle={tr("Your journey, one step at a time.")} />
      {justStarted && <Notice tone="sage" title={tr("Your programme is ready.")}>{tr("It lives here in Program, and your next step is always on Home.")}</Notice>}
      {j.adaptive && !paused && <AdaptiveNote a={j.adaptive} shortHref={n ? `${sessionHref(j.id, n)}&variant=short` : undefined} onPause={() => adjust({ action: "pause" })} />}

      <section className="rounded-[1.25rem] bg-programme p-5" aria-label={tr("Your programme")}>
        {j.letter && <p className="text-[13px] font-medium text-ink-soft">{tr("Pathway {letter} · {short}", { letter: j.letter, short: j.short })}</p>}
        <h2 className="font-display text-[22px] leading-snug text-ink">{j.title}</h2>
        <p className="mt-1 text-[14px] text-ink-soft">{tr("Week {current_week} of {length_weeks} · {completed_sessions} of {total_sessions} sessions done", { current_week: j.current_week, length_weeks: j.length_weeks, completed_sessions: j.completed_sessions, total_sessions: j.total_sessions })}</p>
        <ProgressBar className="mt-3 bg-ink/10" value={j.completed_sessions} max={j.total_sessions} label={tr("Programme completed")} />
        <p className="mt-1.5 text-[13px] text-ink-soft">{tr("{percent}% complete", { percent: j.percent })}</p>

        <div className="mt-4 border-t border-ink/10 pt-4">
          {paused ? (<>
            <p className="text-[16px] font-medium text-ink">{tr("Your programme is paused.")}</p>
            <p className="mt-1 text-[15px] text-ink-soft">{tr("Nothing is lost. Pick it up whenever you're ready.")}</p>
            <Button full className="mt-4" loading={busy} onClick={() => adjust({ action: "resume" })}>{tr("Resume programme")}</Button>
          </>) : n ? (<>
            <p className="text-[13px] font-medium uppercase tracking-[0.08em] text-ink-soft">{j.done_today ? tr("Today’s session is complete") : n.status === "in_progress" ? tr("Partway through") : tr("Today’s session")}</p>
            {j.done_today ? (<>
              <p className="mt-1 text-[15px] text-ink-soft">{tr("You made time for yourself today. Next time:")}{" "}<span className="text-ink">{n.title}</span>.</p>
              <ButtonLink href={sessionHref(j.id, n)} variant="secondary" full className="mt-4">{tr("Start the next session early")}</ButtonLink>
            </>) : (<>
              <h3 className="mt-1 font-display text-[21px] leading-snug text-ink">{n.title}</h3>
              <p className="mt-1 text-[14px] text-ink-soft">{n.minutes_label} · {tr(n.type)}</p>
              <ButtonLink href={sessionHref(j.id, n)} full className="mt-4">{n.status === "in_progress" ? tr("Continue session") : tr("Continue")}</ButtonLink>
            </>)}
          </>) : j.plan_limited && j.weeks.some((w: any) => w.state === "upgrade") ? (<>
            <p className="text-[16px] font-medium text-ink">{tr("You've finished week 1.")}</p>
            <p className="mt-1 text-[15px] text-ink-soft">{tr("The rest of this pathway is part of Premium. Everything you've done is kept, and Need a moment, your plan and your Inner Map stay free.")}</p>
            <ButtonLink href="/billing" variant="secondary" full className="mt-4">{tr("See plans")}</ButtonLink>
          </>) : (<>
            <p className="text-[16px] font-medium text-ink">{tr("This week is complete.")}</p>
            <p className="mt-1 text-[15px] text-ink-soft">{tr("The next week opens soon. There's nothing you need to do until then.")}</p>
          </>)}
        </div>
      </section>

      <section aria-labelledby="week-h" className="rounded-[1.25rem] bg-surface p-4">
        <h2 id="week-h" className="px-1 font-sans text-[16px] font-semibold text-ink">{tr("This week · Week {week}: {title}", { week: current.week, title: current.title })}</h2>
        {current.objective && <p className="mt-0.5 px-1 text-[14px] text-ink-soft">{current.objective}</p>}
        <SessionList j={j} w={current} paused={paused} />
      </section>

      {done.length > 0 && (
        <p className="px-1 text-[14px] text-ink-soft"><span aria-hidden="true" className="text-sage">✓ </span>
          {done.length === 1 ? tr("Week {week} complete: {title}.", { week: done[0].week, title: done[0].title }) : tr("Weeks {week}–{week2} complete.", { week: done[0].week, week2: done[done.length - 1].week })}</p>
      )}

      <Disclosure summary={tr("See all {length_weeks} weeks", { length_weeks: j.length_weeks })}>
        <ol className="flex flex-col">
          {j.weeks.map((w: any) => <WeekRow key={w.week} j={j} w={w} paused={paused} />)}
        </ol>
        <p className="mt-3 text-[13px] text-muted">{tr("Missed a day? That's fine. Sessions wait for you, and there are no streaks to keep.")}</p>
      </Disclosure>

      <Disclosure summary={tr("Programme settings")}>
        {j.personal_goals && <p className="mb-3 text-[15px] text-ink-soft"><span className="text-muted">{tr("Your intention:")}{" "}</span>{j.personal_goals}</p>}
        {j.pathway && <PathwayPrefs prefs={j.preferences ?? {}} busy={busy} onChange={(p) => adjust({ action: "preferences", ...p })} />}
        <div className="flex flex-wrap gap-2">
          {paused ? <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "resume" })}>{tr("Resume")}</Button>
            : <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "pause" })}>{tr("Take a break")}</Button>}
          {!j.pathway && ["light", "standard", "intensive"].filter((i) => i !== j.intensity).map((i) => (
            <Button key={i} size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "change_intensity", intensity: i })}>{tr("Switch to {i}", { i: i })}</Button>))}
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "stop" })}>{tr("Stop programme")}</Button>
        </div>
        {j.professional_note && <div className="mt-3"><Notice tone="amber">{j.professional_note}</Notice></div>}
        <p className="mt-3 text-[13px] text-muted">{j.kind ?? tr("Self-guided wellbeing programme. Educational, not clinical treatment.")}{" "}{tr("If things feel heavy,")}{" "}<Link href="/help" className="underline">{tr("support is here")}</Link>.</p>
      </Disclosure>

      <nav aria-label={tr("More for your programme")} className="overflow-hidden rounded-[1.25rem] bg-surface">
        {j.pathway && <MiniLink href="/progress#reflections" eyebrow={tr("In your own words")} text={tr("Weekly reflections")} />}
        {j.pathway && <MiniLink href="/plan" eyebrow={tr("What helps, in one place")} text={tr("My plan for staying well")} />}
        <MiniLink href="/library" eyebrow={tr("Exercises and short reads")} text={tr("Library")} />
        <MiniLink href="/assessments" eyebrow={tr("Recognised questionnaires")} text={tr("Check-ups")} />
      </nav>
      <Button variant="secondary" full onClick={onLibrary}>{tr("Explore programmes")}</Button>
    </div>
  );
}

function SessionList({ j, w, paused }: { j: any; w: any; paused: boolean }) {
  return (
    <ul className="mt-2 flex flex-col">
      {w.sessions.map((s: any) => {
        const state = s.status === "done" ? tr("Done") : s.status === "locked" ? tr("Later") : s.status === "upgrade" ? tr("Premium") : s.status === "revising" ? tr("Being revised") : s.status === "in_progress" ? tr("Started") : s.next ? tr("Next") : tr("Ready");
        const open = !["locked", "upgrade", "revising"].includes(s.status) && (s.status === "done" || !paused);
        const body = (<>
          <span aria-hidden="true" className={cx("grid h-7 w-7 shrink-0 place-items-center rounded-full text-[13px]",
            s.status === "done" ? "bg-primary text-primary-foreground" : s.next ? "border-2 border-primary text-sage" : "border border-border-strong/60 text-muted")}>{s.status === "done" ? "✓" : s.day}</span>
          <span className="min-w-0 flex-1"><span className="block truncate text-[15px] text-ink">{s.title}</span>
            <span className="block text-[13px] text-muted">{tr(s.type)} · {s.minutes_label}</span></span>
          <span className={cx("shrink-0 text-[13px]", s.next ? "font-semibold text-sage" : "text-muted")}>{state}</span>
        </>);
        return (
          <li key={s.day} className="border-t border-line first:border-t-0">
            {open ? <Link href={sessionHref(j.id, s)} className="flex min-h-14 items-center gap-3 rounded-xl px-1 py-2 hover:bg-beige">{body}</Link>
              : <div className="flex min-h-14 items-center gap-3 px-1 py-2 opacity-80">{body}</div>}
          </li>
        );
      })}
    </ul>
  );
}

function WeekRow({ j, w, paused }: { j: any; w: any; paused: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="border-t border-line first:border-t-0">
      <button onClick={() => setOpen(!open)} aria-expanded={open} className="flex min-h-14 w-full items-center gap-3 py-2 text-start">
        <WeekDot state={w.state} />
        <span className="min-w-0 flex-1">
          <span className="block text-[15px] text-ink">{tr("Week {week} · {title}", { week: w.week, title: w.title })}</span>
          <span className="block text-[13px] text-muted">{w.state === "done" ? tr("Complete") : w.state === "locked" ? tr("Opens later") : w.state === "upgrade" ? tr("Part of Premium") : `${w.done} of ${w.sessions.length} sessions`}</span>
        </span>
        <span aria-hidden="true" className={cx("rtl-flip text-muted transition-transform", open && "rotate-90")}>›</span>
      </button>
      {open && <div className="pb-3"><p className="text-[14px] text-ink-soft">{w.objective}</p><SessionList j={j} w={w} paused={paused} /></div>}
    </li>
  );
}

function WeekDot({ state }: { state: string }) {
  if (state === "done") return <span aria-label={tr("Complete")} className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-primary text-[12px] text-primary-foreground">✓</span>;
  if (state === "current") return <span aria-label={tr("Current week")} className="grid h-6 w-6 shrink-0 place-items-center rounded-full border-2 border-primary"><span className="h-2.5 w-2.5 rounded-full bg-primary" /></span>;
  return <span aria-label={state === "locked" ? tr("Later") : tr("Upcoming")} className="h-6 w-6 shrink-0 rounded-full border border-border-strong/60" />;
}

// ---------- the programme library: separate from the journey, searchable and grouped ----------

function Library({ focus, active, onBack, onStarted }: { focus?: string | null; active: boolean; onBack?: () => void; onStarted: () => void }) {
  const rec = useApi<any>("/programmes/recommendations");
  const [pick, setPick] = useState<any>(null);
  const [usedFocus, setUsedFocus] = useState(false);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState<string>("All");
  if (rec.loading || !rec.data) return <Loading label={tr("Loading programmes")} />;
  const r = rec.data;
  if (focus && !usedFocus && !pick) { const o = r.options.find((x: any) => x.focus === focus); if (o) { setUsedFocus(true); setPick(o); } }
  if (pick) return <Details o={pick} r={r} active={active} onBack={() => setPick(null)} onStarted={onStarted} />;
  const cats = ["All", ...Array.from(new Set(r.options.map((o: any) => CATEGORY[o.focus] ?? "Other"))) as string[]];
  const needle = q.trim().toLowerCase();
  const shown = r.options.filter((o: any) => (cat === "All" || (CATEGORY[o.focus] ?? "Other") === cat)
    && (!needle || [o.name, o.short, o.description, o.for_whom, ...(o.weekly_themes ?? [])].join(" ").toLowerCase().includes(needle)));
  return (
    <div className="flex flex-col gap-4 pb-4">
      {onBack && <button onClick={onBack} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("Your programme")}</button>}
      <PageHeader title={active ? tr("Explore programmes") : tr("Let’s find a starting point.")}
        subtitle={tr("Each programme is a path of short sessions, a few times a week, at your own pace. Nothing is assigned to you.")} />
      {r.professional_support.length > 0 && <div className="flex flex-col gap-2">{r.professional_support.map((p: string) => <Notice key={p} tone={r.recent_safety_concern ? "alert" : "amber"}>{p}</Notice>)}</div>}
      <Input type="search" aria-label={tr("Search programmes")} placeholder={tr("Search, for example “sleep” or “worry”")} value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 no-scrollbar" role="group" aria-label={tr("Categories")}>
        {cats.map((c) => <Chip key={c} selected={cat === c} onClick={() => setCat(c)}>{tr(c)}</Chip>)}
      </div>
      {shown.length === 0 ? <EmptyState title={tr("No programmes match")}>{tr("Try another word, or choose All.")}</EmptyState> : (
        <ul className="flex flex-col gap-3">
          {shown.map((o: any) => (
            <li key={o.focus}>
              <button onClick={() => setPick(o)} className="w-full rounded-[1.25rem] bg-surface p-5 text-start hover:bg-beige">
                <p className="text-[13px] text-muted">{o.letter ? tr("Pathway {letter} · ", { letter: o.letter }) : ""}{tr(CATEGORY[o.focus] ?? "Wellbeing")}{o.recommended ? tr(" · Suggested for you") : ""}</p>
                <p className="mt-0.5 font-display text-[20px] leading-snug text-ink">{o.pathway ? o.name : o.short ?? o.name}</p>
                <p className="mt-1 text-[15px] text-ink-soft">{o.pathway ? o.short : o.description}</p>
                <p className="mt-2 line-clamp-2 text-[14px] text-ink-soft"><span className="font-medium text-ink">{tr("For:")}{" "}</span>{o.for_whom}</p>
                <p className="mt-2 text-[13px] text-muted">{o.pathway ? tr("{length_weeks} weeks · 3 short sessions a week{v}", { length_weeks: o.length_weeks, v: o.free_weeks ? " · Week 1 free" : "" }) : "4 to 24 weeks"}{o.available === false ? tr(" · Opens after clinical review") : ""}</p>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="px-1 text-[13px] text-muted">{r.note}</p>
    </div>
  );
}

function Details(props: { o: any; r: any; active: boolean; onBack: () => void; onStarted: () => void }) {
  return props.o.pathway ? <PathwayDetails {...props} /> : <LegacyDetails {...props} />;
}

function PathwayPrefs({ prefs, busy, onChange }: { prefs: any; busy?: boolean; onChange: (p: any) => void }) {
  const Opt = ({ k, v, label }: { k: string; v: any; label: string }) => {
    const on = (prefs[k] ?? (k === "session_length" ? "standard" : k === "pace" ? "steady" : false)) === v;
    return <button disabled={busy} onClick={() => onChange({ [k]: v })} aria-pressed={on}
      className={cx("min-h-11 rounded-full border px-4 text-sm", on ? "border-primary bg-selected font-medium text-ink" : "border-border-strong/60 text-ink-soft")}>{label}</button>;
  };
  return (
    <div className="mb-4 flex flex-col gap-4">
      <fieldset><legend className="mb-2 text-sm font-medium text-ink">{tr("Session length")}</legend>
        <div className="flex flex-wrap gap-2"><Opt k="session_length" v="standard" label={tr("Full (10 to 20 min)")} /><Opt k="session_length" v="short" label={tr("Shorter (about 5 min)")} /></div></fieldset>
      <fieldset><legend className="mb-2 text-sm font-medium text-ink">{tr("Pace")}</legend>
        <div className="flex flex-wrap gap-2"><Opt k="pace" v="steady" label={tr("A week per week")} /><Opt k="pace" v="gentle" label={tr("Gentler: two weeks per week")} /></div></fieldset>
      <label className="flex min-h-11 items-start gap-3 text-[15px] text-ink-soft">
        <input type="checkbox" className="mt-1 h-5 w-5" disabled={busy} checked={!!prefs.reduce_body_focus} onChange={(e) => onChange({ reduce_body_focus: e.target.checked })} />{tr("Offer alternatives to body-focused exercises first")}</label>
    </div>
  );
}

function PathwayDetails({ o, r, active, onBack, onStarted }: { o: any; r: any; active: boolean; onBack: () => void; onStarted: () => void }) {
  const ov = useApi<any>(`/evidence/pathways/${o.focus}`);
  const [prefs, setPrefs] = useState<any>({ session_length: "standard", pace: "steady", reduce_body_focus: false });
  const [goals, setGoals] = useState("");
  const [ack, setAck] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  async function start() {
    setBusy(true); setError(null);
    try {
      await post("/programmes", { focus: o.focus, length_weeks: o.length_weeks, personal_goals: goals || null, acknowledged_professional_support: ack, ...prefs });
      onStarted();
    } catch (e) { setError(e instanceof ApiError ? e.message : tr("Couldn't start the pathway.")); } finally { setBusy(false); }
  }
  const weeks = ov.data?.weeks ?? o.weekly_themes.map((t: string, i: number) => ({ week: i + 1, title: t }));
  return (
    <div className="flex flex-col gap-5 pb-4">
      <button onClick={onBack} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("All programmes")}</button>
      <header>
        <p className="text-[13px] font-medium text-muted">{tr("Pathway {letter} · {length_weeks} weeks", { letter: o.letter, length_weeks: o.length_weeks })}</p>
        <h1 className="mt-1 text-[28px] leading-tight">{o.name}</h1>
        <p className="mt-2 text-[16px] text-ink-soft">{o.description}</p>
      </header>
      <section className="flex flex-col gap-4 rounded-[1.25rem] bg-surface p-5 text-[15px]">
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("Who it's for")}</h2><p className="mt-1 text-ink-soft">{o.for_whom}</p></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("What to expect")}</h2><p className="mt-1 text-ink-soft">{o.expect}</p></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("Week by week")}</h2>
          <ol className="mt-1 flex flex-col gap-2 text-ink-soft">{weeks.map((w: any) => (
            <li key={w.week}><span className="text-ink">{tr("Week {week} · {title}", { week: w.week, title: w.title })}</span>{w.objective && <span className="block text-[14px]">{w.objective}</span>}</li>))}</ol></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("What kind of support this is")}</h2><p className="mt-1 text-ink-soft">{o.kind}</p></div>
        {o.professional_note && <Notice tone="amber">{o.professional_note}</Notice>}
      </section>
      {ov.data && (
        <Disclosure summary={tr("Evidence and clinical review")}>
          <div className="flex flex-col gap-3 text-[14px] text-ink-soft">
            <div className="flex flex-wrap items-center gap-2"><ReviewBadge review={ov.data.weeks[0]?.review} /><span className="text-[13px]">{tr("Version {version}", { version: ov.data.version })}</span></div>
            <p>{tr("Every session names its technique and where it comes from. Techniques EUNOIA wrote itself are labelled as such, and no session is presented as clinically approved until a qualified clinician has reviewed it.")}</p>
            <ul className="flex flex-col">{ov.data.techniques.map((t: any) => (
              <li key={t.id} className="border-t border-line py-1 first:border-t-0"><span className="block text-ink">{t.name}</span>
                <span className="block text-[13px]">{t.origin_label}</span><TechniqueChip t={t} /></li>))}</ul>
          </div>
        </Disclosure>
      )}
      {active ? (
        <Notice>{tr("You already have a programme in progress. To start this one, finish or stop your current programme first, from Programme settings.")}</Notice>
      ) : o.available === false ? (
        <Notice tone="amber">{o.unavailable_reason}</Notice>
      ) : (
        <section className="flex flex-col gap-5 rounded-[1.25rem] bg-surface p-5">
          {o.free_weeks && <p className="text-[14px] text-ink-soft">{tr("Week 1 is free. The full pathway is part of Premium and Elite.")}</p>}
          <PathwayPrefs prefs={prefs} onChange={(p) => setPrefs({ ...prefs, ...p })} />
          <Field label={tr("Your intention (optional)")} htmlFor="goal"><Textarea id="goal" maxLength={1000} value={goals} onChange={(e) => setGoals(e.target.value)} placeholder={tr("For example: be a little kinder to myself")} /></Field>
          {r.recent_safety_concern && (
            <label className="flex gap-3 text-sm"><input type="checkbox" className="mt-1" checked={ack} onChange={(e) => setAck(e.target.checked)} />{tr("I have support from a person (for example a doctor, counsellor or someone I trust), and I'll use this pathway alongside it.")}</label>)}
          <ErrorText error={error} />
          <Button onClick={start} loading={busy} full>{tr("Start this pathway")}</Button>
        </section>
      )}
    </div>
  );
}

function LegacyDetails({ o, r, active, onBack, onStarted }: { o: any; r: any; active: boolean; onBack: () => void; onStarted: () => void }) {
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
    } catch (e) { setError(e instanceof ApiError ? e.message : tr("Couldn't start the programme.")); } finally { setBusy(false); }
  }
  const per = { light: 3, standard: 5, intensive: 7 }[intensity] ?? 5;
  return (
    <div className="flex flex-col gap-5 pb-4">
      <button onClick={onBack} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("All programmes")}</button>
      <header>
        <p className="text-[13px] font-medium text-muted">{o.kind?.startsWith("Self-guided wellbeing") ? tr("Self-guided wellbeing") : tr("Self-guided, with professional support")}</p>
        <h1 className="mt-1 text-[28px] leading-tight">{o.name}</h1>
        <p className="mt-2 text-[16px] text-ink-soft">{o.description}</p>
      </header>
      <section className="flex flex-col gap-4 rounded-[1.25rem] bg-surface p-5 text-[15px]">
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("Who it's for")}</h2><p className="mt-1 text-ink-soft">{o.for_whom}</p></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("What to expect")}</h2><p className="mt-1 text-ink-soft">{o.expect}</p></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("What it covers")}</h2>
          <ol className="mt-1 flex flex-col gap-0.5 text-ink-soft">{o.weekly_themes.map((t: string, i: number) => <li key={t}><span className="text-muted">{tr("Week {n} ·", { n: i + 1 })}{" "}</span>{t}</li>)}</ol></div>
        <div><h2 className="font-sans text-[14px] font-semibold text-ink">{tr("What kind of support this is")}</h2><p className="mt-1 text-ink-soft">{tr("{kind} It doesn't diagnose or cure anything. If you're struggling a lot, a doctor or counsellor can help alongside it.", { kind: o.kind })}</p></div>
        {o.professional_note && <Notice tone="amber">{o.professional_note}</Notice>}
      </section>

      {active ? (
        <Notice>{tr("You already have a programme in progress. To start this one, finish or stop your current programme first, from Programme settings.")}</Notice>
      ) : r.allowed_lengths.length === 0 ? (
        <section className="rounded-[1.25rem] bg-surface p-5"><p className="mb-3 text-ink-soft">{tr("Personalised programmes are part of Premium and Elite.")}</p><ButtonLink href="/billing" size="sm">{tr("See plans")}</ButtonLink></section>
      ) : (
        <section className="flex flex-col gap-5 rounded-[1.25rem] bg-surface p-5">
          <fieldset><legend className="mb-2 text-sm font-medium">{tr("How long?")}</legend>
            <div className="flex flex-wrap gap-2">{[4, 8, 12, 24].map((L) => (
              <button key={L} disabled={!r.allowed_lengths.includes(L)} onClick={() => setLength(L)} aria-pressed={len === L}
                className={cx("min-h-11 rounded-full border px-4 text-sm disabled:opacity-40", len === L ? "border-primary bg-selected font-medium text-ink" : "border-border-strong/60 text-ink-soft")}>
                {tr("{L} weeks", { L: L })}{!r.allowed_lengths.includes(L) ? tr(" · higher plan") : ""}</button>))}</div></fieldset>
          <fieldset><legend className="mb-2 text-sm font-medium">{tr("How often?")}</legend>
            <div className="flex flex-wrap gap-2">{[["light", "3 sessions a week"], ["standard", "5 a week"], ["intensive", tr("Every day")]].map(([k, l]) => (
              <button key={k} onClick={() => setIntensity(k)} aria-pressed={intensity === k} className={cx("min-h-11 rounded-full border px-4 text-sm", intensity === k ? "border-primary bg-selected font-medium text-ink" : "border-border-strong/60 text-ink-soft")}>{l}</button>))}</div>
            <p className="mt-2 text-[13px] text-muted">{tr("About")}{" "}{per * (len ?? 8)}{" "}{tr("sessions of 5 to 20 minutes. You can change this later.")}</p></fieldset>
          <Field label={tr("Your intention (optional)")} htmlFor="goal"><Textarea id="goal" maxLength={1000} value={goals} onChange={(e) => setGoals(e.target.value)} placeholder={tr("For example: be a little kinder to myself")} /></Field>
          {r.recent_safety_concern && (
            <label className="flex gap-3 text-sm"><input type="checkbox" className="mt-1" checked={ack} onChange={(e) => setAck(e.target.checked)} />{tr("I have support from a person (for example a doctor, counsellor or someone I trust), and I'll use this programme alongside it.")}</label>)}
          <ErrorText error={error} />
          <Button onClick={start} loading={busy} disabled={!len} full>{tr("Start this programme")}</Button>
        </section>
      )}
    </div>
  );
}
