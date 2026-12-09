"use client";
import Link from "next/link";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { TrendChart } from "@/components/Charts";
import { Badge, Button, ButtonLink, Card, Input, ProgressBar } from "@/components/ui";
import { patch, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/useApi";
import type { Activity } from "@/lib/types";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export default function Dashboard() {
  return <AppShell><DashboardInner /></AppShell>;
}

function DashboardInner() {
  const { user } = useAuth();
  const mood = useApi<{ entries: any[]; limit: number }>("/mood/today");
  const today = useApi<any>("/programmes/current/today");
  const overview = useApi<any>("/progress/overview");
  const goals = useApi<any[]>("/programmes/goals/all");
  const catalog = useApi<any[]>("/assessments/catalog");
  const [goal, setGoal] = useState("");

  const weekly = overview.data?.measured.mood_weekly ?? [];
  const lastWeeks = weekly.slice(-6).map((w: any) => ({ label: w.week_start, value: w.mood }));
  const due = (catalog.data ?? []).filter((c) => c.reassessment_due && c.enabled && c.included_in_plan);
  const neverTaken = (catalog.data ?? []).filter((c) => c.validated && !c.last_completed_at && c.enabled && c.included_in_plan);
  const prog = overview.data?.measured.programme;

  async function addGoal(e: React.FormEvent) {
    e.preventDefault();
    if (!goal.trim()) return;
    await post("/programmes/goals/all", { title: goal.trim() });
    setGoal("");
    goals.reload();
  }

  return (
    <div className="fade-in">
      <header className="mb-8">
        <p className="text-sm text-muted">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
        <h1 className="mt-1 text-4xl text-ink">{greeting()}, {user?.display_name}.</h1>
      </header>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between"><h2 className="text-xl">Today's check-in</h2>
            {mood.data && mood.data.entries.length > 0 && <Badge tone="sage">Done</Badge>}</div>
          {mood.data && mood.data.entries.length > 0 ? (
            <div className="text-ink-soft">
              <p>Mood {mood.data.entries.at(-1).mood}/10 · Stress {mood.data.entries.at(-1).stress}/10 · Energy {mood.data.entries.at(-1).energy}/10</p>
              <p className="mt-2 text-sm text-muted">Thank you for checking in. Small, regular check-ins make patterns easier to see.</p>
            </div>
          ) : (
            <div><p className="mb-4 text-ink-soft">How are you, really? It takes under a minute.</p><ButtonLink href="/check-in">Check in</ButtonLink></div>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-xl">Today's activity</h2>
          {today.data?.activities?.length ? (
            <div>
              <p className="text-xs uppercase tracking-wider text-sage">{today.data.focus_name} · Week {today.data.week}</p>
              <p className="mt-1 font-display text-lg">{today.data.week_title}</p>
              <ul className="mt-3 flex flex-col gap-1 text-sm text-ink-soft">
                {today.data.activities.map((a: Activity, i: number) => <li key={i}>{a.completed ? "✓" : "○"} {a.title} · {a.minutes} min</li>)}
              </ul>
              <ButtonLink href="/programmes/today" className="mt-4">Start</ButtonLink>
            </div>
          ) : today.data?.week_complete ? (
            <p className="text-ink-soft">You've finished this week's activities. Next week's theme unlocks soon. Rest counts too.</p>
          ) : (
            <div><p className="mb-4 text-ink-soft">Choose a programme that fits your goals, at a pace that suits you.</p><ButtonLink href="/programmes" variant="secondary">Explore programmes</ButtonLink></div>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-xl">This week</h2>
          <dl className="grid grid-cols-2 gap-4">
            <div><dt className="text-xs text-muted">Check-in days (last 4 weeks)</dt><dd className="font-display text-3xl">{overview.data?.measured.checkin_days_last_28 ?? "—"}</dd></div>
            <div><dt className="text-xs text-muted">Journal entries (last 4 weeks)</dt><dd className="font-display text-3xl">{overview.data?.measured.journal_entries_last_28 ?? "—"}</dd></div>
          </dl>
          {prog && (
            <div className="mt-5">
              <p className="mb-2 text-sm text-ink-soft">{prog.focus_name}: week {prog.current_week} of {prog.length_weeks}</p>
              <ProgressBar value={prog.activities_completed} max={prog.activities_total} label="Programme activities completed" />
              <p className="mt-1 text-xs text-muted">{prog.activities_completed} of {prog.activities_total} activities completed. This reflects practice, not recovery.</p>
            </div>
          )}
        </Card>

        <TrendChart title="Average mood by week" points={lastWeeks} domain={[1, 10]} caption="From your daily check-ins. Weekly ups and downs are normal." />

        <Card>
          <h2 className="mb-3 text-xl">Personal goals</h2>
          <ul className="mb-4 flex flex-col gap-2">
            {(goals.data ?? []).filter((g) => g.status !== "dropped").slice(0, 6).map((g) => (
              <li key={g.id} className="flex items-center gap-3">
                <input type="checkbox" aria-label={`Mark "${g.title}" done`} className="accent-[#4f6b58]" checked={g.status === "done"}
                  onChange={async (e) => { await patch(`/programmes/goals/all/${g.id}`, { status: e.target.checked ? "done" : "active" }); goals.reload(); }} />
                <span className={g.status === "done" ? "text-muted line-through" : "text-ink-soft"}>{g.title}</span>
              </li>
            ))}
            {goals.data?.length === 0 && <li className="text-sm text-muted">No goals yet. Small and specific works best.</li>}
          </ul>
          <form onSubmit={addGoal} className="flex gap-2">
            <Input aria-label="New goal" placeholder="Add a goal" value={goal} onChange={(e) => setGoal(e.target.value)} maxLength={200} />
            <Button type="submit" variant="secondary">Add</Button>
          </form>
        </Card>

        <Card>
          <h2 className="mb-3 text-xl">Coming up</h2>
          <ul className="flex flex-col gap-3 text-sm">
            {due.map((c) => <li key={c.key} className="flex justify-between gap-3"><span className="text-ink-soft">Time to retake the {c.short_name}</span><Link className="underline" href={`/assessments/take?key=${c.key}`}>Start</Link></li>)}
            {neverTaken.slice(0, 2).map((c) => <li key={c.key} className="flex justify-between gap-3"><span className="text-ink-soft">Try the {c.short_name} ({c.item_count} questions)</span><Link className="underline" href={`/assessments/take?key=${c.key}`}>Start</Link></li>)}
            <li className="flex justify-between gap-3"><span className="text-ink-soft">Write in your journal</span><Link className="underline" href="/journal">Open</Link></li>
            <li className="flex justify-between gap-3"><span className="text-ink-soft">Talk something through with the companion</span><Link className="underline" href="/companion">Open</Link></li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
