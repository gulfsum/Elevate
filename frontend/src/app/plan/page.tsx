"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, Chip, ErrorText, Field, Loading, Notice, PageHeader, Textarea } from "@/components/ui";
import { ApiError, del, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

const HINTS: Record<string, string> = {
  skills: "For example: grounding, unhooking from thoughts, a kinder voice",
  exercises: "The ones you'd come back to",
  difficult: "Times or situations that tend to be harder",
  early_signs: "The first small signs that things are slipping",
  coping: "What you'll do when you notice those signs",
  people: "Who you could talk to",
  professional: "For example: my doctor, a counsellor, a support line",
  goals: "What you'd like the next months to hold",
};

export default function Plan() {
  return <AppShell><PlanInner /></AppShell>;
}

function PlanInner() {
  const p = useApi<any>("/plan");
  const [data, setData] = useState<Record<string, string> | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [safety, setSafety] = useState<any>(null);
  useEffect(() => { if (p.data && data === null) setData(p.data.data ?? {}); }, [p.data, data]);
  if (!p.data || data === null) return <Loading label={tr("Loading your plan")} />;
  const sug = p.data.suggestions;
  const addTo = (k: string, v: string) => setData({ ...data, [k]: data[k]?.trim() ? `${data[k].trim()}\n${v}` : v });
  async function save() {
    setBusy(true); setErr(null); setSaved(false);
    try { const r = await put("/plan", { data }); setSafety(r.safety ?? null); setSaved(true); p.reload(); }
    catch (e) { setErr(e instanceof ApiError ? e.message : tr("Couldn't save. Your words are still here.")); } finally { setBusy(false); }
  }
  async function clear() {
    if (!confirm(tr("Delete your plan? This can't be undone."))) return;
    await del("/plan"); setData({}); p.reload();
  }
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("My plan for staying well")} subtitle={tr("What helps you, in your own words, all in one place.")} />
      <Notice>{p.data.independence}</Notice>
      {p.data.sections.map((s: any) => (
        <div key={s.key} className="rounded-[1.25rem] bg-surface p-4">
          <Field label={s.title} htmlFor={s.key} hint={HINTS[s.key] ? tr(HINTS[s.key]) : undefined}>
            <Textarea id={s.key} className="min-h-24" maxLength={2000} value={data[s.key] ?? ""} onChange={(e) => setData({ ...data, [s.key]: e.target.value })} />
          </Field>
          {s.key === "exercises" && sug.exercises.length > 0 && (
            <div className="mt-2"><p className="text-[13px] text-muted">{tr("You said these were useful:")}</p>
              <div className="mt-1 flex flex-wrap gap-2">{sug.exercises.map((x: string) => <Chip key={x} selected={(data.exercises ?? "").includes(x)} onClick={() => addTo("exercises", x)}>{x}</Chip>)}</div></div>)}
          {s.key === "people" && (
            <div className="mt-2">
              {sug.people.length > 0 && <div className="flex flex-wrap gap-2">{sug.people.map((x: string) => <Chip key={x} selected={(data.people ?? "").includes(x)} onClick={() => addTo("people", x)}>{x}</Chip>)}</div>}
              <Link href="/support-circle" className="mt-1 inline-flex min-h-11 items-center text-[14px] text-sage underline">{tr("Manage my Support Circle")}</Link>
            </div>)}
          {s.key === "professional" && <Link href="/help" className="mt-1 inline-flex min-h-11 items-center text-[14px] text-sage underline">{tr("See support lines near you")}</Link>}
        </div>))}
      {safety && <SafetyPanel safety={safety} onDismiss={() => setSafety(null)} />}
      <ErrorText error={err} />
      {saved && <p role="status" className="px-1 text-[15px] text-sage">{tr("Saved. It's here whenever you need it.")}</p>}
      <Button full onClick={save} loading={busy}>{tr("Save my plan")}</Button>
      <p className="px-1 text-[13px] text-muted">{p.data.note}</p>
      {p.data.updated_at && <button onClick={clear} className="min-h-11 self-start px-1 text-[14px] text-muted underline">{tr("Delete my plan")}</button>}
    </div>
  );
}
