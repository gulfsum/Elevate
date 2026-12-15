"use client";
import { t as tr } from "@/lib/i18n";
import { track } from "@/lib/analytics";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, ButtonLink, Card, ErrorText, Loading, Notice, ProgressBar, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import type { SafetyPayload } from "@/lib/types";

interface SessionView {
  id: string; name: string; status: string; position: number; total: number; validated: boolean; instructions: string;
  timeframe: string | null; options: { label: string; value: number }[]; can_complete: boolean;
  question: null | { key: string; text: string; number: number; current_answer: number | null };
  safety_check?: { question: string; options: { value: string; label: string }[]; note: string };
  safety?: SafetyPayload | null;
}

function Take() {
  const key = useSearchParams().get("key") || "";
  const router = useRouter();
  const [s, setS] = useState<SessionView | null>(null);
  const [optIn, setOptIn] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);
  const [busy, setBusy] = useState(false);

  async function start(ack = false) {
    setError(null);
    try {
      setS(await post<SessionView>("/assessments/sessions", { instrument_key: key, acknowledged_opt_in: ack }));
      setOptIn(null);
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) setOptIn(e.message);
      else setError(e instanceof ApiError ? e.message : tr("Couldn't start."));
    }
  }
  useEffect(() => { if (key) start(); }, [key]); // eslint-disable-line react-hooks/exhaustive-deps

  async function act(fn: () => Promise<SessionView>) {
    setBusy(true);
    setError(null);
    try {
      const next = await fn();
      if (next.safety) setSafety(next.safety);
      setS(next);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : tr("Something went wrong."));
    } finally {
      setBusy(false);
    }
  }
  const answer = (value: number | null) => s?.question && act(() => post(`/assessments/sessions/${s.id}/answer`, { item_key: s.question!.key, value }));

  async function complete() {
    if (!s) return;
    setBusy(true);
    try {
      const r = await post(`/assessments/sessions/${s.id}/complete`);
      track("checkup_completed");
      router.push(`/assessments/result?id=${r.result_id}`);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : tr("Couldn't finish."));
      setBusy(false);
    }
  }

  if (optIn) return (
    <Card className="mx-auto max-w-xl">
      <h1 className="mb-3 text-2xl">{tr("Before you begin")}</h1>
      <p className="mb-6 leading-relaxed text-ink-soft">{optIn}</p>
      <div className="flex flex-wrap gap-2"><Button onClick={() => start(true)}>{tr("I understand, continue")}</Button><ButtonLink href="/assessments" variant="ghost">{tr("Not now")}</ButtonLink></div>
    </Card>
  );
  if (error && !s) return <div className="mx-auto max-w-xl"><ErrorText error={error} /><ButtonLink href="/assessments" variant="ghost" className="mt-4">{tr("Back")}</ButtonLink></div>;
  if (!s) return <Loading />;

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-6 flex items-center justify-between gap-4">
        <div><p className="text-[13px] font-medium text-muted">{s.validated ? tr("Validated screening") : tr("Reflective exploration")}</p><h1 className="text-2xl">{s.name}</h1></div>
        <ButtonLink href="/assessments" variant="ghost" size="sm">{tr("Pause")}</ButtonLink>
      </div>
      <ProgressBar value={Math.min(s.position, s.total)} max={s.total} label={tr("Questions answered")} />
      <p className="mb-6 mt-2 text-xs text-muted">{tr("{v} of {total} answered · your progress is saved", { v: Math.min(s.position, s.total), total: s.total })}</p>
      {safety && <div className="mb-6"><SafetyPanel safety={safety} /></div>}

      {s.status === "paused_for_safety" && s.safety_check ? (
        <Card>
          <h2 className="mb-4 text-xl">{s.safety_check.question}</h2>
          <div className="flex flex-col gap-2">
            {s.safety_check.options.map((o) => (
              <Button key={o.value} variant="secondary" disabled={busy} onClick={() => act(() => post(`/assessments/sessions/${s.id}/safety-check`, { response: o.value }))}>{o.label}</Button>
            ))}
          </div>
          <p className="mt-4 text-xs text-muted">{s.safety_check.note}</p>
        </Card>
      ) : s.question ? (
        <Card key={s.question.key} className="fade-in">
          {s.position === 0 && <p className="mb-4 text-sm text-ink-soft">{s.instructions}</p>}
          {s.timeframe && <p className="mb-2 text-[13px] font-medium text-muted">{s.timeframe}</p>}
          <h2 id="q" className="mb-6 text-2xl leading-snug">{s.question.text}</h2>
          <div role="radiogroup" aria-labelledby="q" className="flex flex-col gap-2">
            {s.options.map((o) => (
              <button key={o.value} role="radio" aria-checked={s.question!.current_answer === o.value} disabled={busy} onClick={() => answer(o.value)}
                className={cx("rounded-2xl border px-5 py-4 text-start text-[15px] transition-colors hover:border-sage",
                  s.question!.current_answer === o.value ? "border-ink bg-beige" : "border-line bg-paper")}>{o.label}</button>
            ))}
          </div>
          <div className="mt-6 flex justify-between">
            <Button variant="ghost" size="sm" disabled={busy || s.position === 0} onClick={() => act(() => post(`/assessments/sessions/${s.id}/back`))}>{tr("Back")}</Button>
            <Button variant="ghost" size="sm" disabled={busy} onClick={() => answer(null)}>{tr("Skip this question")}</Button>
          </div>
        </Card>
      ) : (
        <Card>
          <h2 className="mb-2 text-xl">{tr("All done")}</h2>
          <p className="mb-5 text-ink-soft">{tr("Thank you for taking the time. Your results will be explained in plain language, with what they can and can't tell you.")}</p>
          <div className="flex gap-2">
            <Button onClick={complete} loading={busy}>{tr("See my results")}</Button>
            <Button variant="ghost" onClick={() => act(() => post(`/assessments/sessions/${s.id}/back`))}>{tr("Review last answer")}</Button>
          </div>
        </Card>
      )}
      <ErrorText error={error} />
      <div className="mt-6"><Notice>{tr("Feeling overwhelmed? You can stop at any time.")}{" "}<a className="underline" href="/help">{tr("Get help now")}</a>.</Notice></div>
    </div>
  );
}

export default function TakePage() {
  return <AppShell><Suspense fallback={<Loading />}><Take /></Suspense></AppShell>;
}
