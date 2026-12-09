"use client";
import { useEffect, useState } from "react";
import { get, put } from "@/lib/api";
import { Card, Chip } from "./ui";

const INTERESTS: [string, string][] = [["outside", "Getting outside"], ["pleasures", "Simple pleasures"], ["connection", "Connection"], ["growth", "Personal growth"],
  ["relax", "Relaxation"], ["movement", "Movement"], ["solo_adventure", "Solo adventures"]];

export function PrefsCard({ onSaved }: { onSaved?: (m: string) => void }) {
  const [p, setP] = useState<any>(null);
  useEffect(() => { get("/users/me/preferences").then(setP).catch(() => {}); }, []);
  if (!p) return null;
  async function save(n: any) { setP(n); const r = await put("/users/me/preferences", n); setP(r.preferences ?? r); onSaved?.("Preferences saved."); }
  const N = p.notifications, C = p.companion, A = p.activities;
  const sw = (label: string, on: boolean, f: (v: boolean) => void, hint?: string) => (
    <label className="flex items-center justify-between gap-4 py-1.5"><span><span className="block text-[15px]">{label}</span>{hint && <span className="text-xs text-muted">{hint}</span>}</span>
      <input type="checkbox" className="h-5 w-5" checked={on} onChange={(e) => f(e.target.checked)} /></label>
  );
  return (
    <Card className="flex flex-col gap-5">
      <div><h2 className="text-xl">Notifications</h2><p className="text-sm text-muted">Off unless you want them. Always gentle, never about streaks.</p>
        <div className="mt-2">{sw("Allow notifications", N.enabled, (v) => save({ ...p, notifications: { ...N, enabled: v } }))}
          {N.enabled && <>{sw("Daily Thought", N.daily_thought, (v) => save({ ...p, notifications: { ...N, daily_thought: v } }))}
            {sw("Check-in reminder", N.checkin_reminder, (v) => save({ ...p, notifications: { ...N, checkin_reminder: v } }))}
            {sw("Activity ideas", N.activity_idea, (v) => save({ ...p, notifications: { ...N, activity_idea: v } }))}
            {sw("Quiet on weekends", N.quiet_weekends, (v) => save({ ...p, notifications: { ...N, quiet_weekends: v } }))}
            <label className="flex items-center justify-between py-1.5 text-[15px]">Time<input type="time" value={N.time} onChange={(e) => save({ ...p, notifications: { ...N, time: e.target.value } })} className="rounded-lg border border-line bg-paper px-2 py-1" /></label></>}</div></div>
      <div><h2 className="text-xl">Your companion</h2>
        <div className="mt-2 flex flex-wrap gap-2">{[["gentle", "Gentle"], ["direct", "More direct"], ["listening", "Mostly listen"]].map(([k, l]) => <Chip key={k} selected={C.style === k} onClick={() => save({ ...p, companion: { ...C, style: k } })}>{l}</Chip>)}</div></div>
      <div><h2 className="text-xl">Activity ideas</h2>
        <div className="mt-2 flex flex-wrap gap-2">{INTERESTS.map(([k, l]) => <Chip key={k} selected={A.interests.includes(k)} onClick={() => save({ ...p, activities: { ...A, interests: A.interests.includes(k) ? A.interests.filter((x: string) => x !== k) : [...A.interests, k] } })}>{l}</Chip>)}</div>
        <div className="mt-3 flex flex-wrap gap-2">{[["free", "Free only"], ["low", "Low cost"], ["any", "Any budget"]].map(([k, l]) => <Chip key={k} selected={A.budget === k} onClick={() => save({ ...p, activities: { ...A, budget: k } })}>{l}</Chip>)}</div>
        <div className="mt-2 flex flex-wrap gap-2">{[["solo", "On my own"], ["either", "Either"], ["together", "With others"]].map(([k, l]) => <Chip key={k} selected={A.social === k} onClick={() => save({ ...p, activities: { ...A, social: k } })}>{l}</Chip>)}</div>
        <div className="mt-2">{sw("Prefer low-mobility ideas", A.mobility_limited, (v) => save({ ...p, activities: { ...A, mobility_limited: v } }))}</div></div>
      <div className="border-t border-line pt-3">{sw("Show all features now", p.show_all_features, (v) => save({ ...p, show_all_features: v }), "Skip the gentle first-week introduction.")}</div>
    </Card>
  );
}
