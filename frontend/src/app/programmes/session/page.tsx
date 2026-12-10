"use client";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState } from "react";
import { SafetyPanel } from "@/components/SafetyPanel";
import { FEELINGS } from "@/components/today";
import { ReviewBadge, TechniqueChip } from "@/components/healing";
import { Loading, Notice, ProgressBar, Textarea, cx } from "@/components/ui";
import { ApiError, post, put } from "@/lib/api";
import { useRequireAuth } from "@/lib/auth";
import { useApi } from "@/lib/useApi";

const FEEL_SCORE: Record<string, number> = { great: 9, good: 7, okay: 5, not_great: 3, struggling: 1 };

export default function SessionPage() {
  return <Suspense fallback={<Loading />}><SessionInner /></Suspense>;
}

function SessionInner() {
  const { ready } = useRequireAuth();
  const q = useSearchParams();
  const id = q.get("id"), week = q.get("week"), day = q.get("day"), variant = q.get("variant");
  if (!ready) return <Loading />;
  if (!id || !week || !day) return <Shell onExit={() => history.back()}><p className="text-ink-soft">This session link isn&apos;t complete. <Link className="underline" href="/programmes">Go to your programme</Link>.</p></Shell>;
  return <Player key={`${id}-${week}-${day}-${variant}`} path={`/programmes/${id}/sessions/${week}/${day}`} variant={variant} />;
}

function Shell({ children, onExit, step, total }: { children: React.ReactNode; onExit: () => void; step?: number; total?: number }) {
  return (
    <div className="flex min-h-dvh flex-col bg-ivory">
      <header className="sticky top-0 z-10 flex items-center gap-4 bg-ivory/95 px-5 pb-3 pt-[max(env(safe-area-inset-top),14px)] backdrop-blur">
        <button onClick={onExit} className="flex min-h-11 items-center gap-1.5 rounded-full pr-2 text-[15px] text-ink-soft">
          <span aria-hidden="true" className="text-lg">✕</span> {total ? <>Save &amp; exit</> : "Close"}
        </button>
        {total ? (
          <div className="flex flex-1 items-center gap-1" role="progressbar" aria-label="Session progress" aria-valuenow={(step ?? 0) + 1} aria-valuemin={1} aria-valuemax={total}>
            {Array.from({ length: total }, (_, i) => <span key={i} className={cx("h-1.5 flex-1 rounded-full transition-colors", i <= (step ?? 0) ? "bg-primary" : "bg-beige")} />)}
            <span className="ml-2 shrink-0 text-[13px] tabular-nums text-muted">Step {(step ?? 0) + 1} of {total}</span>
          </div>
        ) : <span className="flex-1" />}
      </header>
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col px-6 pb-[max(env(safe-area-inset-bottom),24px)] pt-6">{children}</main>
    </div>
  );
}

const USEFUL = [[1, "Not really"], [2, "A little"], [3, "Yes"]] as const;

function Player({ path, variant }: { path: string; variant: string | null }) {
  const router = useRouter();
  const s = useApi<any>(variant ? `${path}?variant=${variant}` : path);
  const [step, setStep] = useState<number | null>(null);
  const [answers, setAnswers] = useState<Record<string, any>>({});
  const [done, setDone] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const top = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (s.data && step === null) {
      const p = s.data.progress;
      const last = s.data.steps.length - 1;
      const sameVariant = !s.data.pathway || !p.answers?._variant || p.answers._variant === s.data.variant;
      setStep(sameVariant ? Math.min(p.step ?? 0, last - 1) : 0);
      setAnswers({ ...(p.answers ?? {}), ...(s.data.pathway ? { _variant: s.data.variant } : {}) });
    }
  }, [s.data, step]);
  useEffect(() => { top.current?.focus(); window.scrollTo(0, 0); }, [step]);

  if (s.error) return (
    <Shell onExit={() => router.push("/programmes")}>
      <Notice tone="amber">{s.error.status === 404 ? "We couldn't find this session." : s.error.message}</Notice>
      {s.error.status === 402 && <Link href="/billing" className="mt-4 flex min-h-12 items-center justify-center rounded-full bg-primary px-5 font-medium text-primary-foreground">See plans</Link>}
    </Shell>);
  if (!s.data || step === null) return <Loading />;
  const d = s.data;
  const steps: any[] = d.steps;
  const cur = steps[step];
  const readOnly = d.locked || d.paused;

  async function save(next: number, a = answers) {
    if (readOnly) return;
    try { await put(`${path}/progress`, { step: next, answers: a }); } catch { /* saved next time */ }
  }
  async function go(next: number, a = answers) {
    setErr(null);
    setStep(next);
    save(next, a);
  }
  async function finish(a = answers) {
    setBusy(true); setErr(null);
    try {
      const r = await post(`${path}/complete`, { answers: a });
      setDone(r);
      setStep(steps.length - 1);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "We couldn't save that. Your answers are still here, so you can try again.");
    } finally { setBusy(false); }
  }
  async function exit() {
    if (cur.type !== "complete") await save(step!);
    router.push("/programmes");
  }
  const setA = (k: string, v: any) => setAnswers((x) => ({ ...x, [k]: v }));
  const next = () => (steps[step + 1]?.type === "complete" ? finish() : go(step + 1));
  const total = steps.length - 1;   // the completion screen isn't counted

  const Primary = ({ children, onClick, disabled }: { children: React.ReactNode; onClick: () => void; disabled?: boolean }) => (
    <button onClick={onClick} disabled={disabled || busy} className="flex min-h-12 w-full items-center justify-center rounded-full bg-primary px-5 text-[16px] font-medium text-primary-foreground hover:bg-primary-hover disabled:opacity-50">{children}</button>
  );
  const Footer = ({ primary, skip }: { primary: React.ReactNode; skip?: boolean }) => (
    <div className="mt-auto flex flex-col gap-2 pt-8">
      {err && <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-sm text-alert">{err}</p>}
      {primary}
      <div className="flex justify-between text-[15px]">
        {step > 0 ? <button onClick={() => go(step - 1)} className="min-h-11 px-1 text-muted">← Back</button> : <span />}
        {skip && <button onClick={next} className="min-h-11 px-1 text-muted">Skip for now</button>}
      </div>
    </div>
  );

  return (
    <Shell onExit={exit} step={Math.min(step, total - 1)} total={cur.type === "complete" ? undefined : total}>
      <div ref={top} tabIndex={-1} className="letter-in flex flex-1 flex-col outline-none" key={step}>
        {d.completed && cur.type !== "complete" && step === 0 && <div className="mb-4"><Notice tone="sage">You&apos;ve already completed this session. You&apos;re welcome to go through it again.</Notice></div>}
        {readOnly && step === 0 && <div className="mb-4"><Notice tone="amber">{d.paused ? "Your programme is paused, so this session can be read but not saved. Resume it from the Program tab." : "This session opens later in your programme. You can read it now."}</Notice></div>}

        {cur.type === "intro" && (<>
          <p className="text-[14px] font-medium text-sage">Week {cur.week} of {cur.length_weeks} · {cur.week_title}</p>
          <h1 className="mt-3 text-[32px] leading-tight">{cur.title}</h1>
          <p className="mt-4 text-[17px] leading-relaxed text-ink-soft"><span className="text-muted">What this session is about: </span>{cur.objective}</p>
          <p className="mt-3 text-[14px] text-muted">{cur.minutes_label} · {cur.kind} · {total - 1} short steps</p>
          {cur.lead && <p className="mt-5 text-[17px] leading-relaxed text-ink">{cur.lead}</p>}
          {cur.learn?.length > 0 && (
            <div className="mt-5"><p className="text-[14px] font-semibold text-ink">What you&apos;ll learn</p>
              <ul className="mt-1.5 flex flex-col gap-1 text-[15px] text-ink-soft">{cur.learn.map((l: string) => <li key={l} className="flex gap-2"><span aria-hidden="true" className="text-sage">•</span>{l}</li>)}</ul></div>)}
          {cur.has_short && (
            <div className="mt-5 flex flex-wrap items-center gap-2 text-[14px]" role="group" aria-label="Session length">
              {(["full", "short"] as const).map((v) => (
                <Link key={v} replace href={`/programmes/session?id=${d.programme_id}&week=${d.week}&day=${d.day}&variant=${v}`} aria-current={d.variant === v ? "true" : undefined}
                  className={cx("inline-flex min-h-11 items-center rounded-full border px-4", d.variant === v ? "border-primary bg-selected font-medium text-ink" : "border-border-strong/60 text-ink-soft")}>
                  {v === "full" ? "Full session" : "Shorter version · 5 min"}</Link>))}
            </div>)}
          <p className="mt-6 rounded-2xl bg-reflection px-4 py-3 text-[14px] leading-relaxed text-ink-soft">{cur.note}</p>
          {cur.review && <div className="mt-3 flex flex-wrap items-center gap-2"><ReviewBadge review={cur.review} />
            {cur.review.note && <span className="text-[12px] leading-snug text-muted">{cur.review.note}</span>}</div>}
          <Footer primary={<Primary onClick={next}>{d.progress.step > 0 && !d.completed ? "Continue" : "Begin"}</Primary>} />
          {cur.skippable && !readOnly && <button onClick={() => finish({ _variant: answers._variant })} className="-mt-1 min-h-11 text-[15px] text-muted">Skip this week&apos;s reflection</button>}
        </>)}

        {cur.type === "learn" && (<>
          <p className="text-[14px] font-medium text-sage">Learn</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[19px] leading-relaxed text-ink">{cur.text}</p>
          {cur.article && <Link href={`/library/article?slug=${cur.article}`} className="mt-4 text-[14px] text-sage">Read more in the library →</Link>}
          <Footer primary={<Primary onClick={next}>Continue</Primary>} />
        </>)}

        {cur.type === "practice" && (<>
          <p className="text-[14px] font-medium text-sage">Practice · about {cur.minutes} minutes</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <ol className="mt-5 flex flex-col gap-3">
            {cur.instructions.map((t: string, i: number) => (
              <li key={i} className="flex gap-3 text-[17px] leading-relaxed text-ink"><span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-programme text-[13px] text-ink">{i + 1}</span>{t}</li>))}
          </ol>
          <p className="mt-5 text-[14px] text-muted">Try it now if you can. If it doesn&apos;t fit today, that&apos;s okay.</p>
          <Footer primary={<Primary onClick={next}>I&apos;ve tried this</Primary>} skip />
        </>)}

        {cur.type === "question" && (<>
          <p className="text-[14px] font-medium text-sage">{cur.title ?? "Reflect"} · optional</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <label htmlFor="ans" className="sr-only">Your answer</label>
          <Textarea id="ans" className="mt-5 min-h-40 text-[16px]" maxLength={5000} value={answers[`q${cur.activity_index}`] ?? ""}
            onChange={(e) => setA(`q${cur.activity_index}`, e.target.value)} placeholder="Write as much or as little as you like. Only you can see this." />
          <Footer primary={<Primary onClick={next}>{(answers[`q${cur.activity_index}`] ?? "").trim() ? "Save and continue" : "Continue"}</Primary>} skip />
        </>)}

        {cur.type === "method" && (<>
          <p className="text-[14px] font-medium text-sage">{cur.label}</p>
          <h1 className={cx("mt-3 leading-tight", cur.part === "carry_forward" || cur.part === "reflect" ? "font-display text-[28px] leading-snug" : "text-[30px]")}>{cur.part === "reflect" ? cur.prompt : cur.title}</h1>
          {cur.text && <p className="mt-5 whitespace-pre-line text-[18px] leading-relaxed text-ink">{cur.text}</p>}
          {cur.examples && (
            <div className="mt-5 rounded-2xl bg-surface p-4"><p className="text-[14px] font-semibold text-ink">For example</p>
              <ul className="mt-2 flex flex-col gap-2 text-[15px] leading-relaxed text-ink-soft">{cur.examples.map((e: string) => <li key={e} className="flex gap-2"><span aria-hidden="true" className="text-sage">•</span>{e}</li>)}</ul></div>)}
          {cur.technique && <TechniqueChip t={cur.technique} className="mt-3" />}
          {cur.part === "practice" && (<>
            {cur.alternative && cur.alternative_first && <p className="mt-4 rounded-2xl bg-reflection px-4 py-3 text-[15px] text-ink-soft">{cur.alternative}</p>}
            <ol className="mt-5 flex flex-col gap-3">
              {cur.steps.map((t: string, i: number) => (
                <li key={i} className="flex gap-3 text-[17px] leading-relaxed text-ink"><span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-programme text-[13px] text-ink">{i + 1}</span>{t}</li>))}
            </ol>
            {cur.alternative && !cur.alternative_first && <p className="mt-4 rounded-2xl bg-reflection px-4 py-3 text-[15px] text-ink-soft"><span className="font-medium text-ink">Another way: </span>{cur.alternative}</p>}
            {cur.plan_link && <Link href="/plan" className="mt-4 text-[15px] font-medium text-sage underline">Open My plan for staying well</Link>}
            <p className="mt-5 text-[14px] text-muted">About {cur.minutes} minutes. If it doesn&apos;t fit today, that&apos;s okay.</p>
          </>)}
          {cur.part === "apply" && cur.outside && <p className="mt-4 text-[15px] text-ink-soft"><span className="text-muted">Later this week: </span>{cur.outside}, a small real-world activity.</p>}
          {cur.answer_key && (<>
            {cur.part === "recognize" && <p className="mt-6 font-display text-[21px] leading-snug text-ink">{cur.prompt}</p>}
            <label htmlFor="ans" className="sr-only">Your answer (optional)</label>
            <Textarea id="ans" className="mt-4 min-h-32 text-[16px]" maxLength={5000} value={answers[cur.answer_key] ?? ""}
              onChange={(e) => setA(cur.answer_key, e.target.value)} placeholder="Optional. Only you can see this." />
          </>)}
          {cur.ask_useful && (
            <fieldset className="mt-6"><legend className="text-[15px] font-medium text-ink">Was this session useful? <span className="font-normal text-muted">Optional</span></legend>
              <div className="mt-2 grid grid-cols-3 gap-2">{USEFUL.map(([v, l]) => (
                <button key={v} role="radio" aria-checked={answers.useful === v} onClick={() => setA("useful", v)}
                  className={cx("min-h-12 rounded-2xl border-2 text-[15px]", answers.useful === v ? "border-primary bg-selected text-ink" : "border-transparent bg-surface text-ink-soft")}>{l}</button>))}</div>
              <p className="mt-2 text-[13px] text-muted">Your answer only shapes your own programme. It can make sessions shorter or gentler, never harder.</p>
            </fieldset>)}
          <Footer primary={<Primary onClick={next}>{cur.part === "practice" ? "I’ve tried this" : cur.answer_key && (answers[cur.answer_key] ?? "").trim() ? "Save and continue" : "Continue"}</Primary>} skip={cur.part === "practice" || !!cur.answer_key} />
        </>)}

        {cur.type === "outside" && (<>
          <p className="text-[14px] font-medium text-sage">Life outside the screen</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[19px] leading-relaxed text-ink">{cur.text}</p>
          <p className="mt-4 text-[15px] leading-relaxed text-ink-soft"><span className="text-muted">Why: </span>{cur.why}</p>
          <p className="mt-5 text-[14px] text-muted">You can close the app and come back afterwards. Your place is saved.</p>
          <Footer primary={<Primary onClick={next}>Continue</Primary>} skip />
        </>)}

        {cur.type === "review" && (<>
          <p className="text-[14px] font-medium text-sage">{cur.title} · optional</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <label htmlFor="rev" className="sr-only">Your answer</label>
          <Textarea id="rev" className="mt-5 min-h-36 text-[16px]" maxLength={5000} value={answers[cur.key] ?? ""}
            onChange={(e) => setA(cur.key, e.target.value)} placeholder="A few words is plenty. Only you can see this." />
          <Footer primary={<Primary onClick={next}>{(answers[cur.key] ?? "").trim() ? "Save and continue" : "Continue"}</Primary>} skip />
        </>)}

        {cur.type === "plan_link" && (<>
          <p className="text-[14px] font-medium text-sage">Carry forward</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[18px] leading-relaxed text-ink">{cur.text}</p>
          <Link href="/plan" className="mt-5 text-[16px] font-medium text-sage underline">Open My plan for staying well</Link>
          <Footer primary={<Primary onClick={next}>Finish reflection</Primary>} />
        </>)}

        {cur.type === "checkin" && (<>
          <p className="text-[14px] font-medium text-sage">Optional check-in</p>
          <h1 className="mt-3 text-[28px] leading-tight">How are things changing?</h1>
          <p className="mt-4 text-[17px] leading-relaxed text-ink-soft">{cur.text}</p>
          <Link href="/assessments" className="mt-4 text-[15px] text-sage">Open check-ups →</Link>
          <Footer primary={<Primary onClick={next}>Continue</Primary>} skip />
        </>)}

        {cur.type === "reflection" && (<>
          <p className="text-[14px] font-medium text-sage">Before you finish · optional</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <div className="mt-6 grid grid-cols-5 gap-1" role="radiogroup" aria-label={cur.prompt}>
            {FEELINGS.map((f) => (
              <button key={f.key} role="radio" aria-checked={answers.feel === FEEL_SCORE[f.key]} onClick={() => setA("feel", FEEL_SCORE[f.key])}
                className={cx("flex min-h-[76px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2 transition", answers.feel === FEEL_SCORE[f.key] ? "border-primary bg-selected" : "border-transparent bg-surface")}>
                <span className="text-[28px] leading-none" aria-hidden="true">{f.emoji}</span><span className="text-[13px] text-ink-soft">{f.label}</span>
              </button>))}
          </div>
          <Footer primary={<Primary onClick={() => finish()} disabled={readOnly}>{readOnly ? "Can't save right now" : "Finish session"}</Primary>} />
        </>)}

        {cur.type === "complete" && (<>
          <div className="flex flex-1 flex-col items-center justify-center text-center">
            <span className="rise grid h-20 w-20 place-items-center rounded-full bg-programme text-[34px] text-sage" aria-hidden="true">✓</span>
            <h1 className="rise-2 mt-6 text-[30px] leading-tight">{done?.programme_completed ? "You finished your programme." : "You made time for yourself today."}</h1>
            <p className="rise-3 mt-3 max-w-sm text-[17px] leading-relaxed text-ink-soft">
              {done?.programme_completed ? "That was the last session. That took real care." : d.kind === "weekly_review" ? "Your reflection is saved privately in Progress, where you can edit or delete it." : "Session complete. That counts, however it went."}
            </p>
            {done?.journey && (
              <div className="rise-3 mt-6 w-full max-w-sm rounded-2xl bg-paper p-4 text-left">
                <ProgressBar value={done.journey.completed_sessions} max={done.journey.total_sessions} label="Programme completed" />
                <p className="mt-2 text-[13px] text-muted">{done.journey.completed_sessions} of {done.journey.total_sessions} sessions · {done.journey.percent}% of your programme</p>
                {done.journey.next_session && <p className="mt-2 text-[14px] text-ink-soft"><span className="text-muted">Next time: </span>{done.journey.next_session.title}</p>}
              </div>
            )}
            {done?.safety && <div className="mt-6 w-full text-left"><SafetyPanel safety={done.safety} /></div>}
          </div>
          <div className="mt-8 flex flex-col gap-2">
            <Primary onClick={() => router.push("/dashboard")}>Back to Home</Primary>
            <button onClick={() => router.push("/programmes")} className="min-h-11 text-[15px] font-medium text-sage">View your programme</button>
          </div>
        </>)}
      </div>
    </Shell>
  );
}
