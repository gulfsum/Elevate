"use client";
import Link from "next/link";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Badge, Button, ButtonLink, Card, Loading, Notice, Textarea } from "@/components/ui";
import { post } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { Activity, SafetyPayload } from "@/lib/types";

export default function Today() {
  return <AppShell><TodayInner /></AppShell>;
}

function TodayInner() {
  const t = useApi<any>("/programmes/current/today");
  const lib = useApi<any[]>("/library/interventions");
  if (t.loading) return <Loading />;
  if (!t.data) return <Card><p className="mb-4">You don't have an active programme.</p><ButtonLink href="/programmes">Choose one</ButtonLink></Card>;
  if (t.data.programme_complete) return <Card><h1 className="mb-2 text-2xl">Programme complete</h1><p className="text-ink-soft">That took commitment. Have a look at your progress, and consider retaking a questionnaire to see what's changed.</p></Card>;
  if (!t.data.activities.length) return <Card><h1 className="mb-2 text-2xl">This week is done</h1><p className="text-ink-soft">The next week's theme starts soon. Rest and repetition are part of the process.</p></Card>;
  return (
    <div className="mx-auto max-w-2xl">
      <p className="text-xs uppercase tracking-wider text-sage">{t.data.focus_name} · Week {t.data.week}, day {t.data.day}</p>
      <h1 className="mb-1 mt-1 text-3xl">{t.data.week_title}</h1>
      <p className="mb-8 text-ink-soft">{t.data.objective}</p>
      <div className="flex flex-col gap-4">
        {t.data.activities.map((a: Activity, i: number) => (
          <ActivityCard key={`${t.data.week}-${t.data.day}-${i}`} a={a} index={i} programmeId={t.data.programme_id} week={t.data.week} day={t.data.day}
            evidence={(lib.data ?? []).find((x) => x.slug === a.intervention)} onDone={t.reload} />
        ))}
      </div>
    </div>
  );
}

function ActivityCard({ a, index, programmeId, week, day, evidence, onDone }: any) {
  const [reflection, setReflection] = useState("");
  const [busy, setBusy] = useState(false);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);
  const [showEvidence, setShowEvidence] = useState(false);
  async function complete() {
    setBusy(true);
    try {
      const r = await post(`/programmes/${programmeId}/complete`, { week, day, activity_index: index, reflection: reflection || null });
      if (r.safety && r.safety.level !== "check_in") setSafety(r.safety);
      else onDone();
    } finally {
      setBusy(false);
    }
  }
  const prompt = a.prompt || a.journal_prompt;
  return (
    <Card className={a.completed ? "opacity-70" : ""}>
      <div className="mb-3 flex items-center justify-between gap-2">
        <Badge tone={a.kind === "practice" ? "sage" : "neutral"}>{a.kind}</Badge><span className="text-xs text-muted">{a.minutes} min</span>
      </div>
      <h2 className="mb-3 text-xl">{a.title}</h2>
      {a.text && <p className="mb-3 leading-relaxed text-ink-soft">{a.text}</p>}
      {a.article && <p className="mb-3 text-sm"><Link className="underline" href={`/library/article?slug=${a.article}`}>Read more in the library</Link></p>}
      {a.instructions && <ol className="mb-4 list-decimal space-y-1 pl-5 text-ink-soft">{a.instructions.map((s: string) => <li key={s}>{s}</li>)}</ol>}
      {a.kind === "reassess" && <ButtonLink href={`/assessments/take?key=${a.instrument}`} size="sm" variant="secondary" className="mb-4">Take the questionnaire</ButtonLink>}
      {evidence && (
        <div className="mb-4">
          <button className="text-xs text-muted underline" onClick={() => setShowEvidence(!showEvidence)} aria-expanded={showEvidence}>Why this exercise?</button>
          {showEvidence && (
            <div className="mt-2 rounded-xl bg-ivory p-3 text-xs leading-relaxed text-ink-soft">
              <p><strong>{evidence.name}.</strong> {evidence.evidence_summary}</p>
              <p className="mt-1"><strong>Evidence quality:</strong> {evidence.evidence_quality.replace("_", " ")}. <strong>Limitations:</strong> {evidence.limitations}</p>
              <p className="mt-1"><strong>Cautions:</strong> {evidence.cautions}</p>
            </div>
          )}
        </div>
      )}
      {!a.completed && (
        <>
          {prompt && <Textarea aria-label={prompt} placeholder={prompt} className="mb-3" value={reflection} onChange={(e) => setReflection(e.target.value)} maxLength={5000} />}
          <Button onClick={complete} loading={busy}>Mark as done</Button>
        </>
      )}
      {a.completed && <p className="text-sm text-sage">Completed</p>}
      {safety && <div className="mt-4"><SafetyPanel safety={safety} /><Button variant="ghost" size="sm" className="mt-2" onClick={onDone}>Continue</Button></div>}
      {a.kind === "practice" && !a.completed && <div className="mt-4"><Notice>If an exercise brings up more than you can manage, stop and come back to the present. Support is always available.</Notice></div>}
    </Card>
  );
}
