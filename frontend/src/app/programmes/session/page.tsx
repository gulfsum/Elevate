"use client";
import { t as tr } from "@/lib/i18n";
import { track } from "@/lib/analytics";
import { softTap } from "@/lib/native";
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
  if (!id || !week || !day) return <Shell onExit={() => history.back()}><p className="text-ink-soft">{tr("This session link isn't complete.")}{" "}<Link className="underline" href="/programmes">{tr("Go to your programme")}</Link>.</p></Shell>;
  return <Player key={`${id}-${week}-${day}-${variant}`} path={`/programmes/${id}/sessions/${week}/${day}`} variant={variant} />;
}

function Shell({ children, onExit, step, total }: { children: React.ReactNode; onExit: () => void; step?: number; total?: number }) {
  return (
    <div className="flex min-h-dvh flex-col bg-ivory">
      <header className="sticky top-0 z-10 flex items-center gap-4 bg-ivory/95 px-5 pb-3 pt-[max(env(safe-area-inset-top),14px)] backdrop-blur">
        <button onClick={onExit} className="flex min-h-11 items-center gap-1.5 rounded-full pe-2 text-[15px] text-ink-soft">
          <span aria-hidden="true" className="text-lg">✕</span> {total ? <>{tr("Save & exit")}</> : tr("Close")}
        </button>
        {total ? (
          <div className="flex flex-1 items-center gap-1" role="progressbar" aria-label={tr("Session progress")} aria-valuenow={(step ?? 0) + 1} aria-valuemin={1} aria-valuemax={total}>
            {Array.from({ length: total }, (_, i) => <span key={i} className={cx("h-1.5 flex-1 rounded-full transition-colors", i <= (step ?? 0) ? "bg-primary" : "bg-beige")} />)}
            <span className="ms-2 shrink-0 text-[13px] tabular-nums text-muted">{tr("Step")}{" "}{(step ?? 0) + 1}{" "}{tr("of {total}", { total: total })}</span>
          </div>
        ) : <span className="flex-1" />}
      </header>
      <main className="mx-auto flex w-full max-w-xl flex-1 flex-col px-6 pb-[max(env(safe-area-inset-bottom),24px)] pt-6">{children}</main>
    </div>
  );
}

const USEFUL = [[1, "Not really"], [2, "A little"], [3, "Yes"]] as const;

function Player({ path, variant }: { path: string; variant: string | null }) {
  useEffect(() => { track(variant === "short" ? "session_short_version" : "session_started"); }, [variant]);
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
      <Notice tone="amber">{s.error.status === 404 ? tr("We couldn't find this session.") : s.error.message}</Notice>
      {s.error.status === 402 && <Link href="/billing" className="mt-4 flex min-h-12 items-center justify-center rounded-full bg-primary px-5 font-medium text-primary-foreground">{tr("See plans")}</Link>}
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
      track("session_completed"); softTap();
      setDone(r);
      setStep(steps.length - 1);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : tr("We couldn't save that. Your answers are still here, so you can try again."));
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
        {step > 0 ? <button onClick={() => go(step - 1)} className="min-h-11 px-1 text-muted">{tr("← Back")}</button> : <span />}
        {skip && <button onClick={next} className="min-h-11 px-1 text-muted">{tr("Skip for now")}</button>}
      </div>
    </div>
  );

  return (
    <Shell onExit={exit} step={Math.min(step, total - 1)} total={cur.type === "complete" ? undefined : total}>
      <div ref={top} tabIndex={-1} className="letter-in flex flex-1 flex-col outline-none" key={step}>
        {d.completed && cur.type !== "complete" && step === 0 && <div className="mb-4"><Notice tone="sage">{tr("You've already completed this session. You're welcome to go through it again.")}</Notice></div>}
        {readOnly && step === 0 && <div className="mb-4"><Notice tone="amber">{d.paused ? tr("Your programme is paused, so this session can be read but not saved. Resume it from the Program tab.") : tr("This session opens later in your programme. You can read it now.")}</Notice></div>}

        {cur.type === "intro" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Week {week} of {length_weeks} · {week_title}", { week: cur.week, length_weeks: cur.length_weeks, week_title: cur.week_title })}</p>
          <h1 className="mt-3 text-[32px] leading-tight">{cur.title}</h1>
          <p className="mt-4 text-[17px] leading-relaxed text-ink-soft"><span className="text-muted">{tr("What this session is about:")}{" "}</span>{cur.objective}</p>
          <p className="mt-3 text-[14px] text-muted">{tr("{minutes_label} · {kind} · {n} short steps", { minutes_label: cur.minutes_label, kind: cur.kind, n: total - 1 })}</p>
          {cur.lead && <p className="mt-5 text-[17px] leading-relaxed text-ink">{cur.lead}</p>}
          {cur.learn?.length > 0 && (
            <div className="mt-5"><p className="text-[14px] font-semibold text-ink">{tr("What you'll learn")}</p>
              <ul className="mt-1.5 flex flex-col gap-1 text-[15px] text-ink-soft">{cur.learn.map((l: string) => <li key={l} className="flex gap-2"><span aria-hidden="true" className="text-sage">•</span>{l}</li>)}</ul></div>)}
          {cur.has_short && (
            <div className="mt-5 flex flex-wrap items-center gap-2 text-[14px]" role="group" aria-label={tr("Session length")}>
              {(["full", "short"] as const).map((v) => (
                <Link key={v} replace href={`/programmes/session?id=${d.programme_id}&week=${d.week}&day=${d.day}&variant=${v}`} aria-current={d.variant === v ? "true" : undefined}
                  className={cx("inline-flex min-h-11 items-center rounded-full border px-4", d.variant === v ? "border-primary bg-selected font-medium text-ink" : "border-border-strong/60 text-ink-soft")}>
                  {v === "full" ? tr("Full session") : tr("Shorter version · 5 min")}</Link>))}
            </div>)}
          <p className="mt-6 rounded-2xl bg-reflection px-4 py-3 text-[14px] leading-relaxed text-ink-soft">{cur.note}</p>
          {cur.review && <div className="mt-3 flex flex-wrap items-center gap-2"><ReviewBadge review={cur.review} />
            {cur.review.note && <span className="text-[12px] leading-snug text-muted">{cur.review.note}</span>}</div>}
          <Footer primary={<Primary onClick={next}>{d.progress.step > 0 && !d.completed ? tr("Continue") : tr("Begin")}</Primary>} />
          {cur.skippable && !readOnly && <button onClick={() => finish({ _variant: answers._variant })} className="-mt-1 min-h-11 text-[15px] text-muted">{tr("Skip this week's reflection")}</button>}
        </>)}

        {cur.type === "learn" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Learn")}</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[19px] leading-relaxed text-ink">{cur.text}</p>
          {cur.article && <Link href={`/library/article?slug=${cur.article}`} className="mt-4 text-[14px] text-sage">{tr("Read more in the library →")}</Link>}
          <Footer primary={<Primary onClick={next}>{tr("Continue")}</Primary>} />
        </>)}

        {cur.type === "practice" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Practice · about {minutes} minutes", { minutes: cur.minutes })}</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <ol className="mt-5 flex flex-col gap-3">
            {cur.instructions.map((t: string, i: number) => (
              <li key={i} className="flex gap-3 text-[17px] leading-relaxed text-ink"><span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-programme text-[13px] text-ink">{i + 1}</span>{t}</li>))}
          </ol>
          <p className="mt-5 text-[14px] text-muted">{tr("Try it now if you can. If it doesn't fit today, that's okay.")}</p>
          <Footer primary={<Primary onClick={next}>{tr("I've tried this")}</Primary>} skip />
        </>)}

        {cur.type === "question" && (<>
          <p className="text-[14px] font-medium text-sage">{cur.title ?? tr("Reflect")}{" "}{tr("· optional")}</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <label htmlFor="ans" className="sr-only">{tr("Your answer")}</label>
          <Textarea id="ans" className="mt-5 min-h-40 text-[16px]" maxLength={5000} value={answers[`q${cur.activity_index}`] ?? ""}
            onChange={(e) => setA(`q${cur.activity_index}`, e.target.value)} placeholder={tr("Write as much or as little as you like. Only you can see this.")} />
          <Footer primary={<Primary onClick={next}>{(answers[`q${cur.activity_index}`] ?? "").trim() ? tr("Save and continue") : tr("Continue")}</Primary>} skip />
        </>)}

        {cur.type === "method" && (<>
          <p className="text-[14px] font-medium text-sage">{cur.label}</p>
          <h1 className={cx("mt-3 leading-tight", cur.part === "carry_forward" || cur.part === "reflect" ? "font-display text-[28px] leading-snug" : "text-[30px]")}>{cur.part === "reflect" ? cur.prompt : cur.title}</h1>
          {cur.text && <p className="mt-5 whitespace-pre-line text-[18px] leading-relaxed text-ink">{cur.text}</p>}
          {cur.examples && (
            <div className="mt-5 rounded-2xl bg-surface p-4"><p className="text-[14px] font-semibold text-ink">{tr("For example")}</p>
              <ul className="mt-2 flex flex-col gap-2 text-[15px] leading-relaxed text-ink-soft">{cur.examples.map((e: string) => <li key={e} className="flex gap-2"><span aria-hidden="true" className="text-sage">•</span>{e}</li>)}</ul></div>)}
          {cur.technique && <TechniqueChip t={cur.technique} className="mt-3" />}
          {cur.part === "practice" && (<>
            {cur.alternative && cur.alternative_first && <p className="mt-4 rounded-2xl bg-reflection px-4 py-3 text-[15px] text-ink-soft">{cur.alternative}</p>}
            <ol className="mt-5 flex flex-col gap-3">
              {cur.steps.map((t: string, i: number) => (
                <li key={i} className="flex gap-3 text-[17px] leading-relaxed text-ink"><span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-programme text-[13px] text-ink">{i + 1}</span>{t}</li>))}
            </ol>
            {cur.alternative && !cur.alternative_first && <p className="mt-4 rounded-2xl bg-reflection px-4 py-3 text-[15px] text-ink-soft"><span className="font-medium text-ink">{tr("Another way:")}{" "}</span>{cur.alternative}</p>}
            {cur.plan_link && <Link href="/plan" className="mt-4 text-[15px] font-medium text-sage underline">{tr("Open My plan for staying well")}</Link>}
            <p className="mt-5 text-[14px] text-muted">{tr("About {minutes} minutes. If it doesn't fit today, that's okay.", { minutes: cur.minutes })}</p>
          </>)}
          {cur.part === "apply" && cur.outside && <p className="mt-4 text-[15px] text-ink-soft"><span className="text-muted">{tr("Later this week:")}{" "}</span>{tr("{outside}, a small real-world activity.", { outside: cur.outside })}</p>}
          {cur.answer_key && (<>
            {cur.part === "recognize" && <p className="mt-6 font-display text-[21px] leading-snug text-ink">{cur.prompt}</p>}
            <label htmlFor="ans" className="sr-only">{tr("Your answer (optional)")}</label>
            <Textarea id="ans" className="mt-4 min-h-32 text-[16px]" maxLength={5000} value={answers[cur.answer_key] ?? ""}
              onChange={(e) => setA(cur.answer_key, e.target.value)} placeholder={tr("Optional. Only you can see this.")} />
          </>)}
          {cur.ask_useful && (
            <fieldset className="mt-6"><legend className="text-[15px] font-medium text-ink">{tr("Was this session useful?")}{" "}<span className="font-normal text-muted">{tr("Optional")}</span></legend>
              <div className="mt-2 grid grid-cols-3 gap-2">{USEFUL.map(([v, l]) => (
                <button key={v} role="radio" aria-checked={answers.useful === v} onClick={() => setA("useful", v)}
                  className={cx("min-h-12 rounded-2xl border-2 text-[15px]", answers.useful === v ? "border-primary bg-selected text-ink" : "border-transparent bg-surface text-ink-soft")}>{tr(l)}</button>))}</div>
              <p className="mt-2 text-[13px] text-muted">{tr("Your answer only shapes your own programme. It can make sessions shorter or gentler, never harder.")}</p>
            </fieldset>)}
          <Footer primary={<Primary onClick={next}>{cur.part === "practice" ? tr("I’ve tried this") : cur.answer_key && (answers[cur.answer_key] ?? "").trim() ? tr("Save and continue") : tr("Continue")}</Primary>} skip={cur.part === "practice" || !!cur.answer_key} />
        </>)}

        {cur.type === "outside" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Life outside the screen")}</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[19px] leading-relaxed text-ink">{cur.text}</p>
          <p className="mt-4 text-[15px] leading-relaxed text-ink-soft"><span className="text-muted">{tr("Why:")}{" "}</span>{cur.why}</p>
          <p className="mt-5 text-[14px] text-muted">{tr("You can close the app and come back afterwards. Your place is saved.")}</p>
          <Footer primary={<Primary onClick={next}>{tr("Continue")}</Primary>} skip />
        </>)}

        {cur.type === "review" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("{title} · optional", { title: cur.title })}</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <label htmlFor="rev" className="sr-only">{tr("Your answer")}</label>
          <Textarea id="rev" className="mt-5 min-h-36 text-[16px]" maxLength={5000} value={answers[cur.key] ?? ""}
            onChange={(e) => setA(cur.key, e.target.value)} placeholder={tr("A few words is plenty. Only you can see this.")} />
          <Footer primary={<Primary onClick={next}>{(answers[cur.key] ?? "").trim() ? tr("Save and continue") : tr("Continue")}</Primary>} skip />
        </>)}

        {cur.type === "plan_link" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Carry forward")}</p>
          <h1 className="mt-3 text-[30px] leading-tight">{cur.title}</h1>
          <p className="mt-5 text-[18px] leading-relaxed text-ink">{cur.text}</p>
          <Link href="/plan" className="mt-5 text-[16px] font-medium text-sage underline">{tr("Open My plan for staying well")}</Link>
          <Footer primary={<Primary onClick={next}>{tr("Finish reflection")}</Primary>} />
        </>)}

        {cur.type === "checkin" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Optional check-in")}</p>
          <h1 className="mt-3 text-[28px] leading-tight">{tr("How are things changing?")}</h1>
          <p className="mt-4 text-[17px] leading-relaxed text-ink-soft">{cur.text}</p>
          <Link href="/assessments" className="mt-4 text-[15px] text-sage">{tr("Open check-ups →")}</Link>
          <Footer primary={<Primary onClick={next}>{tr("Continue")}</Primary>} skip />
        </>)}

        {cur.type === "reflection" && (<>
          <p className="text-[14px] font-medium text-sage">{tr("Before you finish · optional")}</p>
          <h1 className="mt-3 font-display text-[28px] leading-snug">{cur.prompt}</h1>
          <div className="mt-6 grid grid-cols-5 gap-1" role="radiogroup" aria-label={cur.prompt}>
            {FEELINGS.map((f) => (
              <button key={f.key} role="radio" aria-checked={answers.feel === FEEL_SCORE[f.key]} onClick={() => setA("feel", FEEL_SCORE[f.key])}
                className={cx("flex min-h-[76px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2 transition", answers.feel === FEEL_SCORE[f.key] ? "border-primary bg-selected" : "border-transparent bg-surface")}>
                <span className="text-[28px] leading-none" aria-hidden="true">{f.emoji}</span><span className="text-[13px] text-ink-soft">{tr(f.label)}</span>
              </button>))}
          </div>
          <Footer primary={<Primary onClick={() => finish()} disabled={readOnly}>{readOnly ? tr("Can't save right now") : tr("Finish session")}</Primary>} />
        </>)}

        {cur.type === "complete" && (<>
          <div className="flex flex-1 flex-col items-center justify-center text-center">
            <span className="rise grid h-20 w-20 place-items-center rounded-full bg-programme text-[34px] text-sage" aria-hidden="true">✓</span>
            <h1 className="rise-2 mt-6 text-[30px] leading-tight">{done?.programme_completed ? tr("You finished your programme.") : tr("You made time for yourself today.")}</h1>
            <p className="rise-3 mt-3 max-w-sm text-[17px] leading-relaxed text-ink-soft">
              {done?.programme_completed ? tr("That was the last session. That took real care.") : d.kind === "weekly_review" ? tr("Your reflection is saved privately in Progress, where you can edit or delete it.") : tr("Session complete. That counts, however it went.")}
            </p>
            {done?.journey && (
              <div className="rise-3 mt-6 w-full max-w-sm rounded-2xl bg-paper p-4 text-start">
                <ProgressBar value={done.journey.completed_sessions} max={done.journey.total_sessions} label={tr("Programme completed")} />
                <p className="mt-2 text-[13px] text-muted">{tr("{completed_sessions} of {total_sessions} sessions · {percent}% of your programme", { completed_sessions: done.journey.completed_sessions, total_sessions: done.journey.total_sessions, percent: done.journey.percent })}</p>
                {done.journey.next_session && <p className="mt-2 text-[14px] text-ink-soft"><span className="text-muted">{tr("Next time:")}{" "}</span>{done.journey.next_session.title}</p>}
              </div>
            )}
            {done?.safety && <div className="mt-6 w-full text-start"><SafetyPanel safety={done.safety} /></div>}
          </div>
          <div className="mt-8 flex flex-col gap-2">
            <Primary onClick={() => router.push("/dashboard")}>{tr("Back to Home")}</Primary>
            <button onClick={() => router.push("/programmes")} className="min-h-11 text-[15px] font-medium text-sage">{tr("View your programme")}</button>
          </div>
        </>)}
      </div>
    </Shell>
  );
}
