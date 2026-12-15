"use client";
import { t as tr } from "@/lib/i18n";
import { useEffect, useState } from "react";
import Link from "next/link";
import { get, put } from "@/lib/api";
import { Card, Chip } from "./ui";

const INTERESTS: [string, string][] = [["outside", "Getting outside"], ["pleasures", "Simple pleasures"], ["connection", "Connection"], ["growth", "Personal growth"],
  ["relax", "Relaxation"], ["movement", "Movement"], ["solo_adventure", "Solo adventures"]];

export function PrefsCard({ onSaved }: { onSaved?: (m: string) => void }) {
  const [p, setP] = useState<any>(null);
  useEffect(() => { get("/users/me/preferences").then(setP).catch(() => {}); }, []);
  if (!p) return null;
  async function save(n: any) { setP(n); const r = await put("/users/me/preferences", n); setP(r.preferences ?? r); onSaved?.(tr("Preferences saved.")); }
  const N = p.notifications, C = p.companion, A = p.activities;
  const sw = (label: string, on: boolean, f: (v: boolean) => void, hint?: string) => (
    <label className="flex items-center justify-between gap-4 py-1.5"><span><span className="block text-[15px]">{label}</span>{hint && <span className="text-xs text-muted">{hint}</span>}</span>
      <input type="checkbox" className="h-5 w-5" checked={on} onChange={(e) => f(e.target.checked)} /></label>
  );
  return (
    <Card className="flex flex-col gap-5">
      <div><h2 className="text-xl">{tr("Reminders")}</h2><p className="text-sm text-muted">{tr("Off unless you want them. Always gentle, never about streaks.")}</p>
        <Link href="/reminders" className="mt-2 flex min-h-12 items-center justify-between rounded-2xl bg-beige px-4 text-[15px] text-ink">{tr("Reminders & widget")}<span aria-hidden="true" className="rtl-flip text-muted">›</span></Link></div>
      <div><h2 className="text-xl">{tr("Your companion")}</h2>
        <div className="mt-2 flex flex-wrap gap-2">{[["gentle", tr("Gentle")], ["direct", tr("More direct")], ["listening", tr("Mostly listen")]].map(([k, l]) => <Chip key={k} selected={C.style === k} onClick={() => save({ ...p, companion: { ...C, style: k } })}>{l}</Chip>)}</div></div>
      <div><h2 className="text-xl">{tr("Activity ideas")}</h2>
        <div className="mt-2 flex flex-wrap gap-2">{INTERESTS.map(([k, l]) => <Chip key={k} selected={A.interests.includes(k)} onClick={() => save({ ...p, activities: { ...A, interests: A.interests.includes(k) ? A.interests.filter((x: string) => x !== k) : [...A.interests, k] } })}>{tr(l)}</Chip>)}</div>
        <div className="mt-3 flex flex-wrap gap-2">{[["free", tr("Free only")], ["low", tr("Low cost")], ["any", tr("Any budget")]].map(([k, l]) => <Chip key={k} selected={A.budget === k} onClick={() => save({ ...p, activities: { ...A, budget: k } })}>{l}</Chip>)}</div>
        <div className="mt-2 flex flex-wrap gap-2">{[["solo", tr("On my own")], ["either", tr("Either")], ["together", tr("With others")]].map(([k, l]) => <Chip key={k} selected={A.social === k} onClick={() => save({ ...p, activities: { ...A, social: k } })}>{l}</Chip>)}</div>
        <div className="mt-2">{sw(tr("Prefer low-mobility ideas"), A.mobility_limited, (v) => save({ ...p, activities: { ...A, mobility_limited: v } }))}</div></div>
      <div className="border-t border-line pt-3">{sw(tr("Show all features now"), p.show_all_features, (v) => save({ ...p, show_all_features: v }), tr("Skip the gentle first-week introduction."))}</div>
    </Card>
  );
}
