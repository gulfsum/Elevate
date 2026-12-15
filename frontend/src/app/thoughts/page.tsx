"use client";
import { t as tr, quote } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { ThoughtCard } from "@/components/today";
import { Button, cx, Loading, PageHeader } from "@/components/ui";
import { get } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Thoughts() {
  return <AppShell><Inner /></AppShell>;
}

function Inner() {
  const [tab, setTab] = useState<"history" | "favourites">("history");
  const today = useApi<any>("/thoughts/today");
  const list = useApi<any[]>(`/thoughts/${tab}`);
  const [alt, setAlt] = useState<any>(null);
  const [seen, setSeen] = useState<string[]>([]);
  const shown = alt ?? today.data;
  async function another() {
    const ex = Array.from(new Set([...seen, shown?.id].filter(Boolean)));
    const n = await get<any>(`/thoughts/another?exclude=${ex.join(",")}`);
    setSeen([...ex, n.id]); setAlt(n);
  }
  return (
    <div className="flex flex-col gap-4 pb-8">
      <PageHeader title={tr("Daily Thoughts")} subtitle={tr("One thought each day. Save the ones that stay with you.")} />
      {shown && <ThoughtCard key={shown.id} thought={shown} />}
      {shown && <Button variant="ghost" size="sm" className="self-start" onClick={another}>{tr("Show another thought")}</Button>}
      <div className="flex gap-2">{(["history", "favourites"] as const).map((t) => <button key={t} onClick={() => setTab(t)} aria-pressed={tab === t}
        className={cx("min-h-10 rounded-full border px-4 text-[14px] capitalize", tab === t ? "border-primary bg-selected text-ink" : "border-border-strong/60 text-ink-soft")}>{t === "favourites" ? tr("Saved") : tr("History")}</button>)}</div>
      {list.loading ? <Loading /> : (list.data ?? []).length === 0 ? <p className="text-sm text-muted">{tab === "favourites" ? tr("Tap the heart on a thought to keep it here.") : tr("Your past thoughts will appear here.")}</p> : (
        <ul className="space-y-2">{list.data!.map((t: any) => <li key={t.id + (t.shown_on ?? "")} className="rounded-2xl bg-surface px-5 py-4">
          <p className="font-display text-[17px] leading-snug">{quote(t.text)}</p><p className="mt-1 text-[13px] text-muted">{t.shown_on ? `${t.shown_on} · ` : ""}{t.author ?? t.source}</p></li>)}</ul>
      )}
    </div>
  );
}
