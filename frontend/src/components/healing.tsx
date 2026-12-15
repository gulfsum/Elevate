"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useState } from "react";
import { Badge, Loading, Notice, Sheet, cx } from "@/components/ui";
import { useApi } from "@/lib/useApi";

/** "Draft, pending clinical review" or "Clinically reviewed". Never shows unreviewed content as approved. */
export function ReviewBadge({ review }: { review?: { status?: string; status_label?: string } | null }) {
  if (!review) return null;
  const approved = review.status === "approved";
  return <Badge tone={approved ? "sage" : "amber"}>{review.status_label ?? (approved ? tr("Clinically reviewed") : tr("Draft, pending clinical review"))}</Badge>;
}

/** Tappable technique name that opens what it is, where it comes from, its limits and its references. */
export function TechniqueChip({ t, className }: { t: { id: string; name: string; origin_label?: string }; className?: string }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button onClick={() => setOpen(true)} className={cx("inline-flex min-h-11 items-center gap-1.5 text-start text-[14px] text-sage underline-offset-2 hover:underline", className)}>
        <span aria-hidden="true">ⓘ</span>{" "}{tr("About this technique")}{t.origin_label ? ` · ${t.origin_label.split(" (")[0]}` : ""}
      </button>
      <Sheet open={open} onClose={() => setOpen(false)} title={t.name}>{open && <TechniqueDetails id={t.id} />}</Sheet>
    </>
  );
}

export function TechniqueDetails({ id, practice }: { id: string; practice?: boolean }) {
  const r = useApi<any>(`/evidence/techniques/${id}`);
  if (!r.data) return <Loading label={tr("Loading")} />;
  const t = r.data;
  return (
    <div className="flex flex-col gap-4 text-[15px] leading-relaxed text-ink-soft">
      <div className="flex flex-wrap gap-2"><Badge>{t.origin_label}</Badge><Badge tone="amber">{t.review_label}</Badge></div>
      <p>{t.purpose}</p>
      {practice && t.quick_practice?.length > 0 && (
        <section className="rounded-2xl bg-programme p-4"><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("Quick practice")}</h3>
          <ol className="mt-2 flex list-decimal flex-col gap-1.5 ps-5 text-ink">{t.quick_practice.map((s: string) => <li key={s}>{s}</li>)}</ol></section>)}
      <section><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("Approach")}</h3><p>{t.approach}</p></section>
      <section><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("What the evidence says")}</h3><p>{t.evidence}</p></section>
      <section><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("Limits")}</h3><p>{t.limitations}</p></section>
      <section><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("When to take care")}</h3><p>{t.contraindications}</p></section>
      {t.references.length > 0 && (
        <section><h3 className="font-sans text-[14px] font-semibold text-ink">{tr("References")}</h3>
          <ul className="mt-1 flex flex-col gap-2 text-[13px]">{t.references.map((x: any) => (
            <li key={x.key}>{x.url ? <a href={x.url} target="_blank" rel="noreferrer" className="underline">{x.citation}</a> : x.citation}</li>))}</ul>
          <p className="mt-2 text-[12px] text-muted">{tr("References are awaiting independent verification by a clinical reviewer.")}</p></section>)}
      <p className="text-[12px] text-muted">{tr("Version {version} · {authored}", { version: t.version, authored: t.authored })}</p>
    </div>
  );
}

/** One quiet line from the adaptive engine. It can only offer something gentler, never more. */
export function AdaptiveNote({ a, shortHref, onPause }: { a: any; shortHref?: string; onPause?: () => void }) {
  const [alt, setAlt] = useState(false);
  if (!a || a.action === "continue" || !a.message) return null;
  if (a.action === "suggest_pause")
    return (
      <Notice tone="amber" title={tr("Go gently")}>
        <p>{a.message}</p>
        <div className="mt-2 flex flex-wrap gap-x-4">
          {onPause && <button onClick={onPause} className="min-h-11 font-medium text-ink underline">{tr("Pause my programme")}</button>}
          <Link href="/help" className="flex min-h-11 items-center font-medium text-ink underline">{tr("Find support")}</Link>
          <Link href="/support-circle" className="flex min-h-11 items-center text-ink underline">{tr("My Support Circle")}</Link>
        </div>
      </Notice>
    );
  return (
    <div className="rounded-2xl bg-reflection px-4 py-3 text-[15px] leading-relaxed text-ink-soft">
      <p>{a.message}</p>
      {(a.action === "offer_short" || a.action === "welcome_back") && shortHref && <Link href={shortHref} className="mt-1 flex min-h-11 items-center font-medium text-ink underline">{tr("Start the shorter version")}</Link>}
      {a.action === "offer_alternative" && a.alternative && (<>
        <button onClick={() => setAlt(true)} className="mt-1 flex min-h-11 items-center font-medium text-ink underline">{tr("Try {alternative_name}", { alternative_name: a.alternative_name })}</button>
        <Sheet open={alt} onClose={() => setAlt(false)} title={a.alternative_name}>{alt && <TechniqueDetails id={a.alternative} practice />}</Sheet>
      </>)}
    </div>
  );
}
