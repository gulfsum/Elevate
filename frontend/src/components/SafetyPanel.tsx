"use client";
import { t as tr } from "@/lib/i18n";
import type { CrisisResources, SafetyPayload } from "@/lib/types";
import { cx } from "./ui";

export function ResourceList({ resources, compact }: { resources: CrisisResources; compact?: boolean }) {
  const row = (r: { name: string; phone?: string; url?: string; note?: string }, emergency: boolean) => (
    <li key={r.name} className={cx("flex flex-col gap-1 rounded-xl border px-4 py-3 sm:flex-row sm:items-center sm:justify-between",
      emergency ? "border-alert/30 bg-paper" : "border-line bg-paper")}>
      <span className="text-sm text-ink">{r.name}{r.note && <span className="block text-xs text-muted">{r.note}</span>}</span>
      {r.phone && <a className="font-medium text-ink underline decoration-sage underline-offset-4" href={`tel:${r.phone.replace(/[^0-9+]/g, "")}`}>{r.phone}</a>}
      {r.url && <a className="font-medium text-ink underline decoration-sage underline-offset-4" href={r.url} target="_blank" rel="noreferrer">{tr("Visit")}</a>}
    </li>
  );
  return (
    <div className="flex flex-col gap-4">
      <div>
        <p className="mb-2 text-xs font-medium uppercase tracking-wider text-alert">{tr("Emergency · {country}", { country: resources.country })}</p>
        <ul className="flex flex-col gap-2">{resources.emergency.map((r) => row(r, true))}</ul>
      </div>
      {resources.support.length > 0 && (
        <div>
          <p className="mb-2 text-[13px] font-medium text-muted">{tr("Support lines")}</p>
          <ul className="flex flex-col gap-2">{resources.support.map((r) => row(r, false))}</ul>
        </div>
      )}
      {!compact && (
        <div>
          <p className="mb-2 text-[13px] font-medium text-muted">{tr("Anywhere in the world")}</p>
          <ul className="flex flex-col gap-2">{resources.international.map((r) => row(r, false))}</ul>
        </div>
      )}
      <p className="text-xs text-muted">{resources.disclaimer}</p>
    </div>
  );
}

export function SafetyPanel({ safety, onDismiss }: { safety: SafetyPayload; onDismiss?: () => void }) {
  const urgent = safety.level === "urgent";
  if (safety.level === "check_in") {
    return <p className="rounded-xl bg-beige/70 px-4 py-3 text-sm text-ink-soft">{safety.message} <a className="underline" href="/help">{tr("Support options")}</a></p>;
  }
  return (
    <section aria-live="assertive" role={urgent ? "alertdialog" : "region"} aria-label={tr("Support resources")}
      className={cx("fade-in rounded-[1.25rem] border p-5", urgent ? "border-alert/40 bg-alert-soft" : "border-amber-soft bg-amber-soft/60")}>
      <h2 className="mb-2 text-xl text-ink">{urgent ? tr("You deserve support right now") : tr("Support is here if you need it")}</h2>
      <p className="mb-4 whitespace-pre-line text-sm leading-relaxed text-ink-soft">{safety.message}</p>
      <ResourceList resources={safety.resources} compact />
      {onDismiss && !urgent && <button onClick={onDismiss} className="mt-4 text-sm text-muted underline">{tr("Dismiss")}</button>}
    </section>
  );
}
