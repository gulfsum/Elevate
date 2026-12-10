"use client";
import { AppShell } from "@/components/AppShell";
import { TrendChart } from "@/components/Charts";
import Link from "next/link";
import { FEELINGS } from "@/components/today";
import { Badge, ButtonLink, Card, Loading, Notice } from "@/components/ui";
import { useApi } from "@/lib/useApi";

const METRICS: [string, string][] = [["mood", "Mood"], ["stress", "Stress"], ["energy", "Energy"], ["sleep_quality", "Sleep quality"], ["motivation", "Motivation"], ["anxiety", "Anxiety"]];
const THRESHOLDS: Record<string, { y: number; label: string } | undefined> = { phq9: { y: 10, label: "10" }, gad7: { y: 10, label: "10" }, pcl5: { y: 31, label: "31" } };

export default function Progress() {
  return <AppShell><ProgressInner /></AppShell>;
}

function ProgressInner() {
  const ov = useApi<any>("/progress/overview");
  const journey = useApi<any>("/programmes/current/journey");
  const moods = useApi<any[]>("/mood");
  const acts = useApi<any[]>("/activities/completed");
  const letters = useApi<any>("/letters");
  const wrapped = useApi<any>("/wrapped");
  const weekly = useApi<any>("/progress/weekly-report");
  const monthly = useApi<any>("/progress/monthly-report");
  if (ov.loading) return <Loading />;
  const m = ov.data?.measured;
  if (!m) return <p>Couldn't load progress.</p>;
  return (
    <div>
      <header className="rise pt-2">
        <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">Progress</p>
        <h1 className="mt-2 text-[34px] leading-tight">How you&apos;ve been doing.</h1>
        <p className="mt-2 text-[16px] text-ink-soft">A personal picture of your journey. It isn&apos;t a score, and it&apos;s never compared with anyone else.</p>
      </header>
      <Overview j={journey.data} moods={moods.data ?? []} acts={acts.data ?? []} goals={m.goals} letters={letters.data} wrapped={wrapped.data} />

      <details className="mt-8 rounded-2xl bg-paper/60 px-4 py-3">
      <summary className="cursor-pointer text-[15px] text-ink-soft">Explore your progress in more detail</summary>
      <div className="mt-4"><Notice>{ov.data.notes[0]}</Notice></div>

      <h2 className="mb-1 mt-10 text-2xl">Questionnaire scores over time</h2>
      <p className="mb-4 text-sm text-muted">Measured. Dashed lines show commonly used reference points, not diagnoses.</p>
      {m.assessments.length === 0 ? <Card><p className="text-ink-soft">Take a screening to start tracking changes over time.</p><ButtonLink href="/assessments" size="sm" className="mt-3">Assessments</ButtonLink></Card> : (
        <div className="grid gap-4 md:grid-cols-2">
          {m.assessments.map((a: any) => (
            <div key={a.instrument}>
              <TrendChart title={`${a.name} (0–${a.max_score})`} points={a.points.map((p: any) => ({ label: p.date, value: p.total }))} domain={[0, a.max_score]} reference={THRESHOLDS[a.instrument]}
                caption={a.change ? `${a.change.from} → ${a.change.to} (${a.change.delta > 0 ? "+" : ""}${a.change.delta}). ${a.change.reading}${a.change.meets_meaningful_change_threshold ? " This change meets a commonly used threshold for meaningful change." : ""}` : "Retake it in a couple of weeks to see change."} />
            </div>
          ))}
        </div>
      )}

      <h2 className="mb-1 mt-10 text-2xl">Daily check-ins, weekly averages</h2>
      <p className="mb-4 text-sm text-muted">Measured. {m.checkin_days_last_28} check-in days in the last four weeks.</p>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {METRICS.map(([k, l]) => <TrendChart key={k} title={l} height={120} points={m.mood_weekly.map((w: any) => ({ label: w.week_start, value: w[k] }))} domain={[1, 10]} />)}
      </div>

      <h2 className="mb-4 mt-10 text-2xl">Weekly report</h2>
      {weekly.error?.status === 402 ? <Card><p className="mb-3 text-ink-soft">{weekly.error.message}</p><ButtonLink href="/billing" size="sm">See plans</ButtonLink></Card>
        : weekly.data && <Report r={weekly.data} />}

      <h2 className="mb-4 mt-10 text-2xl">Monthly report</h2>
      {monthly.error?.status === 402 ? <Card><p className="mb-3 text-ink-soft">{monthly.error.message}</p><ButtonLink href="/billing" size="sm" variant="secondary">See Elite</ButtonLink></Card>
        : monthly.data && <Report r={monthly.data} />}
      </details>
    </div>
  );
}

function Report({ r }: { r: any }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <div className="mb-3 flex items-center gap-2"><h3 className="text-lg">Measured</h3><Badge>{r.period.start} to {r.period.end}</Badge></div>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-muted"><th className="font-normal">Metric</th><th className="font-normal">Average</th><th className="font-normal">Previous</th></tr></thead>
          <tbody>{r.measured.metrics.map((x: any) => <tr key={x.metric} className="border-t border-line"><td className="py-1.5">{x.label}</td><td>{x.average ?? "—"}</td><td>{x.previous_average ?? "—"}</td></tr>)}</tbody>
        </table>
        <p className="mt-3 text-sm text-ink-soft">{r.measured.checkins} check-ins · {r.measured.activities_completed} activities · {r.measured.journal_entries} journal entries · {r.measured.goals_completed} goals completed</p>
      </Card>
      <Card>
        <div className="mb-3 flex items-center gap-2"><h3 className="text-lg">Observations</h3><Badge tone="amber">Interpretation</Badge></div>
        <p className="mb-3 text-xs text-muted">{r.interpretation.label}</p>
        {r.interpretation.observations.length ? <ul className="flex flex-col gap-2 text-sm text-ink-soft">{r.interpretation.observations.map((o: string) => <li key={o}>{o}</li>)}</ul>
          : <p className="text-sm text-ink-soft">No notable differences from the previous period.</p>}
        <p className="mt-3 text-xs text-muted">{r.interpretation.caveat}</p>
      </Card>
    </div>
  );
}

function Stat({ value, label }: { value: React.ReactNode; label: string }) {
  return <div className="rounded-2xl bg-paper p-4"><p className="font-display text-[28px] leading-none text-ink">{value}</p><p className="mt-1.5 text-[13px] text-muted">{label}</p></div>;
}

function Overview({ j, moods, acts, goals, letters, wrapped }: { j: any; moods: any[]; acts: any[]; goals: any; letters: any; wrapped: any }) {
  // Last 28 days of one-tap check-ins, newest last. Feelings are shown by emoji and name, never colour alone.
  const today = new Date();
  const byDay: Record<string, string> = {};
  for (const e of moods) if (e.feeling) byDay[e.entry_date] = e.feeling;
  const days = Array.from({ length: 28 }, (_, i) => { const d = new Date(today); d.setDate(d.getDate() - 27 + i); return d.toISOString().slice(0, 10); });
  const counts = FEELINGS.map((f) => ({ ...f, n: days.filter((d) => byDay[d] === f.key).length }));
  const max = Math.max(1, ...counts.map((c) => c.n));
  const checked = days.filter((d) => byDay[d]).length;
  const goalsDone = goals?.completed ?? goals?.done ?? null;
  return (
    <div className="mt-6 flex flex-col gap-4">
      <section className="rounded-[1.4rem] bg-paper p-5" aria-label="Your programme">
        <p className="text-[12px] uppercase tracking-[0.14em] text-muted">Your programme</p>
        {j ? (<>
          <h2 className="mt-1 font-display text-[22px]">{j.title}</h2>
          <div className="mt-3 h-2 overflow-hidden rounded-full bg-beige" role="progressbar" aria-label="Programme completed" aria-valuenow={j.percent} aria-valuemin={0} aria-valuemax={100}>
            <div className="h-full rounded-full bg-sage" style={{ width: `${Math.max(j.percent, 2)}%` }} /></div>
          <p className="mt-2 text-[13px] text-ink-soft">{j.percent}% · {j.completed_sessions} of {j.total_sessions} sessions · week {j.current_week} of {j.length_weeks}</p>
          <Link href="/programmes" className="mt-3 inline-flex text-sm text-sage">Open your programme →</Link>
        </>) : (<>
          <p className="mt-1 text-[15px] text-ink-soft">You haven&apos;t started a programme. That&apos;s completely fine.</p>
          <Link href="/programmes" className="mt-2 inline-flex text-sm text-sage">Explore programmes →</Link>
        </>)}
      </section>

      <div className="grid grid-cols-3 gap-3">
        <Stat value={j?.completed_sessions ?? 0} label="Sessions completed" />
        <Stat value={acts.length} label="Activities done" />
        <Stat value={checked} label="Check-ins, last 4 weeks" />
      </div>

      <section className="rounded-[1.4rem] bg-paper p-5" aria-labelledby="ci-h">
        <h2 id="ci-h" className="font-sans text-[16px] font-medium">Your check-ins, last 4 weeks</h2>
        <div className="mt-3 grid grid-cols-7 gap-1.5" role="img" aria-label={`Check-ins on ${checked} of the last 28 days`}>
          {days.map((d) => {
            const f = FEELINGS.find((x) => x.key === byDay[d]);
            const label = `${new Date(d).toLocaleDateString(undefined, { day: "numeric", month: "short" })}: ${f ? f.label : "no check-in"}`;
            return <span key={d} title={label} className="grid aspect-square place-items-center rounded-lg bg-beige/60 text-[18px]">{f ? f.emoji : <span className="h-1 w-1 rounded-full bg-muted/50" />}</span>;
          })}
        </div>
        <ul className="mt-4 flex flex-col gap-2" aria-label="How often you chose each feeling">
          {counts.map((c) => (
            <li key={c.key} className="grid grid-cols-[5.5rem_1fr_1.5rem] items-center gap-2 text-[13px] text-ink-soft">
              <span>{c.emoji} {c.label}</span>
              <span className="h-2 overflow-hidden rounded-full bg-beige"><span className="block h-full rounded-full bg-sage" style={{ width: `${(c.n / max) * 100}%` }} /></span>
              <span className="text-right">{c.n}</span>
            </li>))}
        </ul>
        <p className="mt-3 text-[12px] text-muted">Every feeling is valid. Fewer hard days doesn&apos;t have to mean anything, and more doesn&apos;t mean you&apos;re doing it wrong.</p>
      </section>

      <section className="rounded-[1.4rem] bg-paper p-5" aria-labelledby="ms-h">
        <h2 id="ms-h" className="font-sans text-[16px] font-medium">Milestones and reflections</h2>
        <ul className="mt-2 flex flex-col text-[15px]">
          {j && j.weeks.filter((w: any) => w.state === "done").map((w: any) => <li key={w.week} className="border-t border-line py-2.5 first:border-t-0">✓ Finished week {w.week}: {w.title}</li>)}
          {goalsDone ? <li className="border-t border-line py-2.5 first:border-t-0">✓ {goalsDone} {goalsDone === 1 ? "goal" : "goals"} completed</li> : null}
          {(letters?.archive ?? []).map((l: any) => <li key={l.month} className="border-t border-line py-2.5 first:border-t-0"><Link href="/letters" className="flex justify-between"><span>A letter to myself · {l.month_label ?? l.month}</span><span className="text-muted">›</span></Link></li>)}
          {(wrapped?.archive ?? []).map((w: any) => <li key={w.month} className="border-t border-line py-2.5 first:border-t-0"><Link href="/wrapped" className="flex justify-between"><span>EUNOIA Wrapped · {w.month_label ?? w.month}</span><span className="text-muted">›</span></Link></li>)}
          {!(j?.weeks ?? []).some((w: any) => w.state === "done") && !goalsDone && !(letters?.archive ?? []).length && !(wrapped?.archive ?? []).length && <li className="py-2 text-ink-soft">Milestones will gather here as you go.</li>}
        </ul>
      </section>
    </div>
  );
}
