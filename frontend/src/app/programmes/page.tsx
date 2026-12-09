"use client";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, ButtonLink, Card, ErrorText, Field, Loading, Notice, PageHeader, ProgressBar, Textarea, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Programmes() {
  return <AppShell><ProgrammesInner /></AppShell>;
}

function ProgrammesInner() {
  const current = useApi<any>("/programmes/current");
  if (current.loading) return <Loading />;
  return current.data ? <Current prog={current.data} reload={current.reload} /> : <Chooser onStarted={current.reload} />;
}

function Current({ prog, reload }: { prog: any; reload: () => void }) {
  const [open, setOpen] = useState<number>(prog.current_week);
  const [busy, setBusy] = useState(false);
  async function adjust(body: any) {
    if (body.action === "stop" && !confirm("Stop this programme? Your completed activities are kept.")) return;
    setBusy(true);
    await post(`/programmes/${prog.id}/adjust`, body).finally(() => setBusy(false));
    reload();
  }
  return (
    <div>
      <PageHeader eyebrow={`Week ${prog.current_week} of ${prog.length_weeks}`} title={prog.focus_name}
        action={prog.status === "active" ? <ButtonLink href="/programmes/today">Today's activity</ButtonLink> : <Badge tone="amber">Paused</Badge>} />
      {prog.professional_note && <div className="mb-6"><Notice tone="amber">{prog.professional_note}</Notice></div>}
      <Card className="mb-6">
        <ProgressBar value={prog.completed_activities} max={prog.total_activities} label="Activities completed" />
        <p className="mt-2 text-sm text-muted">{prog.completed_activities} of {prog.total_activities} activities completed · {prog.intensity} intensity</p>
        {prog.personal_goals && <p className="mt-3 text-sm text-ink-soft">Your intention: {prog.personal_goals}</p>}
        <div className="mt-4 flex flex-wrap gap-2">
          {prog.status === "active" ? <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "pause" })}>Pause</Button>
            : <Button size="sm" variant="secondary" disabled={busy} onClick={() => adjust({ action: "resume" })}>Resume</Button>}
          {["light", "standard", "intensive"].filter((i) => i !== prog.intensity).map((i) => (
            <Button key={i} size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "change_intensity", intensity: i })}>Switch to {i}</Button>
          ))}
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => adjust({ action: "stop" })}>Stop programme</Button>
        </div>
      </Card>
      <ol className="flex flex-col gap-2">
        {prog.weeks.map((w: any) => {
          const total = w.days.reduce((n: number, d: any) => n + d.activities.length, 0);
          const done = w.days.reduce((n: number, d: any) => n + d.activities.filter((a: any) => a.completed).length, 0);
          return (
            <li key={w.week}>
              <button onClick={() => setOpen(open === w.week ? 0 : w.week)} aria-expanded={open === w.week}
                className={cx("flex w-full items-center justify-between rounded-2xl border px-5 py-4 text-left", w.week === prog.current_week ? "border-sage bg-paper" : "border-line bg-paper/70")}>
                <span><span className="block text-xs uppercase tracking-wider text-muted">Week {w.week}{w.phase !== "core" ? ` · ${w.phase}` : ""}</span><span className="font-display text-lg">{w.title}</span></span>
                <span className="text-sm text-muted">{done}/{total}</span>
              </button>
              {open === w.week && (
                <div className="px-5 py-4 text-sm text-ink-soft">
                  <p className="mb-3">{w.objective}</p>
                  <ul className="flex flex-col gap-1">{w.days.map((d: any) => d.activities.map((a: any, i: number) => (
                    <li key={`${d.day}-${i}`}>{a.completed ? "✓" : "○"} Day {d.day}: {a.title} · {a.minutes} min</li>)))}</ul>
                </div>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Chooser({ onStarted }: { onStarted: () => void }) {
  const rec = useApi<any>("/programmes/recommendations");
  const [focus, setFocus] = useState<string | null>(null);
  const [length, setLength] = useState<number | null>(null);
  const [intensity, setIntensity] = useState<string | null>(null);
  const [goals, setGoals] = useState("");
  const [ack, setAck] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (rec.loading || !rec.data) return <Loading />;
  const r = rec.data;
  const len = length ?? r.suggested_length;
  const inten = intensity ?? r.suggested_intensity;
  async function start() {
    setBusy(true);
    setError(null);
    try {
      await post("/programmes", { focus, length_weeks: len, intensity: inten, personal_goals: goals || null, acknowledged_professional_support: ack });
      onStarted();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Couldn't start the programme.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <div>
      <PageHeader eyebrow="Heal with intention" title="Choose your programme" subtitle={r.note} />
      {r.professional_support.length > 0 && (
        <div className="mb-6 flex flex-col gap-2">{r.professional_support.map((p: string) => <Notice key={p} tone={r.recent_safety_concern ? "alert" : "amber"}>{p}</Notice>)}</div>
      )}
      {r.allowed_lengths.length === 0 && (
        <Card className="mb-6"><p className="mb-3 text-ink-soft">Personalised programmes are part of Premium and Elite. You can preview any programme below.</p><ButtonLink href="/billing" size="sm">See plans</ButtonLink></Card>
      )}
      <div className="grid gap-3 md:grid-cols-2">
        {r.options.map((o: any) => (
          <button key={o.focus} onClick={() => setFocus(o.focus)} aria-pressed={focus === o.focus}
            className={cx("rounded-[1.25rem] border p-5 text-left transition-colors", focus === o.focus ? "border-ink bg-paper" : "border-line bg-paper/70 hover:border-sage")}>
            <div className="mb-2 flex items-center gap-2"><span className="font-display text-lg">{o.name}</span>{o.recommended && <Badge tone="sage">Suggested</Badge>}</div>
            <p className="text-sm text-ink-soft">{o.description}</p>
            {o.reasons.length > 0 && <ul className="mt-3 text-xs text-muted">{o.reasons.map((x: string) => <li key={x}>· {x}</li>)}</ul>}
          </button>
        ))}
      </div>
      {focus && (
        <Card className="mt-6 flex flex-col gap-5">
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Length</legend>
            <div className="flex flex-wrap gap-2">{[4, 8, 12, 24].map((L) => (
              <button key={L} disabled={!r.allowed_lengths.includes(L)} onClick={() => setLength(L)} aria-pressed={len === L}
                className={cx("rounded-full border px-4 py-2 text-sm disabled:opacity-40", len === L ? "border-ink bg-ink text-ivory" : "border-line")}>
                {L} weeks{!r.allowed_lengths.includes(L) ? " · higher plan" : ""}</button>))}</div>
          </fieldset>
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Intensity</legend>
            <div className="flex flex-wrap gap-2">{["light", "standard", "intensive"].map((i) => (
              <button key={i} onClick={() => setIntensity(i)} aria-pressed={inten === i} className={cx("rounded-full border px-4 py-2 text-sm capitalize", inten === i ? "border-ink bg-ink text-ivory" : "border-line")}>{i}</button>))}</div>
          </fieldset>
          <Field label="Your intention for this programme (optional)" htmlFor="goal"><Textarea id="goal" maxLength={1000} value={goals} onChange={(e) => setGoals(e.target.value)} /></Field>
          {r.recent_safety_concern && (
            <label className="flex gap-3 text-sm"><input type="checkbox" className="mt-1 accent-[#4f6b58]" checked={ack} onChange={(e) => setAck(e.target.checked)} />
              I have support from a person (for example a doctor, counsellor or someone I trust), and I'll use this programme alongside it.</label>
          )}
          <ErrorText error={error} />
          <div><Button onClick={start} loading={busy} disabled={!len}>Start programme</Button></div>
        </Card>
      )}
    </div>
  );
}
