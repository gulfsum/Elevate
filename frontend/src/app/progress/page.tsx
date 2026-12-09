"use client";
import { AppShell } from "@/components/AppShell";
import { TrendChart } from "@/components/Charts";
import { Badge, ButtonLink, Card, Loading, Notice, PageHeader } from "@/components/ui";
import { useApi } from "@/lib/useApi";

const METRICS: [string, string][] = [["mood", "Mood"], ["stress", "Stress"], ["energy", "Energy"], ["sleep_quality", "Sleep quality"], ["motivation", "Motivation"], ["anxiety", "Anxiety"]];
const THRESHOLDS: Record<string, { y: number; label: string } | undefined> = { phq9: { y: 10, label: "10" }, gad7: { y: 10, label: "10" }, pcl5: { y: 31, label: "31" } };

export default function Progress() {
  return <AppShell><ProgressInner /></AppShell>;
}

function ProgressInner() {
  const ov = useApi<any>("/progress/overview");
  const weekly = useApi<any>("/progress/weekly-report");
  const monthly = useApi<any>("/progress/monthly-report");
  if (ov.loading) return <Loading />;
  const m = ov.data?.measured;
  if (!m) return <p>Couldn't load progress.</p>;
  return (
    <div>
      <PageHeader eyebrow="Become stronger" title="Your progress" subtitle="Measured data first. Interpretations are labelled as such." />
      <Notice>{ov.data.notes[0]}</Notice>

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
