"use client";
import { t as tr } from "@/lib/i18n";
import { track } from "@/lib/analytics";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, Chip, Disclosure, EmptyState, ErrorState, ErrorText, Input, Loading, PageHeader, SectionHeading, TextLink, Textarea, cx } from "@/components/ui";
import { ApiError, del, get, patch, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { SafetyPayload } from "@/lib/types";

const TAGS = ["gratitude", "self_compassion", "patterns", "values", "worry", "strengths", "relationships", "sleep", "work", "family"];

export default function Journal() {
  return <AppShell><JournalInner /></AppShell>;
}

function JournalInner() {
  const [view, setView] = useState<"entries" | "calendar" | "favourites">("entries");
  const [kind, setKind] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [day, setDay] = useState<string | null>(null);
  useEffect(() => { const t = setTimeout(() => setQuery(q.trim()), 300); return () => clearTimeout(t); }, [q]);
  const params: Record<string, string> = view === "favourites" ? { favourite: "true" } : view === "calendar" ? (day ? { day } : { day: "none" })
    : { ...(kind ? { kind } : {}), ...(query ? { q: query } : {}) };
  const qs = new URLSearchParams(params).toString();
  const list = useApi<any[]>(view === "calendar" && !day ? null : `/journal${qs ? `?${qs}` : ""}`);
  const prompts = useApi<any>("/journal/prompts");
  const [editing, setEditing] = useState<any | null>(null);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);
  const [searching, setSearching] = useState(false);
  const [pi, setPi] = useState(() => Math.floor(Date.now() / 86_400_000));

  async function open(id: string) { setEditing(await get(`/journal/${id}`)); setSafety(null); }
  async function star(e: any) {
    await patch(`/journal/${e.id}/favourite`, { favourite: !e.favourite });
    list.setData((list.data ?? []).map((x) => (x.id === e.id ? { ...x, favourite: !e.favourite } : x)).filter((x) => view !== "favourites" || x.favourite));
  }
  const blank = { title: "", body: "", tags: [], prompt: null, kind: "free" };
  const everyday: string[] = prompts.data?.everyday ?? [];
  const prompt = everyday.length ? everyday[pi % everyday.length] : null;

  if (editing) return <Editor entry={editing} prompts={prompts.data} onClose={(s) => { setEditing(null); setSafety(s); list.reload(); }} />;
  const VIEWS = [["entries", tr("Recent")], ["calendar", tr("Calendar")], ["favourites", tr("Saved")]] as const;
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("Your private space.")} subtitle={tr("Write freely. Only you can see what you write.")} />
      <Button full size="lg" onClick={() => setEditing(blank)}>{tr("Write an entry")}</Button>
      {safety && <SafetyPanel safety={safety} onDismiss={() => setSafety(null)} />}

      {prompt && (
        <section className="rounded-[1.25rem] bg-reflection px-5 pb-2 pt-4" aria-label={tr("A writing prompt")}>
          <p className="text-[13px] font-medium text-ink-soft">{tr("Need a prompt? Optional.")}</p>
          <p className="mt-1 font-display text-[19px] leading-snug text-ink">{prompt}</p>
          <div className="mt-1 flex items-center justify-between">
            <TextLink onClick={() => setEditing({ ...blank, prompt, kind: /grateful/i.test(prompt) ? "gratitude" : "reflection", tags: /grateful/i.test(prompt) ? ["gratitude"] : [] })}>{tr("Write about this")}</TextLink>
            <button onClick={() => setPi(pi + 1)} className="inline-flex min-h-11 items-center gap-1.5 px-1 text-[14px] text-ink-soft">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6" /></svg>{tr("Another prompt")}</button>
          </div>
        </section>
      )}

      <Link href="/inner-map" className="flex min-h-16 items-center justify-between gap-3 rounded-[1.25rem] bg-surface px-5 py-3 hover:bg-beige">
        <span className="min-w-0"><span className="block text-[16px] font-medium text-ink">{tr("My Inner Map")}</span>
          <span className="block text-[14px] text-ink-soft">{tr("See how situations, thoughts and feelings connect")}</span></span>
        <span aria-hidden="true" className="rtl-flip text-muted">›</span>
      </Link>

      <section aria-labelledby="entries-h" className="mt-1 flex flex-col gap-3">
        <SectionHeading id="entries-h" action={view === "entries" ? <Button variant="ghost" size="sm" aria-expanded={searching} onClick={() => { setSearching(!searching); if (searching) { setQ(""); setKind(null); } }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4-4" /></svg>{searching ? tr("Close search") : tr("Search")}</Button> : undefined}>{tr("Your entries")}</SectionHeading>
        <div className="flex gap-1 rounded-full bg-beige p-1" role="tablist" aria-label={tr("Journal views")}>
          {VIEWS.map(([k, l]) => (
            <button key={k} role="tab" aria-selected={view === k} onClick={() => { setView(k); setDay(null); }}
              className={cx("min-h-11 flex-1 rounded-full text-[15px]", view === k ? "bg-surface font-semibold text-ink shadow-sm" : "text-ink-soft")}>{l}</button>))}
        </div>

        {view === "entries" && searching && (<>
          <Input type="search" autoFocus aria-label={tr("Search your journal")} placeholder={tr("Search your journal")} value={q} onChange={(e) => setQ(e.target.value)} />
          <div className="flex flex-wrap gap-2" role="group" aria-label={tr("Filter by kind")}>
            {[[null, tr("All")], ["free", tr("Free writing")], ["gratitude", tr("Gratitude")], ["reflection", tr("Reflections")]].map(([k, l]) => (
              <Chip key={l} selected={kind === k} onClick={() => setKind(k)}>{l}</Chip>))}
          </div>
        </>)}
        {view === "calendar" && <Calendar selected={day} onPick={setDay} />}

        {view === "calendar" && !day ? <p className="px-1 text-[15px] text-muted">{tr("Tap a day with a dot to see what you wrote.")}</p>
          : list.loading && !list.data ? <Loading label={tr("Loading entries")} /> : list.error ? <ErrorState onRetry={list.reload} /> : list.data?.length ? (
          <ul className="flex flex-col gap-2">
            {list.data.map((e) => (
              <li key={e.id} className="relative">
                <button onClick={() => open(e.id)} className="w-full rounded-[1.25rem] bg-surface p-4 pe-14 text-start hover:bg-beige">
                  <p className="text-[13px] text-muted">{new Date(e.created_at).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</p>
                  <p className="mt-0.5 font-display text-[18px] text-ink">{e.title || e.prompt || (e.kind === "gratitude" ? tr("Gratitude") : tr("Untitled"))}</p>
                  <p className="mt-0.5 line-clamp-2 text-[15px] text-ink-soft">{e.body}</p>
                </button>
                <button onClick={() => star(e)} aria-pressed={!!e.favourite} aria-label={e.favourite ? tr("Saved. Remove from saved") : tr("Save this entry")}
                  className={cx("absolute end-2 top-2 grid h-11 w-11 place-items-center rounded-full text-[20px]", e.favourite ? "text-amber" : "text-muted")}>{e.favourite ? "★" : "☆"}</button>
              </li>
            ))}
          </ul>
        ) : view === "favourites" ? <EmptyState title={tr("Nothing saved yet")}>{tr("Tap the star on an entry you'd like to come back to.")}</EmptyState>
          : <EmptyState title={query ? tr("Nothing found") : tr("Nothing here yet")}>{query ? tr("Try a different word.") : tr("Whenever you’re ready, write a line or two. It doesn’t need to be perfect.")}</EmptyState>}
      </section>
      <p className="px-1 text-[13px] text-muted">{tr("Your journal is private and encrypted. It's never shared, and never used for EUNOIA Twin.")}</p>
    </div>
  );
}

function Calendar({ selected, onPick }: { selected: string | null; onPick: (d: string) => void }) {
  const [m, setM] = useState(() => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), 1); });
  const key = `${m.getFullYear()}-${String(m.getMonth() + 1).padStart(2, "0")}`;
  const cal = useApi<any>(`/journal/calendar?month=${key}`);
  const days = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate();
  const lead = (m.getDay() + 6) % 7;
  const shift = (n: number) => setM(new Date(m.getFullYear(), m.getMonth() + n, 1));
  return (
    <section className="rounded-[1.25rem] bg-surface p-4" aria-label={tr("Journal calendar")}>
      <div className="mb-2 flex items-center justify-between">
        <button onClick={() => shift(-1)} aria-label={tr("Previous month")} className="rtl-flip h-11 w-11 rounded-full text-muted">‹</button>
        <p className="font-display text-lg">{m.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p>
        <button onClick={() => shift(1)} aria-label={tr("Next month")} className="rtl-flip h-11 w-11 rounded-full text-muted">›</button>
      </div>
      <div className="grid grid-cols-7 text-center text-[12px] text-muted">{["M", "T", "W", "T", "F", "S", "S"].map((d, i) => <span key={i} className="py-1">{d}</span>)}</div>
      <div className="grid grid-cols-7 gap-y-1 text-center">
        {Array.from({ length: lead }, (_, i) => <span key={`l${i}`} />)}
        {Array.from({ length: days }, (_, i) => {
          const d = `${key}-${String(i + 1).padStart(2, "0")}`;
          const n = cal.data?.days?.[d] ?? 0;
          return (
            <button key={d} disabled={!n} onClick={() => onPick(d)} aria-label={`${i + 1}${n ? `, ${n} ${n === 1 ? "entry" : "entries"}` : ""}`}
              className={cx("mx-auto flex h-10 w-10 flex-col items-center justify-center rounded-full text-[14px]", selected === d ? "bg-primary text-primary-foreground" : n ? "font-medium text-ink hover:bg-beige" : "text-muted")}>
              {i + 1}{n > 0 && <span className={cx("mt-0.5 h-1 w-1 rounded-full", selected === d ? "bg-primary-foreground" : "bg-primary")} />}
            </button>);
        })}
      </div>
    </section>
  );
}

function Editor({ entry, prompts, onClose }: { entry: any; prompts: any; onClose: (s: SafetyPayload | null) => void }) {
  const [e, setE] = useState(entry);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => setE(entry), [entry]);
  async function save() {
    setBusy(true);
    setError(null);
    try {
      const body = { title: e.title || null, body: e.body, prompt: e.prompt, tags: e.tags, mood: e.mood ?? null, kind: e.kind ?? "free" };
      const r = e.id ? await put(`/journal/${e.id}`, body) : await post("/journal", body);
      if (!e.id) track("journal_entry");
      onClose(r.safety && r.safety.level !== "check_in" ? r.safety : null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : tr("Couldn't save."));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mx-auto max-w-2xl pb-4">
      <div className="mb-4 flex items-center justify-between">
        <button onClick={() => onClose(null)} className="inline-flex min-h-11 items-center gap-1 text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("Journal")}</button>
        <div className="flex gap-1">
          {e.id && <Button variant="ghost" size="sm" onClick={async () => { if (confirm(tr("Delete this entry permanently?"))) { await del(`/journal/${e.id}`); onClose(null); } }}>{tr("Delete")}</Button>}
          <Button size="sm" onClick={save} loading={busy} disabled={!e.body.trim()}>{tr("Save")}</Button>
        </div>
      </div>
      {e.prompt && <p className="mb-3 font-display text-[21px] leading-snug text-ink">{e.prompt}</p>}
      <label htmlFor="jt" className="sr-only">{tr("Title (optional)")}</label>
      <Input id="jt" placeholder={tr("Title (optional)")} className="mb-2" value={e.title || ""} maxLength={200} onChange={(x) => setE({ ...e, title: x.target.value })} />
      <label htmlFor="jb" className="sr-only">{tr("Your entry")}</label>
      <Textarea id="jb" autoFocus={!e.id} className="min-h-[45dvh] text-[17px]" placeholder={tr("Start writing…")} value={e.body} maxLength={20000} onChange={(x) => setE({ ...e, body: x.target.value })} />
      <div className="mt-3"><ErrorText error={error} /></div>
      <div className="mt-3 flex flex-col gap-2">
        {!e.id && prompts && !e.prompt && (
          <Disclosure summary={tr("Add a prompt (optional)")} className="bg-beige">
            <div className="flex flex-col gap-1">
              {Array.from(new Set([...(prompts.everyday ?? []), ...prompts.prompts])).slice(0, 6).map((p: string) => (
                <button key={p} onClick={() => setE({ ...e, prompt: p, kind: /grateful/i.test(p) ? "gratitude" : "reflection" })} className="min-h-11 rounded-xl px-3 py-2 text-start text-[15px] text-ink-soft hover:bg-surface">{p}</button>
              ))}
            </div>
          </Disclosure>
        )}
        <Disclosure summary={e.tags.length ? tr("Tags: {v}", { v: e.tags.map((t: string) => t.replace("_", " ")).join(", ") }) : tr("Add tags (optional)")} className="bg-beige">
          <div className="flex flex-wrap gap-2">
            {TAGS.map((t) => <Chip key={t} selected={e.tags.includes(t)} onClick={() => setE({ ...e, tags: e.tags.includes(t) ? e.tags.filter((x: string) => x !== t) : [...e.tags, t] })}>{t.replace("_", " ")}</Chip>)}
          </div>
        </Disclosure>
      </div>
      <p className="mt-3 px-1 text-[13px] text-muted">{tr("Private and encrypted. Only you can read this.")}</p>
    </div>
  );
}
