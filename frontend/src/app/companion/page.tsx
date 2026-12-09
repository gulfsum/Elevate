"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, ButtonLink, Card, ErrorText, Loading, Notice, Textarea, cx } from "@/components/ui";
import { ApiError, del, get, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { SafetyPayload } from "@/lib/types";

interface Msg { id: string; role: "user" | "assistant" | "safety"; content: string; created_at: string; feedback: number | null; provider: string | null }

export default function Companion() {
  return <AppShell><CompanionInner /></AppShell>;
}

function CompanionInner() {
  const status = useApi<any>("/companion/status");
  const convs = useApi<any[]>("/companion/conversations");
  const [active, setActive] = useState<string | null>(null);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);
  const [refs, setRefs] = useState<{ slug: string; title: string; type: string }[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => { if (!active && convs.data?.length) setActive(convs.data[0].id); }, [convs.data, active]);
  useEffect(() => {
    if (!active) { setMsgs([]); return; }
    get(`/companion/conversations/${active}`).then((c) => setMsgs(c.messages)).catch(() => setMsgs([]));
    setSafety(null); setRefs([]);
  }, [active]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [msgs, busy]);

  async function newConversation() {
    const c = await post("/companion/conversations");
    await convs.reload();
    setActive(c.id);
  }

  async function send(e?: React.FormEvent) {
    e?.preventDefault();
    if (!text.trim() || busy) return;
    let cid = active;
    if (!cid) { const c = await post("/companion/conversations"); cid = c.id; setActive(c.id); }
    const content = text.trim();
    setText("");
    setBusy(true);
    setError(null);
    const optimistic: Msg = { id: "tmp", role: "user", content, created_at: new Date().toISOString(), feedback: null, provider: null };
    setMsgs((m) => [...m, optimistic]);
    try {
      const r = await post(`/companion/conversations/${cid}/messages`, { content });
      setMsgs((m) => [...m.filter((x) => x.id !== "tmp"), r.user_message, r.reply]);
      setSafety(r.safety && r.safety.level !== "check_in" ? r.safety : null);
      setRefs(r.references || []);
      status.reload(); convs.reload();
    } catch (err) {
      setMsgs((m) => m.filter((x) => x.id !== "tmp"));
      setText(content);
      setError(err instanceof ApiError ? err.message : "Couldn't send your message.");
    } finally {
      setBusy(false);
    }
  }

  async function feedback(m: Msg, helpful: boolean) {
    await post(`/companion/messages/${m.id}/feedback`, { helpful });
    setMsgs((all) => all.map((x) => (x.id === m.id ? { ...x, feedback: helpful ? 1 : -1 } : x)));
  }

  if (status.loading) return <Loading />;
  const st = status.data;
  const noAllowance = st && st.monthly_allowance === 0;

  return (
    <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
      <aside className="hidden lg:block">
        <Button variant="secondary" size="sm" className="mb-4 w-full" onClick={newConversation}>New conversation</Button>
        <ul className="flex flex-col gap-1">
          {(convs.data ?? []).map((c) => (
            <li key={c.id} className="group flex items-center">
              <button onClick={() => setActive(c.id)} className={cx("flex-1 truncate rounded-xl px-3 py-2 text-left text-sm", active === c.id ? "bg-beige text-ink" : "text-ink-soft hover:bg-beige/60")}>{c.title}</button>
              <button aria-label="Delete conversation" className="px-2 text-muted opacity-0 group-hover:opacity-100 focus:opacity-100"
                onClick={async () => { await del(`/companion/conversations/${c.id}`); if (active === c.id) setActive(null); convs.reload(); }}>×</button>
            </li>
          ))}
        </ul>
      </aside>
      <section className="flex min-h-[70dvh] flex-col">
        <header className="mb-4">
          <h1 className="text-3xl">Companion</h1>
          <p className="text-sm text-muted">A reflective space to think things through. It's an AI, not a therapist, and it can't help in an emergency.</p>
          {st?.is_mock && <p className="mt-2 inline-block rounded-full bg-amber-soft px-3 py-1 text-xs text-amber">Development mode: replies come from a mock, not a real AI model.</p>}
        </header>

        {!st?.ai_consent && <Notice tone="amber" title="AI processing is off">To chat with the companion, allow AI processing in <Link className="underline" href="/settings">Settings</Link>. Safety support works either way.</Notice>}
        {noAllowance && <Card className="mb-4"><p className="mb-3 text-ink-soft">The companion is part of Premium and Elite. If you're struggling right now, support is free: <Link href="/help" className="underline">Get help now</Link>.</p><ButtonLink href="/billing" size="sm">See plans</ButtonLink></Card>}

        <div className="flex-1 space-y-4 overflow-y-auto pb-4" aria-live="polite">
          {msgs.length === 0 && !noAllowance && (
            <div className="rounded-[1.25rem] border border-dashed border-line p-8 text-center text-ink-soft">
              <p className="font-display text-xl text-ink">What's on your mind?</p>
              <p className="mt-2 text-sm">You might start with something that happened today, a feeling that keeps coming back, or a goal you're working on.</p>
            </div>
          )}
          {msgs.map((m) => (
            <div key={m.id} className={cx("flex", m.role === "user" ? "justify-end" : "justify-start")}>
              <div className={cx("max-w-[85%] whitespace-pre-line rounded-2xl px-4 py-3 text-[15px] leading-relaxed",
                m.role === "user" ? "bg-ink text-ivory" : m.role === "safety" ? "border border-alert/30 bg-alert-soft text-ink" : "border border-line bg-paper text-ink")}>
                {m.content}
                {m.role === "assistant" && m.id !== "tmp" && (
                  <div className="mt-2 flex gap-3 text-xs text-muted">
                    <button onClick={() => feedback(m, true)} aria-pressed={m.feedback === 1} className={m.feedback === 1 ? "text-sage" : ""}>Helpful</button>
                    <button onClick={() => feedback(m, false)} aria-pressed={m.feedback === -1} className={m.feedback === -1 ? "text-alert" : ""}>Not helpful</button>
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && <div className="text-sm text-muted">Thinking…</div>}
          {safety && <SafetyPanel safety={safety} />}
          {refs.length > 0 && (
            <div className="text-xs text-muted">Related in the library: {refs.filter((r) => r.type === "article").map((r) => <Link key={r.slug} href={`/library/article?slug=${r.slug}`} className="mr-2 underline">{r.title}</Link>)}
              {refs.filter((r) => r.type === "intervention").map((r) => <span key={r.slug} className="mr-2">{r.title}</span>)}</div>
          )}
          <div ref={endRef} />
        </div>
        <ErrorText error={error} />
        <form onSubmit={send} className="sticky bottom-20 mt-2 flex items-end gap-2 bg-ivory pt-2 lg:bottom-0">
          <Textarea aria-label="Message" className="min-h-14" rows={2} maxLength={4000} value={text} placeholder="Write freely…"
            onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
          <Button type="submit" loading={busy} disabled={!text.trim()}>Send</Button>
        </form>
        {st && st.monthly_allowance > 0 && <p className="mt-2 text-xs text-muted">{st.used_this_month} of {st.monthly_allowance} messages used this month.</p>}
      </section>
    </div>
  );
}
