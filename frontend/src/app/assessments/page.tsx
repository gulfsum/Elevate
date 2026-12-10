"use client";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Badge, ButtonLink, Card, Loading, Notice, PageHeader } from "@/components/ui";
import { useApi } from "@/lib/useApi";

export default function Assessments() {
  const cat = useApi<any[]>("/assessments/catalog");
  const results = useApi<any[]>("/assessments/results");
  const validated = (cat.data ?? []).filter((c) => c.validated && c.enabled);
  const reflective = (cat.data ?? []).filter((c) => !c.validated && c.enabled);
  const item = (c: any) => (
    <Card key={c.key} className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-2">
        <h3 className="font-sans text-lg">{c.name}</h3>
        {c.validated ? <Badge tone="sage">Validated screening</Badge> : <Badge>Reflective · not a test</Badge>}
        {c.reassessment_due && <Badge tone="amber">Ready to retake</Badge>}
      </div>
      <p className="text-sm text-ink-soft">{c.description}</p>
      <p className="text-xs text-muted">{c.item_count} questions{c.last_completed_at ? ` · last taken ${new Date(c.last_completed_at).toLocaleDateString()}` : ""}</p>
      <div>
        {!c.included_in_plan ? <ButtonLink href="/billing" variant="secondary" size="sm">Included in Premium</ButtonLink>
          : <ButtonLink href={`/assessments/take?key=${c.key}`} size="sm">{c.in_progress_session_id ? "Resume" : "Start"}</ButtonLink>}
      </div>
    </Card>
  );
  return (
    <AppShell>
      <PageHeader eyebrow="Understand" title="Assessments" subtitle="One question at a time, at your pace. You can pause, go back, or skip any question." />
      <Notice tone="sage" title="About these questionnaires">Screening questionnaires can highlight areas worth attention, but they don't diagnose. Only a qualified professional can do that.</Notice>
      {cat.loading ? <Loading /> : (
        <>
          <h2 className="mb-4 mt-10 text-2xl">Recognised screenings</h2>
          <div className="grid gap-4 md:grid-cols-2">{validated.map(item)}</div>
          <h2 className="mb-2 mt-10 text-2xl">Reflective explorations</h2>
          <p className="mb-4 text-sm text-muted">Written for EUNOIA to help you notice patterns. They're not validated tests and don't produce scores.</p>
          <div className="grid gap-4 md:grid-cols-2">{reflective.map(item)}</div>
        </>
      )}
      {results.data && results.data.length > 0 && (
        <>
          <h2 className="mb-4 mt-10 text-2xl">Your history</h2>
          <Card className="divide-y divide-line p-0 sm:p-0">
            {results.data.map((r) => (
              <Link key={r.id} href={`/assessments/result?id=${r.id}`} className="flex items-center justify-between px-5 py-4 hover:bg-ivory">
                <span><span className="block text-ink">{r.name}</span><span className="text-xs text-muted">{new Date(r.created_at).toLocaleDateString()}</span></span>
                <span className="text-sm text-ink-soft">{r.validated ? (r.total !== null ? `Score ${r.total}${r.band ? ` · ${r.band}` : ""}` : "Incomplete") : "Themes"}</span>
              </Link>
            ))}
          </Card>
        </>
      )}
    </AppShell>
  );
}
