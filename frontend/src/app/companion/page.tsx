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

  async function send(e?: React.FormEvent, starter?: string) {
    e?.preventDefault();
    const raw = starter ?? text;
    if (!raw.trim() || busy) return;
    let cid = active;
    if (!cid) { const c = await post("/companion/conversations"); cid = c.id; setActive(c.id); }
    const content = raw.trim();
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

  const STARTERS = ["I’m not sure how I’m feeling.", "I’ve had a difficult day.", "I want to understand something about myself.", "I just need someone to listen."];
  const composer = (
    <form onSubmit={send} className="sticky bottom-20 mt-2 flex items-end gap-2 bg-ivory pt-2 lg:bottom-0">
      <Textarea aria-label="Message" className="min-h-14" rows={2} maxLength={4000} value={text} placeholder="Write whatever is on your mind…"
        disabled={noAllowance || !st?.ai_consent} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
      <Button type="submit" loading={busy} disabled={!text.trim()} className="min-h-12 bg-cream text-forest hover:bg-cream/90">Send</Button>
    </form>
  );
  const notices = (<>
    {st?.is_mock && <p className="mb-3 inline-block rounded-full bg-amber-soft px-3 py-1 text-xs text-amber">Development mode: replies come from a mock, not a real AI model.</p>}
    {!st?.ai_consent && <Notice tone="amber" title="AI processing is off">To chat with the companion, allow AI processing in <Link className="underline" href="/settings">Settings</Link>. Safety support works either way.</Notice>}
    {noAllowance && <Card className="mb-4"><p className="mb-3 text-ink-soft">The companion is part of Premium and Elite. If you&apos;re struggling right now, support is free: <Link href="/help" className="underline">Get help now</Link>.</p><ButtonLink href="/billing" size="sm">See plans</ButtonLink></Card>}
  </>);

  if (!active)
    return (
      <div className="flex min-h-[70dvh] flex-col gap-5">
        <header className="rise pt-2">
          <p className="text-[12px] font-medium uppercase tracking-[0.16em] text-sage">Companion</p>
          <h1 className="mt-2 text-[34px] leading-tight">Talk about anything on your mind.</h1>
          <p className="mt-2 text-[16px] text-ink-soft">I&apos;m here to listen and help you think things through, at your pace.</p>
        </header>
        {notices}
        {!noAllowance && st?.ai_consent && (
          <section aria-label="Ways to start">
            <p className="mb-2 px-1 text-[13px] text-muted">Not sure where to begin? Try one of these:</p>
            <div className="flex flex-col gap-2">
              {STARTERS.map((x) => (
                <button key={x} onClick={() => send(undefined, x)} disabled={busy}
                  className="min-h-12 rounded-2xl bg-paper px-4 py-3 text-left text-[15px] text-ink transition-colors hover:bg-beige/70">{x}</button>))}
            </div>
          </section>
        )}
        <ErrorText error={error} />
        {composer}
        {(convs.data ?? []).length > 0 && (
          <section aria-labelledby="prev-h">
            <h2 id="prev-h" className="mb-2 px-1 text-[12px] font-medium uppercase tracking-[0.14em] text-muted">Previous conversations</h2>
            <ul className="rounded-2xl bg-paper/70">
              {(convs.data ?? []).slice(0, 6).map((c) => (
                <li key={c.id} className="border-t border-line first:border-t-0">
                  <button onClick={() => setActive(c.id)} className="flex min-h-12 w-full items-center justify-between gap-3 px-4 py-2 text-left">
                    <span className="truncate text-[15px] text-ink-soft">{c.title}</span><span aria-hidden="true" className="text-muted">›</span>
                  </button>
                </li>))}
            </ul>
          </section>
        )}
        <p className="px-1 text-[13px] leading-relaxed text-muted">
          Your conversations are private and encrypted. The companion is an AI, not a therapist, and it can&apos;t help in an emergency.
          If you&apos;re in danger or thinking about harming yourself, <Link href="/help" className="text-alert underline">get help now</Link>.
        </p>
      </div>
    );

  return (
    <div className="flex min-h-[70dvh] flex-col">
      <header className="mb-3 flex items-center justify-between">
        <button onClick={() => { setActive(null); convs.reload(); }} className="min-h-11 text-[15px] text-muted">← Conversations</button>
        <button onClick={newConversation} className="min-h-11 text-[15px] text-sage">New conversation</button>
      </header>
      {notices}
      <div className="flex-1 space-y-4 overflow-y-auto pb-4" aria-live="polite">
        {msgs.length === 0 && !busy && <p className="py-10 text-center font-display text-xl text-ink">What&apos;s on your mind?</p>}
        {msgs.map((m) => (
          <div key={m.id} className={cx("flex", m.role === "user" ? "justify-end" : "justify-start")}>
            <div className={cx("max-w-[85%] whitespace-pre-line rounded-2xl px-4 py-3 text-[15px] leading-relaxed",
              m.role === "user" ? "bg-sage-soft text-ink" : m.role === "safety" ? "border border-alert/30 bg-alert-soft text-ink" : "bg-paper text-ink")}>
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
          <div className="text-xs text-muted">Related in the library: {refs.filter((r) => r.type === "article").map((r) => <Link key={r.slug} href={`/library/article?slug=${r.slug}`} className="mr-2 underline">{r.title}</Link>)}</div>
        )}
        <div ref={endRef} />
      </div>
      <ErrorText error={error} />
      {composer}
      <p className="mt-2 text-xs text-muted">An AI companion, not a therapist. <Link href="/help" className="underline">Get help now</Link> if you&apos;re in danger.{st && st.monthly_allowance > 0 ? ` · ${st.used_this_month} of ${st.monthly_allowance} messages this month` : ""}</p>
    </div>
  );
}
