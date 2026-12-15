"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { Button, Chip, Disclosure, EmptyState, ErrorText, Field, Input, Loading, Notice, PageHeader, SectionHeading, Textarea, cx } from "@/components/ui";
import { ApiError, del, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

const PARTS: [string, string, string][] = [
  ["situation", "What was happening?", "Where were you, who was there, what happened just before?"],
  ["thoughts", "What went through your mind?", "The words or pictures in your head."],
  ["sensations", "What did you notice in your body?", "Optional. For example tight chest, tired, restless."],
  ["behaviours", "What did you do?", "What you did, or felt like doing."],
  ["coping", "What helped, even a little?", "Anything that eased it."],
  ["helpful_response", "A kinder or more helpful way to see it", "What might you say to a friend in the same situation?"],
];
const EMPTY = { situation: "", situation_tags: [], thoughts: "", emotions: [], intensity: null, sensations: "", behaviours: "", coping: "", helped_tags: [], helpful_response: "" };

export default function InnerMap() {
  return <AppShell><InnerMapInner /></AppShell>;
}

function InnerMapInner() {
  const guide = useApi<any>("/inner-map/guide");
  const entries = useApi<any[]>("/inner-map/entries");
  const pat = useApi<any>("/inner-map/patterns");
  const [edit, setEdit] = useState<any>(null);
  const [safety, setSafety] = useState<any>(null);
  if (!guide.data || !entries.data) return <Loading label={tr("Loading your Inner Map")} />;
  const reload = () => { entries.reload(); pat.reload(); };
  if (edit) return <Editor g={guide.data} initial={edit} onDone={(s: any) => { setEdit(null); setSafety(s ?? null); reload(); }} onCancel={() => setEdit(null)} />;
  async function removeAll() {
    if (!confirm(tr("Delete your whole Inner Map, including your own observations? This can't be undone."))) return;
    await del("/inner-map"); reload();
  }
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("My Inner Map")} subtitle={tr("Notice how situations, thoughts, feelings and actions connect. Only you can see this.")} />
      {safety && <SafetyPanel safety={safety} onDismiss={() => setSafety(null)} />}
      <Button full size="lg" onClick={() => setEdit({ ...EMPTY })}>{tr("Map a moment")}</Button>
      <Disclosure summary={tr("See an example first")}>
        <div className="flex flex-col gap-4">{guide.data.examples.map((e: any, k: number) => <EntryView key={k} e={e} example />)}</div>
      </Disclosure>

      <Patterns p={pat.data} reload={pat.reload} setSafety={setSafety} />

      <section aria-labelledby="ent-h" className="flex flex-col gap-3">
        <SectionHeading id="ent-h">{tr("Your moments")}</SectionHeading>
        {entries.data.length === 0 ? <EmptyState title={tr("Nothing mapped yet")}>{tr("When something stirs up a strong feeling, map it here. Every part is optional.")}</EmptyState> : (
          <ul className="flex flex-col gap-3">{entries.data.map((e) => (
            <li key={e.id} className="rounded-[1.25rem] bg-surface p-4">
              <EntryView e={e} />
              <div className="mt-2 flex gap-4 text-[14px]">
                <button className="min-h-11 text-sage" onClick={() => setEdit(e)}>{tr("Edit")}</button>
                <button className="min-h-11 text-muted" onClick={async () => { if (confirm(tr("Delete this moment?"))) { await del(`/inner-map/entries/${e.id}`); reload(); } }}>{tr("Delete")}</button>
              </div>
            </li>))}</ul>)}
      </section>
      <p className="px-1 text-[13px] text-muted">{guide.data.privacy}</p>
      {entries.data.length > 0 && <button onClick={removeAll} className="min-h-11 self-start px-1 text-[14px] text-muted underline">{tr("Delete my whole Inner Map")}</button>}
    </div>
  );
}

function EntryView({ e, example }: { e: any; example?: boolean }) {
  const rows: [string, any][] = [[tr("Situation"), e.situation], [tr("Thoughts"), e.thoughts], [tr("Feelings"), [...(e.emotions ?? [])].join(", ") + (e.intensity != null ? ` (${e.intensity}/10)` : "")],
    [tr("Body"), e.sensations], [tr("What I did"), e.behaviours], [tr("What helped"), e.coping], [tr("A kinder view"), e.helpful_response]];
  return (
    <div>
      {example ? <p className="text-[13px] font-medium text-muted">{tr("Example")}</p> : e.created_at && <p className="text-[13px] text-muted">{new Date(e.created_at).toLocaleDateString(undefined, { day: "numeric", month: "short" })}{e.situation_tags?.length ? ` · ${e.situation_tags.join(", ")}` : ""}</p>}
      <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-[15px]">
        {rows.filter(([, v]) => v && String(v).trim()).map(([k, v]) => (<div key={k} className="contents"><dt className="text-muted">{k}</dt><dd className="text-ink">{v}</dd></div>))}
      </dl>
    </div>
  );
}

function Patterns({ p, reload, setSafety }: { p: any; reload: () => void; setSafety: (s: any) => void }) {
  const [note, setNote] = useState("");
  const [editing, setEditing] = useState<string | null>(null);
  const [editText, setEditText] = useState("");
  if (!p) return null;
  async function add() {
    if (!note.trim()) return;
    const r = await post("/inner-map/observations", { text: note }); setNote(""); setSafety(r.safety ?? null); reload();
  }
  return (
    <section aria-labelledby="pat-h" className="rounded-[1.25rem] bg-reflection p-5">
      <h2 id="pat-h" className="font-sans text-[16px] font-semibold text-ink">{tr("Patterns")}</h2>
      {!p.ready ? (
        <p className="mt-1 text-[15px] text-ink-soft">{tr("After {needed} more", { needed: p.needed })}{" "}{p.needed === 1 ? "moment" : "moments"}{tr(", simple patterns from what you've written can appear here. Nothing is guessed before then.")}</p>
      ) : (<>
        <p className="mt-1 text-[13px] font-medium text-ink-soft">{tr("Something you might notice")}</p>
        {p.suggestions.length ? <ul className="mt-1 flex flex-col gap-1.5 text-[15px] text-ink">{p.suggestions.map((s: any) => <li key={s.text} className="flex gap-2"><span aria-hidden="true" className="text-sage">•</span>{s.text}</li>)}</ul>
          : <p className="mt-1 text-[15px] text-ink-soft">{tr("No repeating patterns yet.")}</p>}
        <p className="mt-2 text-[12px] text-muted">{p.note}</p>
      </>)}
      <div className="mt-4 border-t border-ink/10 pt-3">
        <h3 className="font-sans text-[14px] font-semibold text-ink">{tr("What I've noticed")}</h3>
        <p className="text-[13px] text-ink-soft">{tr("Your own observations, kept separate from EUNOIA's suggestions.")}</p>
        <ul className="mt-2 flex flex-col">{p.observations.map((o: any) => (
          <li key={o.id} className="border-t border-ink/10 py-2 first:border-t-0">
            {editing === o.id ? (<div className="flex gap-2"><Input aria-label={tr("Edit observation")} value={editText} onChange={(e) => setEditText(e.target.value)} />
              <Button size="sm" onClick={async () => { await put(`/inner-map/observations/${o.id}`, { text: editText }); setEditing(null); reload(); }}>{tr("Save")}</Button></div>) : (<>
              <p className="text-[15px] text-ink">{o.text}</p>
              <div className="flex gap-4 text-[13px]"><button className="min-h-11 text-sage" onClick={() => { setEditing(o.id); setEditText(o.text); }}>{tr("Edit")}</button>
                <button className="min-h-11 text-muted" onClick={async () => { await del(`/inner-map/observations/${o.id}`); reload(); }}>{tr("Delete")}</button></div></>)}
          </li>))}</ul>
        <div className="mt-2 flex gap-2">
          <Input aria-label={tr("Add something you've noticed")} placeholder={tr("For example: Sunday evenings are harder")} value={note} maxLength={1000} onChange={(e) => setNote(e.target.value)} />
          <Button size="sm" variant="secondary" onClick={add} disabled={!note.trim()}>{tr("Add")}</Button>
        </div>
      </div>
    </section>
  );
}

function Tags({ label, options, value, onChange }: { label: string; options: string[]; value: string[]; onChange: (v: string[]) => void }) {
  return (
    <fieldset><legend className="mb-2 text-[14px] font-medium text-ink">{label}</legend>
      <div className="flex flex-wrap gap-2">{options.map((o) => <Chip key={o} selected={value.includes(o)} onClick={() => onChange(value.includes(o) ? value.filter((x) => x !== o) : value.length < 6 ? [...value, o] : value)}>{o}</Chip>)}</div>
    </fieldset>
  );
}

function Editor({ g, initial, onDone, onCancel }: { g: any; initial: any; onDone: (s?: any) => void; onCancel: () => void }) {
  const [e, setE] = useState<any>({ ...EMPTY, ...initial });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: string, v: any) => setE((x: any) => ({ ...x, [k]: v }));
  async function save() {
    setBusy(true); setErr(null);
    const body = { situation: e.situation, situation_tags: e.situation_tags, thoughts: e.thoughts, emotions: e.emotions, intensity: e.intensity,
      sensations: e.sensations, behaviours: e.behaviours, coping: e.coping, helped_tags: e.helped_tags, helpful_response: e.helpful_response };
    try {
      const r = initial.id ? await put(`/inner-map/entries/${initial.id}`, body) : await post("/inner-map/entries", body);
      onDone(r.safety);
    } catch (x) { setErr(x instanceof ApiError ? x.message : tr("Couldn't save. Your words are still here.")); } finally { setBusy(false); }
  }
  return (
    <div className="flex flex-col gap-5 pb-4">
      <button onClick={onCancel} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("My Inner Map")}</button>
      <PageHeader title={initial.id ? tr("Edit this moment") : tr("Map a moment")} subtitle={tr("Fill in as much or as little as you like. Every part is optional.")} />
      <Field label={tr(PARTS[0][1])} htmlFor="situation" hint={tr(PARTS[0][2])}><Textarea id="situation" value={e.situation ?? ""} maxLength={2000} onChange={(x) => set("situation", x.target.value)} /></Field>
      <Tags label={tr("Any of these? (optional)")} options={g.situations} value={e.situation_tags} onChange={(v) => set("situation_tags", v)} />
      <Field label={tr(PARTS[1][1])} htmlFor="thoughts" hint={tr(PARTS[1][2])}><Textarea id="thoughts" value={e.thoughts ?? ""} maxLength={2000} onChange={(x) => set("thoughts", x.target.value)} /></Field>
      <Tags label={tr("What did you feel?")} options={g.emotions} value={e.emotions} onChange={(v) => set("emotions", v)} />
      <fieldset><legend className="mb-2 text-[14px] font-medium text-ink">{tr("How strong was it?")}{" "}<span className="font-normal text-muted">{tr("Optional")}</span></legend>
        <div className="flex flex-wrap gap-1.5">{Array.from({ length: 11 }, (_, n) => (
          <button key={n} onClick={() => set("intensity", e.intensity === n ? null : n)} aria-pressed={e.intensity === n}
            className={cx("h-11 w-11 rounded-full border text-[14px]", e.intensity === n ? "border-primary bg-selected font-medium" : "border-border-strong/60 text-ink-soft")}>{n}</button>))}</div></fieldset>
      {PARTS.slice(2).map(([k, label, hint]) => (
        <div key={k} className="flex flex-col gap-3">
          <Field label={tr(label)} htmlFor={k} hint={tr(hint)}><Textarea id={k} value={e[k] ?? ""} maxLength={2000} onChange={(x) => set(k, x.target.value)} /></Field>
          {k === "coping" && <Tags label={tr("Quick picks (optional)")} options={g.helped} value={e.helped_tags} onChange={(v) => set("helped_tags", v)} />}
        </div>))}
      <Notice>{tr("This is for noticing, not diagnosing. If writing this brings up a lot, it's fine to stop and come back later.")}</Notice>
      <ErrorText error={err} />
      <Button full onClick={save} loading={busy}>{tr("Save to my Inner Map")}</Button>
    </div>
  );
}
