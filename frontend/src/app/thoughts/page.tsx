"use client";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { ThoughtCard } from "@/components/today";
import { cx, Loading } from "@/components/ui";
import { useApi } from "@/lib/useApi";

export default function Thoughts() {
  return <AppShell><Inner /></AppShell>;
}

function Inner() {
  const [tab, setTab] = useState<"history" | "favourites">("history");
  const today = useApi<any>("/thoughts/today");
  const list = useApi<any[]>(`/thoughts/${tab}`);
  return (
    <div className="flex flex-col gap-4 pb-8">
      <header className="pt-2"><p className="text-[12px] uppercase tracking-[0.14em] text-sage">Daily Thoughts</p><h1 className="mt-1 text-[30px]">A thought for each day</h1></header>
      {today.data && <ThoughtCard thought={today.data} />}
      <div className="flex gap-2">{(["history", "favourites"] as const).map((t) => <button key={t} onClick={() => setTab(t)} aria-pressed={tab === t}
        className={cx("rounded-full border px-4 py-1.5 text-sm capitalize", tab === t ? "border-sage bg-sage-soft" : "border-line text-ink-soft")}>{t}</button>)}</div>
      {list.loading ? <Loading /> : (list.data ?? []).length === 0 ? <p className="text-sm text-muted">{tab === "favourites" ? "Tap the heart on a thought to keep it here." : "Your past thoughts will appear here."}</p> : (
        <ul className="space-y-2">{list.data!.map((t: any) => <li key={t.id + (t.shown_on ?? "")} className="rounded-2xl bg-paper px-5 py-4">
          <p className="font-display text-[17px] leading-snug">“{t.text}”</p><p className="mt-1 text-xs text-muted">{t.shown_on ? `${t.shown_on} · ` : ""}{t.author ?? t.source}</p></li>)}</ul>
      )}
    </div>
  );
}
