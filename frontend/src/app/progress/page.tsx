"use client";
import { t as tr } from "@/lib/i18n";
import { AppShell } from "@/components/AppShell";
import { TrendChart } from "@/components/Charts";
import Link from "next/link";
import { FEELINGS } from "@/components/today";
import { useState } from "react";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Badge, Button, ButtonLink, Card, Disclosure, ErrorState, Loading, Notice, PageHeader, ProgressBar, SectionHeading, TextLink, Textarea, cx } from "@/components/ui";
import { del, put } from "@/lib/api";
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
  const reflections = useApi<any[]>("/reflections/weekly");
  if (ov.loading) return <Loading label={tr("Loading your progress")} />;
  const m = ov.data?.measured;
  if (!m) return <ErrorState message={tr("We couldn't load your progress.")} onRetry={ov.reload} />;
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("How you’ve been doing.")} subtitle={tr("Just for you. No scores, and never compared with anyone.")} />
      <Overview j={journey.data} moods={moods.data ?? []} goals={m.goals} letters={letters.data} wrapped={wrapped.data} />
      <WeeklyReflections items={reflections.data ?? []} reload={reflections.reload} pathway={!!journey.data?.pathway} />

      <Disclosure summary={tr("More detail")} className="mt-2">
        <div className="flex flex-col gap-6 pt-1">
          <div className="grid grid-cols-3 gap-2">
            <Stat value={journey.data?.completed_sessions ?? 0} label={tr("Sessions completed")} />
            <Stat value={(acts.data ?? []).length} label={tr("Activities done")} />
            <Stat value={m.checkin_days_last_28} label={tr("Check-in days, last 4 weeks")} />
          </div>
          <FeelingCounts moods={moods.data ?? []} />
          <Notice>{ov.data.notes[0]}</Notice>
          <div>
            <h2 className="font-sans text-[16px] font-semibold">{tr("Questionnaire scores over time")}</h2>
            <p className="mb-3 mt-0.5 text-[14px] text-muted">{tr("Measured. Dashed lines show commonly used reference points, not diagnoses. A chart can't show recovery on its own.")}</p>
            {m.assessments.length === 0 ? <Card tone="quiet"><p className="text-[15px] text-ink-soft">{tr("Take a check-up to start tracking changes over time.")}</p><ButtonLink href="/assessments" size="sm" variant="secondary" className="mt-3">{tr("Check-ups")}</ButtonLink></Card> : (
              <div className="grid gap-3 md:grid-cols-2">
                {m.assessments.map((a: any) => (
                  <TrendChart key={a.instrument} title={`${a.name} (0–${a.max_score})`} points={a.points.map((p: any) => ({ label: p.date, value: p.total }))} domain={[0, a.max_score]} reference={THRESHOLDS[a.instrument]}
                    caption={a.change ? `${a.change.from} → ${a.change.to} (${a.change.delta > 0 ? "+" : ""}${a.change.delta}). ${a.change.reading}${a.change.meets_meaningful_change_threshold ? " This change meets a commonly used threshold for meaningful change." : ""}` : tr("Retake it in a couple of weeks to see change.")} />
                ))}
              </div>
            )}
          </div>
          <div>
            <h2 className="font-sans text-[16px] font-semibold">{tr("Detailed check-ins, weekly averages")}</h2>
            <p className="mb-3 mt-0.5 text-[14px] text-muted">{tr("Measured from your detailed check-ins.")}</p>
            <div className="grid gap-3 sm:grid-cols-2">
              {METRICS.map(([k, l]) => <TrendChart key={k} title={tr(l)} height={120} points={m.mood_weekly.map((w: any) => ({ label: w.week_start, value: w[k] }))} domain={[1, 10]} />)}
            </div>
          </div>
          <div>
            <h2 className="mb-3 font-sans text-[16px] font-semibold">{tr("Weekly report")}</h2>
            {weekly.error?.status === 402 ? <Card tone="quiet"><p className="mb-3 text-[15px] text-ink-soft">{weekly.error.message}</p><ButtonLink href="/billing" size="sm" variant="secondary">{tr("See plans")}</ButtonLink></Card>
              : weekly.data && <Report r={weekly.data} />}
          </div>
          <div>
            <h2 className="mb-3 font-sans text-[16px] font-semibold">{tr("Monthly report")}</h2>
            {monthly.error?.status === 402 ? <Card tone="quiet"><p className="mb-3 text-[15px] text-ink-soft">{monthly.error.message}</p><ButtonLink href="/billing" size="sm" variant="secondary">{tr("See Elite")}</ButtonLink></Card>
              : monthly.data && <Report r={monthly.data} />}
          </div>
        </div>
      </Disclosure>
    </div>
  );
}

function Report({ r }: { r: any }) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Card>
        <div className="mb-3 flex items-center gap-2"><h3 className="font-sans text-lg">{tr("Measured")}</h3><Badge>{tr("{start} to {end}", { start: r.period.start, end: r.period.end })}</Badge></div>
        <table className="w-full text-sm">
          <thead><tr className="text-start text-muted"><th className="font-normal">{tr("Metric")}</th><th className="font-normal">{tr("Average")}</th><th className="font-normal">{tr("Previous")}</th></tr></thead>
          <tbody>{r.measured.metrics.map((x: any) => <tr key={x.metric} className="border-t border-line"><td className="py-1.5">{x.label}</td><td>{x.average ?? "—"}</td><td>{x.previous_average ?? "—"}</td></tr>)}</tbody>
        </table>
        <p className="mt-3 text-sm text-ink-soft">{tr("{checkins} check-ins · {activities_completed} activities · {journal_entries} journal entries · {goals_completed} goals completed", { checkins: r.measured.checkins, activities_completed: r.measured.activities_completed, journal_entries: r.measured.journal_entries, goals_completed: r.measured.goals_completed })}</p>
      </Card>
      <Card>
        <div className="mb-3 flex items-center gap-2"><h3 className="font-sans text-lg">{tr("Observations")}</h3><Badge tone="amber">{tr("Interpretation")}</Badge></div>
        <p className="mb-3 text-xs text-muted">{r.interpretation.label}</p>
        {r.interpretation.observations.length ? <ul className="flex flex-col gap-2 text-sm text-ink-soft">{r.interpretation.observations.map((o: string) => <li key={o}>{o}</li>)}</ul>
          : <p className="text-sm text-ink-soft">{tr("No notable differences from the previous period.")}</p>}
        <p className="mt-3 text-xs text-muted">{r.interpretation.caveat}</p>
      </Card>
    </div>
  );
}

function Stat({ value, label }: { value: React.ReactNode; label: string }) {
  return <div className="rounded-2xl bg-beige p-3"><p className="font-display text-[24px] leading-none text-ink">{value}</p><p className="mt-1 text-[13px] leading-snug text-ink-soft">{label}</p></div>;
}

const last28 = () => { const t = new Date(); return Array.from({ length: 28 }, (_, i) => { const d = new Date(t); d.setDate(d.getDate() - 27 + i); return d.toISOString().slice(0, 10); }); };
const byDayOf = (moods: any[]) => { const b: Record<string, string> = {}; for (const e of moods) if (e.feeling) b[e.entry_date] = e.feeling; return b; };

function FeelingCounts({ moods }: { moods: any[] }) {
  const byDay = byDayOf(moods); const days = last28();
  const counts = FEELINGS.map((f) => ({ ...f, n: days.filter((d) => byDay[d] === f.key).length }));
  const max = Math.max(1, ...counts.map((c) => c.n));
  return (
    <div>
      <h2 className="font-sans text-[16px] font-semibold">{tr("How often you chose each feeling")}</h2>
      <ul className="mt-2 flex flex-col gap-2">
        {counts.map((c) => (
          <li key={c.key} className="grid grid-cols-[5.5rem_1fr_1.5rem] items-center gap-2 text-[14px] text-ink-soft">
            <span>{c.emoji} {c.label}</span>
            <span className="h-2 overflow-hidden rounded-full bg-beige"><span className="block h-full rounded-full bg-primary" style={{ width: `${(c.n / max) * 100}%` }} /></span>
            <span className="text-end tabular-nums">{c.n}</span>
          </li>))}
      </ul>
      <p className="mt-2 text-[13px] text-muted">{tr("Every feeling is valid. Fewer hard days doesn't have to mean anything, and more doesn't mean you're doing it wrong.")}</p>
    </div>
  );
}

function ArchiveList({ items, href, tone }: { items: any[]; href: string; tone: string }) {
  return (
    <ul className={cx("overflow-hidden rounded-[1.25rem]", tone)}>
      {items.map((x) => (
        <li key={x.month} className="border-t border-ink/10 first:border-t-0">
          <Link href={href} className="flex min-h-13 items-center justify-between px-4 py-3 text-[15px] text-ink hover:bg-ink/5"><span>{x.month_label ?? x.month}</span><span aria-hidden="true" className="rtl-flip text-muted">›</span></Link>
        </li>))}
    </ul>
  );
}

/* Progress shows five plain things: programme progress, check-in history, milestones, monthly letters and Wrapped.
   Numbers and charts live under "More detail". */
function Overview({ j, moods, goals, letters, wrapped }: { j: any; moods: any[]; goals: any; letters: any; wrapped: any }) {
  const byDay = byDayOf(moods); const days = last28();
  const checked = days.filter((d) => byDay[d]).length;
  const goalsDone = goals?.completed ?? goals?.done ?? null;
  const weeksDone = (j?.weeks ?? []).filter((w: any) => w.state === "done");
  const L = letters?.archive ?? [], W = wrapped?.archive ?? [];
  return (
    <>
      <section className="rounded-[1.25rem] bg-programme p-5" aria-labelledby="pp-h">
        <h2 id="pp-h" className="text-[13px] font-semibold font-sans text-ink-soft">{tr("Your programme")}</h2>
        {j ? (<>
          <p className="mt-1 font-display text-[20px] text-ink">{j.title}</p>
          <ProgressBar className="mt-3 bg-ink/10" value={j.completed_sessions} max={j.total_sessions} label={tr("Programme completed")} />
          <p className="mt-2 text-[14px] text-ink-soft">{tr("{completed_sessions} of {total_sessions} sessions · week {current_week} of {length_weeks}", { completed_sessions: j.completed_sessions, total_sessions: j.total_sessions, current_week: j.current_week, length_weeks: j.length_weeks })}</p>
          <TextLink href="/programmes">{tr("Open your programme")}</TextLink>
        </>) : (<>
          <p className="mt-1 text-[15px] text-ink-soft">{tr("You haven't started a programme. That's completely fine.")}</p>
          <TextLink href="/programmes">{tr("Explore programmes")}</TextLink>
        </>)}
      </section>

      <section className="rounded-[1.25rem] bg-surface p-5" aria-labelledby="ci-h">
        <h2 id="ci-h" className="font-sans text-[16px] font-semibold">{tr("Your check-ins")}</h2>
        <p className="mt-0.5 text-[14px] text-ink-soft">{checked ? tr("You checked in on {checked} of the last 28 days.", { checked: checked }) : tr("Your daily check-ins will appear here.")}</p>
        <div className="mt-3 grid grid-cols-7 gap-1.5" role="list" aria-label={tr("Check-ins, last 28 days")}>
          {days.map((d) => {
            const f = FEELINGS.find((x) => x.key === byDay[d]);
            const label = `${new Date(d).toLocaleDateString(undefined, { day: "numeric", month: "short" })}: ${f ? f.label : "no check-in"}`;
            return <span key={d} role="listitem" aria-label={label} title={label} className="grid aspect-square place-items-center rounded-lg bg-beige text-[18px]">{f ? <span aria-hidden="true">{f.emoji}</span> : <span aria-hidden="true" className="h-1 w-1 rounded-full bg-muted/60" />}</span>;
          })}
        </div>
        <p className="mt-2 text-[13px] text-muted">{tr("Oldest on the left, today at the end.")}</p>
      </section>

      <section className="rounded-[1.25rem] bg-surface p-5" aria-labelledby="ms-h">
        <h2 id="ms-h" className="font-sans text-[16px] font-semibold">{tr("Milestones")}</h2>
        <ul className="mt-1 flex flex-col text-[15px] text-ink-soft">
          {weeksDone.map((w: any) => <li key={w.week} className="border-t border-line py-2.5 first:border-t-0"><span aria-hidden="true" className="text-sage">✓ </span>{tr("Finished week {week}: {title}", { week: w.week, title: w.title })}</li>)}
          {goalsDone ? <li className="border-t border-line py-2.5 first:border-t-0"><span aria-hidden="true" className="text-sage">✓ </span>{goalsDone === 1 ? tr("1 goal completed") : tr("{n} goals completed", { n: goalsDone })}</li> : null}
          {!weeksDone.length && !goalsDone && <li className="py-2">{tr("Milestones will gather here as you go.")}</li>}
        </ul>
      </section>

      <section aria-labelledby="mr-h">
        <SectionHeading id="mr-h">{tr("Monthly reflections")}</SectionHeading>
        {L.length ? <ArchiveList items={L} href="/letters" tone="bg-editorial" /> : <p className="px-1 text-[15px] text-muted">{tr("At the end of each month, a short letter about your month appears here.")}</p>}
      </section>
      <section aria-labelledby="wr-h">
        <SectionHeading id="wr-h">{tr("EUNOIA Wrapped")}</SectionHeading>
        {W.length ? <ArchiveList items={W} href="/wrapped" tone="bg-surface" /> : <p className="px-1 text-[15px] text-muted">{tr("After your first full month, your Wrapped appears here.")}</p>}
      </section>
    </>
  );
}

function WeeklyReflections({ items, reload, pathway }: { items: any[]; reload: () => void; pathway: boolean }) {
  const [edit, setEdit] = useState<string | null>(null);
  const [text, setText] = useState("");
  const [safety, setSafety] = useState<any>(null);
  const shown = items.filter((r) => !r.skipped || r.summary);
  if (!pathway && !shown.length) return null;
  async function save(id: string) {
    const r = await put(`/reflections/weekly/${id}`, { summary: text });
    setSafety(r.safety); setEdit(null); reload();
  }
  async function remove(id: string) {
    if (!confirm(tr("Delete this weekly reflection? This can't be undone."))) return;
    await del(`/reflections/weekly/${id}`); reload();
  }
  return (
    <section id="reflections" aria-labelledby="wk-h" className="scroll-mt-20 rounded-[1.25rem] bg-surface p-5">
      <h2 id="wk-h" className="font-sans text-[16px] font-semibold">{tr("Weekly reflections")}</h2>
      <p className="mt-0.5 text-[14px] text-ink-soft">{tr("In your own words. Private, and yours to edit or delete.")}</p>
      {safety && <div className="mt-3"><SafetyPanel safety={safety} onDismiss={() => setSafety(null)} /></div>}
      {!shown.length ? <p className="mt-3 text-[15px] text-muted">{tr("At the end of each week of your pathway, your reflection appears here.")}</p> : (
        <ul className="mt-2 flex flex-col">
          {shown.map((r) => (
            <li key={r.id} className="border-t border-line py-3 first:border-t-0">
              <p className="text-[13px] text-muted">{tr("{pathway_name} · Week {week}", { pathway_name: r.pathway_name, week: r.week })}{r.week_title ? `: ${r.week_title}` : ""}</p>
              {edit === r.id ? (<>
                <label htmlFor={`s-${r.id}`} className="sr-only">{tr("Edit summary")}</label>
                <Textarea id={`s-${r.id}`} className="mt-2 min-h-32" value={text} maxLength={5000} onChange={(e) => setText(e.target.value)} />
                <div className="mt-2 flex gap-2"><Button size="sm" onClick={() => save(r.id)}>{tr("Save")}</Button><Button size="sm" variant="ghost" onClick={() => setEdit(null)}>{tr("Cancel")}</Button></div>
              </>) : (<>
                <p className="mt-1 whitespace-pre-line text-[15px] leading-relaxed text-ink">{r.summary || tr("You skipped this one. That's fine.")}</p>
                <div className="mt-1 flex gap-4 text-[14px]">
                  <button className="min-h-11 text-sage" onClick={() => { setEdit(r.id); setText(r.summary ?? ""); }}>{tr("Edit")}</button>
                  <button className="min-h-11 text-muted" onClick={() => remove(r.id)}>{tr("Delete")}</button>
                </div>
              </>)}
            </li>))}
        </ul>)}
      <TextLink href="/plan">{tr("My plan for staying well")}</TextLink>
    </section>
  );
}
