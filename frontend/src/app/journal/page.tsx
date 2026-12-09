"use client";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, Card, Chip, EmptyState, ErrorText, Input, Loading, PageHeader, Textarea, cx } from "@/components/ui";
import { ApiError, del, get, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { SafetyPayload } from "@/lib/types";

const TAGS = ["gratitude", "self_compassion", "patterns", "values", "worry", "strengths", "relationships", "sleep", "work", "family"];

export default function Journal() {
  return <AppShell><JournalInner /></AppShell>;
}

function JournalInner() {
  const [kind, setKind] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  useEffect(() => { const t = setTimeout(() => setQuery(q.trim()), 300); return () => clearTimeout(t); }, [q]);
  const qs = new URLSearchParams({ ...(kind ? { kind } : {}), ...(query ? { q: query } : {}) }).toString();
  const list = useApi<any[]>(`/journal${qs ? `?${qs}` : ""}`);
  const prompts = useApi<any>("/journal/prompts");
  const [editing, setEditing] = useState<any | null>(null);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);

  async function open(id: string) { setEditing(await get(`/journal/${id}`)); setSafety(null); }

  if (editing) return <Editor entry={editing} prompts={prompts.data} onClose={(s) => { setEditing(null); setSafety(s); list.reload(); }} />;
  return (
    <div>
      <PageHeader title="Journal" subtitle="Private and encrypted. Write as much or as little as you like. Never required."
        action={<div className="flex gap-2"><Button onClick={() => setEditing({ title: "", body: "", tags: [], prompt: null, kind: "free" })}>Write</Button>
          <Button variant="secondary" onClick={() => setEditing({ title: "", body: "", tags: ["gratitude"], prompt: "Three things I'm grateful for today", kind: "gratitude" })}>Gratitude</Button></div>} />
      {safety && <div className="mb-6"><SafetyPanel safety={safety} onDismiss={() => setSafety(null)} /></div>}
      <Input aria-label="Search your journal" placeholder="Search your journal" value={q} onChange={(e) => setQ(e.target.value)} className="mb-3" />
      <div className="mb-6 flex flex-wrap gap-2">
        {[[null, "All"], ["free", "Free writing"], ["gratitude", "Gratitude"], ["reflection", "Reflections"]].map(([k, l]) => (
          <Chip key={l} selected={kind === k} onClick={() => setKind(k)}>{l}</Chip>))}
      </div>
      {list.loading ? <Loading /> : list.data?.length ? (
        <ul className="grid gap-3 md:grid-cols-2">
          {list.data.map((e) => (
            <li key={e.id}><button onClick={() => open(e.id)} className="w-full rounded-[1.25rem] border border-line bg-paper p-5 text-left hover:border-sage">
              <p className="text-xs text-muted">{new Date(e.created_at).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" })}</p>
              <p className="mt-1 font-display text-lg text-ink">{e.title || e.prompt || "Untitled"}</p>
              <p className="mt-1 line-clamp-3 text-sm text-ink-soft">{e.body}</p>
            </button></li>
          ))}
        </ul>
      ) : <EmptyState title="Your journal is empty">Writing things down can make thoughts feel more manageable. Try a guided prompt to start.</EmptyState>}
    </div>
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
