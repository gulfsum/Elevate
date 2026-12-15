"use client";
import { t as tr } from "@/lib/i18n";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, ButtonLink, Card, Loading, Notice } from "@/components/ui";
import { useApi } from "@/lib/useApi";

const NAMES: Record<string, string> = { gad7: "GAD-7", phq9: "PHQ-9", pcl5: "PCL-5", rses: "RSES", reflect_emotions: "Understanding emotions",
  reflect_overthinking: "Worry and overthinking", reflect_self_esteem: "Self-perception patterns", reflect_relationships: "Relationships", reflect_safety: "Feeling safe and settled" };

function Result() {
  const id = useSearchParams().get("id");
  const { data: r, loading, error } = useApi<any>(id ? `/assessments/results/${id}` : null);
  if (loading) return <Loading />;
  if (error || !r) return <p className="text-alert">{error?.message || tr("Result not found")}</p>;
  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5">
      <div>
        <p className="text-[13px] font-medium text-muted">{r.validated ? tr("Screening result") : tr("Reflection summary")} · {new Date(r.created_at).toLocaleDateString()}</p>
        <h1 className="mt-1 text-3xl">{r.name}</h1>
      </div>
      {r.flags?.includes("safety_item_positive") && (
        <Notice tone="alert" title={tr("You mentioned thoughts of death or self-harm")}>{tr("Thank you for being honest. Please consider speaking with a doctor, counsellor or a crisis line soon.")}{" "}<a href="/help" className="underline">{tr("Support options")}</a></Notice>
      )}
      {r.validated ? (
        <Card>
          {r.total !== null ? (
            <>
              <p className="text-sm text-muted">{tr("Your score")}</p>
              <p className="font-display text-6xl text-ink">{r.total}<span className="text-2xl text-muted"> / {r.max_score}</span></p>
              {r.band && <p className="mt-2"><Badge tone="sage">{r.band}</Badge></p>}
              {r.band_description && <p className="mt-4 leading-relaxed text-ink-soft">{r.band_description}</p>}
              {Object.keys(r.subscales || {}).length > 0 && (
                <dl className="mt-6 grid gap-3 sm:grid-cols-2">
                  {Object.entries(r.subscales).map(([k, v]) => <div key={k} className="rounded-xl bg-ivory p-3"><dt className="text-xs text-muted">{k}</dt><dd className="text-lg">{v as number}</dd></div>)}
                </dl>
              )}
            </>
          ) : <p className="text-ink-soft">{r.note}</p>}
          <p className="mt-6 text-sm text-muted">{r.timeframe ? `${r.timeframe}. ` : ""}{r.disclaimer}</p>
        </Card>
      ) : (
        <>
          <Card>
            <h2 className="mb-3 text-xl">{tr("Patterns worth exploring")}</h2>
            {r.patterns_to_explore.length ? <ul className="flex flex-col gap-2">{r.patterns_to_explore.map((p: any) => <li key={p.theme} className="text-ink-soft">— {p.label}</li>)}</ul>
              : <p className="text-ink-soft">{tr("Nothing stood out as happening often. That's useful to know too.")}</p>}
          </Card>
          {r.strengths.length > 0 && <Card><h2 className="mb-3 text-xl">{tr("Strengths you described")}</h2><ul className="flex flex-col gap-2">{r.strengths.map((p: any) => <li key={p.theme} className="text-ink-soft">— {p.label}</li>)}</ul></Card>}
          <Notice>{r.note}</Notice>
        </>
      )}
      <Card>
        <h2 className="mb-3 text-xl">{tr("Next steps")}</h2>
        <ul className="flex flex-col gap-3 text-ink-soft">{r.next_steps.map((s: string) => <li key={s}>{s}</li>)}</ul>
        <div className="mt-5 flex flex-wrap gap-2">
          <ButtonLink href="/programmes">{tr("Choose a programme")}</ButtonLink>
          {(r.suggested_next || []).map((k: string) => <ButtonLink key={k} href={`/assessments/take?key=${k}`} variant="secondary">{tr("Try")}{" "}{NAMES[k] ? tr(NAMES[k]) : k}</ButtonLink>)}
        </div>
      </Card>
      {r.citation && <p className="text-xs text-muted">{tr("Source: {citation} {limitations}", { citation: r.citation, limitations: r.limitations })}</p>}
    </div>
  );
}

export default function ResultPage() {
  return <AppShell><Suspense fallback={<Loading />}><Result /></Suspense></AppShell>;
}
