"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, Card, Chip, EmptyState, ErrorText, Input, Loading, Textarea, cx } from "@/components/ui";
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
  return (
    <div className="flex flex-col gap-5 pb-4">
      <header className="rise pt-2">
        <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">Journal</p>
        <h1 className="mt-2 text-[34px] leading-tight">Your private space.</h1>
        <p className="mt-2 text-[16px] text-ink-soft">Write whatever is on your mind. There is no right or wrong way to begin.</p>
      </header>
      <button onClick={() => setEditing(blank)} className="flex min-h-12 w-full items-center justify-center rounded-full bg-cream px-5 text-[16px] font-medium text-forest">Write an entry</button>
      {safety && <SafetyPanel safety={safety} onDismiss={() => setSafety(null)} />}

      {prompt && (
        <section className="rounded-[1.4rem] bg-paper p-5" aria-label="A prompt for today">
          <p className="text-[12px] uppercase tracking-[0.14em] text-muted">A prompt, if you&apos;d like one</p>
          <p className="mt-2 font-display text-[21px] leading-snug">{prompt}</p>
          <div className="mt-3 flex gap-4 text-sm">
            <button onClick={() => setEditing({ ...blank, prompt, kind: "reflection" })} className="text-sage">Write about this →</button>
            <button onClick={() => setPi(pi + 1)} className="text-muted">Another prompt</button>
            <button onClick={() => setEditing({ ...blank, tags: ["gratitude"], prompt: "Three things I'm grateful for today", kind: "gratitude" })} className="text-muted">Gratitude</button>
          </div>
        </section>
      )}

      <div className="flex gap-1 rounded-full bg-paper p-1" role="tablist" aria-label="Journal views">
        {([["entries", "Entries"], ["calendar", "Calendar"], ["favourites", "Favourites"]] as const).map(([k, l]) => (
          <button key={k} role="tab" aria-selected={view === k} onClick={() => { setView(k); setDay(null); }}
            className={cx("min-h-10 flex-1 rounded-full text-sm transition-colors", view === k ? "bg-beige text-ink" : "text-muted")}>{l}</button>))}
      </div>

      {view === "entries" && (<>
        <Input aria-label="Search your journal" placeholder="Search your journal" value={q} onChange={(e) => setQ(e.target.value)} />
        <div className="flex flex-wrap gap-2">
          {[[null, "All"], ["free", "Free writing"], ["gratitude", "Gratitude"], ["reflection", "Reflections"]].map(([k, l]) => (
            <Chip key={l} selected={kind === k} onClick={() => setKind(k)}>{l}</Chip>))}
        </div>
      </>)}
      {view === "calendar" && <Calendar selected={day} onPick={setDay} />}

      {view === "calendar" && !day ? <p className="px-1 text-sm text-muted">Tap a day with a dot to see what you wrote.</p>
        : list.loading && !list.data ? <Loading /> : list.data?.length ? (
        <ul className="flex flex-col gap-3">
          {list.data.map((e) => (
            <li key={e.id} className="relative">
              <button onClick={() => open(e.id)} className="w-full rounded-[1.25rem] bg-paper p-5 pr-14 text-left hover:bg-beige/60">
                <p className="text-xs text-muted">{new Date(e.created_at).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</p>
                <p className="mt-1 font-display text-lg text-ink">{e.title || e.prompt || "Untitled"}</p>
                <p className="mt-1 line-clamp-2 text-sm text-ink-soft">{e.body}</p>
              </button>
              <button onClick={() => star(e)} aria-pressed={!!e.favourite} aria-label={e.favourite ? "Remove from favourites" : "Add to favourites"}
                className={cx("absolute right-3 top-3 grid h-11 w-11 place-items-center rounded-full text-lg", e.favourite ? "text-amber" : "text-muted")}>{e.favourite ? "★" : "☆"}</button>
            </li>
          ))}
        </ul>
      ) : view === "favourites" ? <EmptyState title="No favourites yet">Tap the star on an entry you&apos;d like to come back to.</EmptyState>
        : <EmptyState title={query ? "Nothing found" : "Nothing here yet"}>{query ? "Try a different word." : "Whenever you’re ready, write a line or two. It doesn’t need to be perfect."}</EmptyState>}
      <p className="px-1 text-[13px] text-muted">Your journal is private and encrypted. It&apos;s never shared, and never used for EUNOIA Twin.</p>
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
    <section className="rounded-[1.4rem] bg-paper p-4" aria-label="Journal calendar">
      <div className="mb-2 flex items-center justify-between">
        <button onClick={() => shift(-1)} aria-label="Previous month" className="h-11 w-11 rounded-full text-muted">‹</button>
        <p className="font-display text-lg">{m.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p>
        <button onClick={() => shift(1)} aria-label="Next month" className="h-11 w-11 rounded-full text-muted">›</button>
      </div>
      <div className="grid grid-cols-7 text-center text-[12px] text-muted">{["M", "T", "W", "T", "F", "S", "S"].map((d, i) => <span key={i} className="py-1">{d}</span>)}</div>
      <div className="grid grid-cols-7 gap-y-1 text-center">
        {Array.from({ length: lead }, (_, i) => <span key={`l${i}`} />)}
        {Array.from({ length: days }, (_, i) => {
          const d = `${key}-${String(i + 1).padStart(2, "0")}`;
          const n = cal.data?.days?.[d] ?? 0;
          return (
            <button key={d} disabled={!n} onClick={() => onPick(d)} aria-label={`${i + 1}${n ? `, ${n} ${n === 1 ? "entry" : "entries"}` : ""}`}
              className={cx("mx-auto flex h-10 w-10 flex-col items-center justify-center rounded-full text-[14px]", selected === d ? "bg-cream text-forest" : n ? "text-ink hover:bg-beige" : "text-muted/60")}>
              {i + 1}{n > 0 && <span className={cx("mt-0.5 h-1 w-1 rounded-full", selected === d ? "bg-forest" : "bg-sage")} />}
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
      onClose(r.safety && r.safety.level !== "check_in" ? r.safety : null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't save.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-6 flex items-center justify-between">
        <Button variant="ghost" onClick={() => onClose(null)}>← Back</Button>
        <div className="flex gap-2">
          {e.id && <Button variant="ghost" onClick={async () => { if (confirm("Delete this entry permanently?")) { await del(`/journal/${e.id}`); onClose(null); } }}>Delete</Button>}
          <Button onClick={save} loading={busy} disabled={!e.body.trim()}>Save</Button>
        </div>
      </div>
      {!e.id && prompts && (
        <Card className="mb-4">
          <p className="mb-2 text-xs uppercase tracking-wider text-muted">Need a starting point? (optional)</p>
          <div className="flex flex-col gap-2">
            {Array.from(new Set([...(prompts.everyday ?? []), ...prompts.prompts])).slice(0, 6).map((p: string) => (
              <button key={p} onClick={() => setE({ ...e, prompt: e.prompt === p ? null : p, kind: e.kind === "gratitude" ? "gratitude" : e.prompt === p ? "free" : "reflection" })} className={cx("rounded-xl px-3 py-2 text-left text-sm", e.prompt === p ? "bg-beige" : "hover:bg-ivory")}>{p}</button>
            ))}
          </div>
        </Card>
      )}
      {e.prompt && <p className="mb-3 font-display text-xl text-ink">{e.prompt}</p>}
      <Input aria-label="Title" placeholder="Title (optional)" className="mb-3" value={e.title || ""} maxLength={200} onChange={(x) => setE({ ...e, title: x.target.value })} />
      <Textarea aria-label="Entry" className="min-h-72" placeholder="Start writing…" value={e.body} maxLength={20000} onChange={(x) => setE({ ...e, body: x.target.value })} />
      <div className="mt-4 flex flex-wrap gap-2">
        {TAGS.map((t) => <Chip key={t} selected={e.tags.includes(t)} onClick={() => setE({ ...e, tags: e.tags.includes(t) ? e.tags.filter((x: string) => x !== t) : [...e.tags, t] })}>{t.replace("_", " ")}</Chip>)}
      </div>
      <div className="mt-3"><ErrorText error={error} /></div>
    </div>
  );
}
