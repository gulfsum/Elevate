"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Logo } from "@/components/AppShell";
import { ResourceList, SafetyPanel } from "@/components/SafetyPanel";
import { Chip, Loading, Textarea, cx } from "@/components/ui";
import { get, post } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { CrisisResources } from "@/lib/types";

/** I Need a Moment. Public, free and deterministic: works without signing in, and every screen can be stopped. */
export default function Moment() {
  const { user } = useAuth();
  const [opts, setOpts] = useState<any>(null);
  const [flow, setFlow] = useState<any>(null);
  const [i, setI] = useState(0);
  const [res, setRes] = useState<CrisisResources | null>(null);
  const top = useRef<HTMLDivElement>(null);
  useEffect(() => { get("/moment").then(setOpts).catch(() => setOpts({ error: true })); }, []);
  useEffect(() => { get<CrisisResources>(`/safety/resources${user?.country ? `?country=${user.country}` : ""}`).then(setRes).catch(() => null); }, [user]);
  useEffect(() => { top.current?.focus(); window.scrollTo(0, 0); }, [flow, i]);
  const emergency = res?.emergency?.[0];
  const home = user ? "/dashboard" : "/";

  async function choose(key: string) { setFlow(await get(`/moment/${key}`)); setI(0); }
  const stop = () => { setFlow(null); setI(0); };

  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col px-5 pb-[max(env(safe-area-inset-bottom),24px)] pt-[max(env(safe-area-inset-top),16px)]">
      <header className="mb-4 flex min-h-12 items-center justify-between">
        <Logo sub={false} />
        <Link href={home} className="inline-flex min-h-11 items-center px-1 text-[15px] text-ink-soft">{flow ? tr("Close") : tr("Back")}</Link>
      </header>

      {/* Urgent help is always one tap away, on every screen of every flow. */}
      <div className="rounded-2xl border border-alert/30 bg-alert-soft px-4 py-3">
        <p className="text-[15px] text-ink"><span className="font-semibold">{tr("In danger right now?")}</span>{" "}
          {emergency?.phone ? <>{tr("Call")}{" "}<a href={`tel:${emergency.phone.split(" ")[0]}`} className="font-semibold text-alert underline">{emergency.phone.split(" ")[0]}</a>.</> : tr("Call your local emergency number.")}</p>
        <Link href="/help" className="mt-1 inline-flex min-h-11 items-center text-[15px] font-semibold text-alert underline">{tr("I might not be safe")}</Link>
      </div>

      <div ref={top} tabIndex={-1} className="flex flex-1 flex-col outline-none">
        {!flow ? (
          !opts ? <Loading /> : opts.error ? (
            <p className="mt-8 text-[16px] text-ink-soft">{tr("We couldn't load this right now. Try slowing your breathing, and name five things you can see. If you're in danger, call your local emergency number.")}</p>
          ) : (<>
            <h1 className="mt-8 text-[30px] leading-tight">{opts.question}</h1>
            <p className="mt-2 text-[15px] text-ink-soft">{tr("Choose whatever fits best. You can stop at any point.")}</p>
            <ul className="mt-5 flex flex-col gap-2">
              {opts.options.map((o: any) => (
                <li key={o.key}><button onClick={() => choose(o.key)} className="flex min-h-14 w-full items-center justify-between rounded-2xl bg-surface px-5 text-start text-[17px] text-ink hover:bg-beige">
                  {o.label}<span aria-hidden="true" className="rtl-flip text-muted">›</span></button></li>))}
            </ul>
            <p className="mt-6 text-[13px] text-muted">{opts.note}</p>
          </>)
        ) : (
          <Flow flow={flow} i={i} setI={setI} stop={stop} res={res} signedIn={!!user} home={home} choose={choose} />
        )}
      </div>
    </div>
  );
}

function Flow({ flow, i, setI, stop, res, signedIn, home, choose }: any) {
  const st = flow.steps[i];
  const [text, setText] = useState("");
  const [safety, setSafety] = useState<any>(null);
  const [picked, setPicked] = useState<string[]>([]);
  const [showAlt, setShowAlt] = useState(false);
  const last = i === flow.steps.length - 1;
  async function next() {
    if (st.type === "write" && text.trim()) {
      try { const r = await post("/moment/check", { text }); if (r.safety) { setSafety(r.safety); return; } } catch { /* the flow continues */ }
    }
    setText(""); setPicked([]); setShowAlt(false); setI(i + 1);
  }
  return (
    <div className="mt-6 flex flex-1 flex-col" key={i}>
      <div className="flex items-center gap-1" aria-hidden="true">{flow.steps.map((_: any, k: number) => <span key={k} className={cx("h-1.5 flex-1 rounded-full", k <= i ? "bg-primary" : "bg-beige")} />)}</div>
      <p className="mt-4 text-[14px] font-medium text-sage">{flow.label}</p>
      <h1 className="mt-2 text-[28px] leading-tight">{st.title}</h1>
      {st.text && <p className="mt-4 text-[18px] leading-relaxed text-ink">{st.text}</p>}
      {st.steps && <ol className="mt-4 flex flex-col gap-3">{st.steps.map((t: string, k: number) => (
        <li key={k} className="flex gap-3 text-[18px] leading-relaxed text-ink"><span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-programme text-[13px]">{k + 1}</span>{t}</li>))}</ol>}
      {st.type === "orientation" && <p className="mt-4 rounded-2xl bg-reflection px-4 py-3 text-[16px] text-ink">{tr("Today is")}{" "}{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}.</p>}
      {st.type === "breathing" && (<>
        <button onClick={() => setShowAlt(!showAlt)} className="mt-3 min-h-11 self-start text-[15px] text-sage underline">{showAlt ? tr("Back to breathing") : tr("I'd rather not focus on my breathing")}</button>
        {showAlt && <p className="rounded-2xl bg-reflection px-4 py-3 text-[16px] text-ink">{st.alternative}</p>}
      </>)}
      {(st.type === "one_thing" || st.type === "feelings") && (
        <div className="mt-4 flex flex-wrap gap-2" role="group" aria-label={st.title}>
          {st.options.map((o: string) => <Chip key={o} selected={picked.includes(o)} onClick={() => setPicked(picked.includes(o) ? picked.filter((x) => x !== o) : [...picked, o])}>{o}</Chip>)}
        </div>)}
      {st.type === "one_thing" && picked.length > 0 && <p className="mt-3 text-[15px] text-ink-soft">{tr("Good choice. Do that now if you can, then come back if you like.")}</p>}
      {st.type === "write" && (<>
        <p className="mt-3 text-[15px] text-ink-soft">{st.prompt}</p>
        <label htmlFor="w" className="sr-only">{tr("Write it out")}</label>
        <Textarea id="w" className="mt-3 min-h-40 text-[16px]" value={text} onChange={(e) => setText(e.target.value)} maxLength={5000} />
      </>)}
      {safety && <div className="mt-4"><SafetyPanel safety={safety} /></div>}
      {st.type === "contact" && (
        <div className="mt-4 flex flex-col gap-2">
          {signedIn ? <Link href="/support-circle" className="flex min-h-12 items-center justify-between rounded-2xl bg-surface px-4 text-[16px] text-ink">{tr("Open my Support Circle")}<span aria-hidden="true">›</span></Link>
            : <p className="text-[15px] text-ink-soft">{tr("You can call or message them from your phone as usual.")}</p>}
          <p className="text-[13px] text-muted">{tr("EUNOIA never contacts anyone for you.")}</p>
        </div>)}
      {st.type === "professional" && res && <div className="mt-4"><ResourceList resources={res} compact /></div>}
      {st.type === "companion" && (signedIn ? <Link href="/companion" className="mt-4 flex min-h-12 items-center justify-between rounded-2xl bg-surface px-4 text-[16px] text-ink">{tr("Open the companion")}<span aria-hidden="true">›</span></Link>
        : <p className="mt-4 text-[15px] text-ink-soft">{tr("The companion is available after signing in.")}</p>)}

      <div className="mt-auto flex flex-col gap-2 pt-8">
        {!last ? (<>
          <button onClick={next} className="flex min-h-12 w-full items-center justify-center rounded-full bg-primary px-5 text-[16px] font-medium text-primary-foreground hover:bg-primary-hover">{st.optional ? tr("Next, or skip") : tr("Next")}</button>
          <div className="flex justify-between text-[15px]">
            {i > 0 ? <button onClick={() => setI(i - 1)} className="min-h-11 px-1 text-muted">{tr("← Back")}</button> : <span />}
            <button onClick={stop} className="min-h-11 px-1 text-muted">{tr("Stop")}</button>
          </div>
        </>) : (<>
          <Link href={home} className="flex min-h-12 w-full items-center justify-center rounded-full bg-primary px-5 text-[16px] font-medium text-primary-foreground">{signedIn ? tr("Back to Home") : tr("Done")}</Link>
          <button onClick={stop} className="min-h-11 text-[15px] font-medium text-sage">{tr("Try something else")}</button>
          {signedIn && <Link href="/audio?play=grounding" className="flex min-h-11 items-center justify-center text-[15px] text-sage">{tr("Listen to a short grounding")}</Link>}
        </>)}
      </div>
    </div>
  );
}
