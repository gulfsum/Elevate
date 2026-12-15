"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, ButtonLink, Card, ErrorText, Field, Notice, PageHeader, Scale, Textarea } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import type { SafetyPayload } from "@/lib/types";

const METRICS: [string, string, string, string][] = [
  ["mood", "Mood", "Very low", "Very good"], ["stress", "Stress", "Calm", "Very stressed"], ["energy", "Energy", "Exhausted", "Energised"],
  ["sleep_quality", "Sleep quality", "Very poor", "Very good"], ["motivation", "Motivation", "None", "Very motivated"], ["anxiety", "Anxiety", "None", "Severe"],
];

export default function CheckIn() {
  const [vals, setVals] = useState<Record<string, number | null>>({ mood: null, stress: null, energy: null, sleep_quality: null, motivation: null, anxiety: null });
  const [note, setNote] = useState("");
  const [done, setDone] = useState(false);
  const [safety, setSafety] = useState<SafetyPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const complete = Object.values(vals).every((v) => v !== null);
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await post("/mood", { ...vals, note: note || null });
      setSafety(r.safety);
      setDone(true);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : tr("Couldn't save your check-in."));
    } finally {
      setBusy(false);
    }
  }
  return (
    <AppShell>
      <PageHeader eyebrow={tr("Daily check-in")} title={tr("How are you today?")} subtitle={tr("There are no right answers. This is just a snapshot.")} />
      {done ? (
        <div className="flex flex-col gap-4">
          {safety && <SafetyPanel safety={safety} />}
          <Card><h2 className="mb-2 text-xl">{tr("Saved. Thank you.")}</h2><p className="mb-4 text-ink-soft">{tr("One day's numbers don't define how you're doing. Over time, your check-ins help you notice patterns.")}</p>
            <div className="flex gap-2"><ButtonLink href="/dashboard">{tr("Back to today")}</ButtonLink><ButtonLink href="/progress" variant="secondary">{tr("See trends")}</ButtonLink></div></Card>
        </div>
      ) : (
        <form onSubmit={submit} className="flex flex-col gap-6">
          <Card className="flex flex-col gap-7">
            {METRICS.map(([k, l, lo, hi]) => <Scale key={k} name={k} label={tr(l)} low={tr(lo)} high={tr(hi)} value={vals[k]} onChange={(v) => setVals({ ...vals, [k]: v })} />)}
          </Card>
          <Card>
            <Field label={tr("Anything you'd like to note? (optional)")} htmlFor="note" hint={tr("Private and encrypted.")}>
              <Textarea id="note" maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} />
            </Field>
          </Card>
          <ErrorText error={error} />
          <Notice>{tr("If you're struggling right now, you don't have to wait for a check-in.")}{" "}<a href="/help" className="underline">{tr("Get help now")}</a>.</Notice>
          <Button type="submit" size="lg" disabled={!complete} loading={busy}>{tr("Save check-in")}</Button>
        </form>
      )}
    </AppShell>
  );
}
