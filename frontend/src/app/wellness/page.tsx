"use client";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { DarkCard } from "@/components/today";
import { Button, Chip, cx, ErrorText, Field, Input, Loading, Select, Textarea } from "@/components/ui";
import { del, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Wellness() {
  return <AppShell><Inner /></AppShell>;
}

const iso = (d: Date) => d.toISOString().slice(0, 10);

function Calendar({ periods, est }: { periods: any[]; est: any }) {
  const today = new Date(); const y = today.getFullYear(); const m = today.getMonth();
  const first = new Date(y, m, 1); const days = new Date(y, m + 1, 0).getDate(); const pad = (first.getDay() + 6) % 7;
  const inPeriod = (d: string) => periods.some((p) => d >= p.start_date && d <= (p.end_date ?? p.start_date));
  const nextStart = est?.estimated_next_start; const plen = est?.average_period_length ?? 5;
  const predicted = (d: string) => nextStart && d >= nextStart && d < iso(new Date(new Date(nextStart).getTime() + plen * 864e5));
  return (
    <div>
      <p className="mb-2 font-display text-lg">{today.toLocaleDateString(undefined, { month: "long", year: "numeric" })}</p>
      <div className="grid grid-cols-7 gap-1 text-center text-[11px] text-muted">{["M", "T", "W", "T", "F", "S", "S"].map((d, i) => <span key={i}>{d}</span>)}</div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {Array.from({ length: pad }).map((_, i) => <span key={"p" + i} />)}
        {Array.from({ length: days }, (_, i) => { const d = iso(new Date(Date.UTC(y, m, i + 1))); const isT = i + 1 === today.getDate();
          return <span key={d} className={cx("flex aspect-square items-center justify-center rounded-full text-sm", inPeriod(d) ? "bg-[#c97a7a] text-white" : predicted(d) ? "border border-dashed border-[#c97a7a] text-ink" : "text-ink-soft", isT && "ring-1 ring-sage")}
            aria-label={`${d}${inPeriod(d) ? ", period logged" : predicted(d) ? ", estimated period" : ""}`}>{i + 1}</span>; })}
      </div>
      <p className="mt-2 flex gap-4 text-[11px] text-muted"><span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-full bg-[#c97a7a]" />Logged</span><span><span className="mr-1 inline-block h-2.5 w-2.5 rounded-full border border-dashed border-[#c97a7a]" />Estimate</span></p>
    </div>
  );
}

function Inner() {
  const s = useApi<any>("/wellness/cycle");
  const [agree, setAgree] = useState(false);
  const [form, setForm] = useState<any>(null);
  const [log, setLog] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  if (s.loading && !s.data) return <Loading />;
  const d = s.data;
  if (!d) return null;
  if (!d.enabled) return (
    <div className="flex flex-col gap-5 pb-8">
      <header className="pt-2"><p className="text-[12px] uppercase tracking-[0.14em] text-sage">Women&apos;s Wellness · optional</p>
        <h1 className="mt-1 text-[30px] leading-tight">Track your cycle, privately.</h1>
        <p className="mt-2 text-ink-soft">Log periods, symptoms, energy and sleep, and see gentle estimates. It&apos;s completely optional and only appears if you turn it on.</p></header>
      <DarkCard className="space-y-2 text-sm text-ink-soft">
        <p>• Encrypted, and never used for analytics, advertising or AI training.</p>
        <p>• Never used to interpret your mood or mental health, and never shared with EUNOIA Twin.</p>
        <p>• Export or delete it any time. Turning it off can delete everything.</p>
        <p className="text-muted">{d.disclaimer}</p>
      </DarkCard>
      <label className="flex items-start gap-3 text-sm"><input type="checkbox" className="mt-1 h-5 w-5" checked={agree} onChange={(e) => setAgree(e.target.checked)} />I agree to EUNOIA storing my cycle information for this feature.</label>
      <Button disabled={!agree} className="self-start" onClick={async () => { await post("/wellness/cycle/enable", { consent: true }); s.reload(); }}>Turn on</Button>
    </div>
  );
  const e = d.estimates;
  return (
    <div className="flex flex-col gap-4 pb-8">
      <header className="pt-2"><p className="text-[12px] uppercase tracking-[0.14em] text-sage">Women&apos;s Wellness</p><h1 className="mt-1 text-[30px]">Your cycle</h1></header>
      <DarkCard>
        {e.has_data ? (
          <div className="grid grid-cols-2 gap-4">
            <div><p className="text-xs text-muted">Next period (estimate)</p><p className="font-display text-2xl">{e.late_by_days ? `${e.late_by_days} days late` : `in ${e.days_until_next} days`}</p></div>
            <div><p className="text-xs text-muted">Today</p><p className="font-display text-2xl">{e.day_in_cycle ? `Day ${e.day_in_cycle}` : "—"}</p><p className="text-xs text-muted">{e.phase_label}</p></div>
            <div><p className="text-xs text-muted">Average cycle</p><p className="text-lg">{e.average_cycle_length} days</p></div>
            <div><p className="text-xs text-muted">Average period</p><p className="text-lg">{e.average_period_length} days</p></div>
            {e.irregular && <p className="col-span-2 text-sm text-amber">Your cycles vary quite a bit, so estimates are less certain.</p>}
          </div>
        ) : <p className="text-ink-soft">Log your last period to see estimates.</p>}
      </DarkCard>
      <DarkCard><Calendar periods={d.periods} est={e} /></DarkCard>
      <div className="flex gap-2">
        <Button onClick={() => setForm({ start_date: iso(new Date()), end_date: "", flow: "", symptoms: [], notes: "" })}>Log a period</Button>
        <Button variant="secondary" onClick={() => setLog({ log_date: iso(new Date()), mood: 3, energy: 3, sleep: 3, symptoms: [], notes: "" })}>Log today</Button>
      </div>
      {form && <DarkCard className="flex flex-col gap-3">
        <div className="grid grid-cols-2 gap-3"><Field label="Started"><Input type="date" value={form.start_date} onChange={(x) => setForm({ ...form, start_date: x.target.value })} /></Field>
          <Field label="Ended (optional)"><Input type="date" value={form.end_date} onChange={(x) => setForm({ ...form, end_date: x.target.value })} /></Field></div>
        <Field label="Flow"><Select value={form.flow} onChange={(x) => setForm({ ...form, flow: x.target.value })}><option value="">—</option>{["spotting", "light", "medium", "heavy"].map((f) => <option key={f}>{f}</option>)}</Select></Field>
        <div className="flex flex-wrap gap-1.5">{d.symptoms.map((y: string) => <Chip key={y} selected={form.symptoms.includes(y)} onClick={() => setForm({ ...form, symptoms: form.symptoms.includes(y) ? form.symptoms.filter((z: string) => z !== y) : [...form.symptoms, y] })}>{y.replace("_", " ")}</Chip>)}</div>
        <Field label="Notes"><Textarea value={form.notes} onChange={(x) => setForm({ ...form, notes: x.target.value })} className="min-h-20" /></Field>
        <ErrorText error={err} />
        <div className="flex gap-2"><Button onClick={async () => { setErr(null); try { await post("/wellness/cycle/periods", { ...form, end_date: form.end_date || null, flow: form.flow || null, notes: form.notes || null }); setForm(null); s.reload(); } catch (x: any) { setErr(x.message); } }}>Save</Button><Button variant="ghost" onClick={() => setForm(null)}>Cancel</Button></div>
      </DarkCard>}
      {log && <DarkCard className="flex flex-col gap-3">
        {(["mood", "energy", "sleep"] as const).map((k) => <Field key={k} label={k[0].toUpperCase() + k.slice(1)}><div className="flex gap-1">{[1, 2, 3, 4, 5].map((n) => <Chip key={n} selected={log[k] === n} onClick={() => setLog({ ...log, [k]: n })}>{n}</Chip>)}</div></Field>)}
        <div className="flex flex-wrap gap-1.5">{d.symptoms.map((y: string) => <Chip key={y} selected={log.symptoms.includes(y)} onClick={() => setLog({ ...log, symptoms: log.symptoms.includes(y) ? log.symptoms.filter((z: string) => z !== y) : [...log.symptoms, y] })}>{y.replace("_", " ")}</Chip>)}</div>
        <div className="flex gap-2"><Button onClick={async () => { await post("/wellness/cycle/logs", { ...log, notes: log.notes || null }); setLog(null); s.reload(); }}>Save</Button><Button variant="ghost" onClick={() => setLog(null)}>Cancel</Button></div>
      </DarkCard>}
      {d.periods.length > 0 && <section><h2 className="mb-2 font-sans text-[16px] font-medium">History</h2>
        <ul className="divide-y divide-line rounded-[1.25rem] bg-paper">{d.periods.map((p: any) => <li key={p.id} className="flex items-center justify-between px-5 py-3 text-sm">
          <span>{p.start_date}{p.end_date ? ` → ${p.end_date}` : ""}{p.flow ? ` · ${p.flow}` : ""}</span>
          <button className="text-muted" onClick={async () => { await del(`/wellness/cycle/periods/${p.id}`); s.reload(); }}>Delete</button></li>)}</ul></section>}
      <p className="text-[12px] text-muted">{d.disclaimer}</p>
      <div className="flex gap-3 text-sm"><button className="text-muted underline" onClick={async () => { await post("/wellness/cycle/disable", { delete_data: false }); s.reload(); }}>Turn off</button>
        <button className="text-muted underline" onClick={async () => { if (confirm("Turn off and permanently delete all cycle data?")) { await post("/wellness/cycle/disable", { delete_data: true }); s.reload(); } }}>Turn off and delete everything</button></div>
    </div>
  );
}
