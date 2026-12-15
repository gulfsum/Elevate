"use client";
import { t as tr } from "@/lib/i18n";
import { track } from "@/lib/analytics";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, ButtonLink, Card, ErrorText, Loading, PageHeader, Sheet, Textarea, cx } from "@/components/ui";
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
  const [showPast, setShowPast] = useState(false);
  const [refs, setRefs] = useState<{ slug: string; title: string; type: string }[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!active) { setMsgs([]); return; }
    get(`/companion/conversations/${active}`).then((c) => setMsgs(c.messages)).catch(() => setMsgs([]));
    setSafety(null); setRefs([]);
  }, [active]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "end" }); }, [msgs, busy]);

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
      track("companion_message");
      setMsgs((m) => [...m.filter((x) => x.id !== "tmp"), r.user_message, r.reply]);
      setSafety(r.safety && r.safety.level !== "check_in" ? r.safety : null);
      setRefs(r.references || []);
      status.reload(); convs.reload();
    } catch (err) {
      setMsgs((m) => m.filter((x) => x.id !== "tmp"));
      setText(content);
      setError(err instanceof ApiError ? err.message : tr("Couldn't send your message."));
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

  const STARTERS = [tr("I’ve had a difficult day."), tr("I’m not sure how I’m feeling."), tr("I want to understand myself better."), tr("I just want to talk.")];
  const canChat = !!st?.ai_consent && !noAllowance;
  const composer = (sticky: boolean) => (
    <form onSubmit={send} className={cx("flex items-end gap-2", sticky && "sticky bottom-[76px] bg-background pt-2 lg:bottom-0")}>
      <label htmlFor="msg" className="sr-only">{tr("Your message")}</label>
      <Textarea id="msg" className="min-h-[56px]" rows={sticky ? 2 : 3} maxLength={4000} value={text} placeholder={tr("Write a message…")}
        disabled={!canChat} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(); } }} />
      <Button type="submit" loading={busy} disabled={!text.trim() || !canChat} className="min-h-[56px]">{tr("Send")}</Button>
    </form>
  );
  const notices = (<>
    {st?.is_mock && <p className="mb-1 inline-block self-start rounded-full bg-amber-soft px-3 py-1 text-[13px] text-amber">{tr("Preview: replies come from a stand-in, not a real AI.")}</p>}
    {noAllowance && <Card tone="quiet"><p className="mb-3 text-[15px] text-ink-soft">{tr("The companion is part of Premium and Elite. If you're struggling right now, support is free:")}{" "}<Link href="/help" className="underline">{tr("Get help now")}</Link>.</p><ButtonLink href="/billing" size="sm" variant="secondary">{tr("See plans")}</ButtonLink></Card>}
  </>);
  const consent = !st?.ai_consent && (
    <Card tone="reflection">
      <h2 className="font-sans text-[16px] font-semibold text-ink">{tr("Before your first conversation")}</h2>
      <p className="mt-1 text-[15px] leading-relaxed text-ink-soft">{tr("The companion is an AI. To reply, your messages are sent securely to our AI provider. They're encrypted, and never used to train AI models. You can turn this off any time in Settings.")}</p>
      <Button className="mt-4" full loading={busy} onClick={async () => { setBusy(true); try { await post("/users/consents", { consent_type: "ai_processing", granted: true }); await status.reload(); } finally { setBusy(false); } }}>{tr("Turn on the companion")}</Button>
    </Card>
  );
  const past = convs.data ?? [];

  if (!active)
    return (
      <div className="flex flex-col gap-4 pb-4">
        <PageHeader title={tr("What’s on your mind?")} subtitle={tr("Talk it through, at your own pace.")} />
        {notices}
        {consent || (<>
          {composer(false)}
          {canChat && (
            <section aria-labelledby="starters-h">
              <h2 id="starters-h" className="mb-2 px-1 font-sans text-[14px] text-muted">{tr("Or start with")}</h2>
              <div className="flex flex-wrap gap-2">
                {STARTERS.map((x) => (
                  <button key={x} onClick={() => send(undefined, x)} disabled={busy}
                    className="min-h-11 rounded-full border border-border-strong/60 bg-surface px-4 text-start text-[15px] text-ink hover:bg-beige">{x}</button>))}
              </div>
            </section>
          )}
        </>)}
        <ErrorText error={error} />
        {past.length > 0 && (
          <button onClick={() => setShowPast(true)} className="flex min-h-14 items-center justify-between gap-3 rounded-[1.25rem] bg-surface px-4 text-start hover:bg-beige">
            <span className="flex items-center gap-3 text-[15px] text-ink">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden="true" className="text-sage"><path d="M3 12a9 9 0 1 0 3-6.7M3 4v4h4M12 8v4l3 2" /></svg>{tr("Past chats")}{" "}<span className="text-muted">({past.length})</span></span>
            <span aria-hidden="true" className="rtl-flip text-muted">›</span>
          </button>
        )}
        <p className="px-1 text-[13px] leading-relaxed text-muted">{tr("Private and encrypted. The companion is an AI, not a therapist, and can't help in an emergency. If you're in danger,")}{" "}<Link href="/help" className="font-medium text-alert underline">{tr("get help now")}</Link>.
        </p>
        <Sheet open={showPast} onClose={() => setShowPast(false)} title={tr("Past chats")}>
          <ul className="overflow-hidden rounded-2xl bg-surface">
            {past.map((c) => (
              <li key={c.id} className="border-t border-line first:border-t-0">
                <button onClick={() => { setShowPast(false); setActive(c.id); }} className="flex min-h-14 w-full items-center justify-between gap-3 px-4 py-2 text-start hover:bg-beige">
                  <span className="min-w-0"><span className="block truncate text-[15px] text-ink">{c.title}</span>
                    {c.updated_at && <span className="block text-[13px] text-muted">{new Date(c.updated_at).toLocaleDateString(undefined, { day: "numeric", month: "short" })}</span>}</span>
                  <span aria-hidden="true" className="rtl-flip text-muted">›</span>
                </button>
              </li>))}
          </ul>
        </Sheet>
      </div>
    );

  return (
    <div className="flex min-h-[70dvh] flex-col">
      <header className="mb-3 flex items-center justify-between">
        <button onClick={() => { setActive(null); convs.reload(); }} className="inline-flex min-h-11 items-center gap-1 text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("Companion")}</button>
        <button onClick={newConversation} className="min-h-11 px-1 text-[15px] font-medium text-sage">{tr("New chat")}</button>
      </header>
      {notices}
      <div className="flex-1 space-y-4 overflow-y-auto pb-4" aria-live="polite">
        {msgs.length === 0 && !busy && <p className="py-10 text-center font-display text-xl text-ink">{tr("What's on your mind?")}</p>}
        {!st?.ai_consent && consent}
        {msgs.map((m) => (
          <div key={m.id} className={cx("flex", m.role === "user" ? "justify-end" : "justify-start")}>
            <div className={cx("max-w-[85%] whitespace-pre-line rounded-2xl px-4 py-3 text-[15px] leading-relaxed",
              m.role === "user" ? "bg-programme text-ink" : m.role === "safety" ? "border border-alert/30 bg-alert-soft text-ink" : "bg-paper text-ink")}>
              {m.content}
              {m.role === "assistant" && m.id !== "tmp" && (
                <div className="mt-1 flex gap-1 text-[13px] text-muted [&>button]:min-h-10 [&>button]:px-1">
                  <button onClick={() => feedback(m, true)} aria-pressed={m.feedback === 1} className={m.feedback === 1 ? "text-sage" : ""}>{tr("Helpful")}</button>
                  <button onClick={() => feedback(m, false)} aria-pressed={m.feedback === -1} className={m.feedback === -1 ? "text-alert" : ""}>{tr("Not helpful")}</button>
                </div>
              )}
            </div>
          </div>
        ))}
        {busy && <div className="text-sm text-muted">{tr("Thinking…")}</div>}
        {safety && <SafetyPanel safety={safety} />}
        {refs.length > 0 && (
          <div className="text-xs text-muted">{tr("Related in the library:")}{" "}{refs.filter((r) => r.type === "article").map((r) => <Link key={r.slug} href={`/library/article?slug=${r.slug}`} className="me-2 underline">{r.title}</Link>)}</div>
        )}
        <div ref={endRef} />
      </div>
      <ErrorText error={error} />
      {composer(true)}
      <p className="mt-2 text-[13px] text-muted">{tr("An AI companion, not a therapist.")}{" "}<Link href="/help" className="underline">{tr("Get help now")}</Link>{" "}{tr("if you're in danger.")}{st && st.monthly_allowance > 0 ? tr(" · {used_this_month} of {monthly_allowance} messages this month", { used_this_month: st.used_this_month, monthly_allowance: st.monthly_allowance }) : ""}</p>
    </div>
  );
}
