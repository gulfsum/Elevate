"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Badge, Card, Loading, PageHeader } from "@/components/ui";
import { useApi } from "@/lib/useApi";

export default function Library() {
  const arts = useApi<any[]>("/library/articles");
  const ivs = useApi<any[]>("/library/interventions");
  return (
    <AppShell>
      <PageHeader eyebrow={tr("Learn")} title={tr("Library")} subtitle={tr("Plain-language explanations, with the evidence behind each approach and its limits.")} />
      {arts.loading ? <Loading /> : (
        <div className="grid gap-3 md:grid-cols-2">
          {(arts.data ?? []).map((a) => (
            <Link key={a.slug} href={a.locked ? "/billing" : `/library/article?slug=${a.slug}`} className="rounded-[1.25rem] border border-line bg-paper p-5 hover:border-sage">
              <div className="mb-1 flex items-center gap-2"><span className="text-xs text-muted">{tr("{reading_minutes} min read", { reading_minutes: a.reading_minutes })}</span>{a.locked && <Badge>{tr("Premium")}</Badge>}</div>
              <p className="font-display text-lg">{a.title}</p>
              <p className="mt-1 text-sm text-ink-soft">{a.summary}</p>
            </Link>
          ))}
        </div>
      )}
      <h2 className="mb-4 mt-12 text-2xl">{tr("Approaches and their evidence")}</h2>
      <div className="flex flex-col gap-3">
        {(ivs.data ?? []).map((i) => (
          <Card key={i.slug} as="details" className="group">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-3">
              <span className="font-display text-lg">{i.name}</span>
              <span className="flex gap-2">{i.requires_professional && <Badge tone="amber">{tr("With a professional")}</Badge>}<Badge tone="sage">{tr("Evidence: {v}", { v: i.evidence_quality.replace("_", " ") })}</Badge></span>
            </summary>
            <div className="mt-4 space-y-2 text-sm leading-relaxed text-ink-soft">
              <p>{i.description}</p>
              <p><strong className="text-ink">{tr("Used for:")}</strong> {i.intended_use}</p>
              <p><strong className="text-ink">{tr("Evidence:")}</strong> {i.evidence_summary}</p>
              <p><strong className="text-ink">{tr("Limitations:")}</strong> {i.limitations}</p>
              <p><strong className="text-ink">{tr("Cautions:")}</strong> {i.cautions}</p>
              <ul className="text-xs text-muted">{i.sources.map((s: any) => <li key={s.citation}>· {s.url ? <a className="underline" href={s.url} target="_blank" rel="noreferrer">{s.citation}</a> : s.citation}</li>)}</ul>
            </div>
          </Card>
        ))}
      </div>
    </AppShell>
  );
}
