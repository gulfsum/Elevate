"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button, EmptyState, ErrorText, Field, Input, Loading, Notice, PageHeader, Select, Sheet, Textarea, cx } from "@/components/ui";
import { ApiError, del, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

const BLANK = { name: "", relationship: "friend", phone: "", email: "", note: "", share: [] as string[], in_plan: true };

export default function SupportCircle() {
  return <AppShell><Inner /></AppShell>;
}

function Inner() {
  const c = useApi<any>("/support-circle");
  const plan = useApi<any>("/plan");
  const [edit, setEdit] = useState<any>(null);
  const [msg, setMsg] = useState<any>(null);
  if (!c.data) return <Loading label={tr("Loading your Support Circle")} />;
  const d = c.data;
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title={tr("Support Circle")} subtitle={tr("The people you'd turn to. Entirely optional, and only you can see it.")} />
      <Notice tone="sage">{d.promise}</Notice>
      {d.contacts.length === 0 ? <EmptyState title={tr("No one added yet")}>{tr("You might add a friend, a family member, a partner, a therapist or a counsellor. Just a first name is enough.")}</EmptyState> : (
        <ul className="flex flex-col gap-3">{d.contacts.map((p: any) => (
          <li key={p.id} className="rounded-[1.25rem] bg-surface p-4">
            <p className="text-[17px] font-medium text-ink">{p.name}</p>
            <p className="text-[14px] text-ink-soft">{p.relationship_label}{p.note ? ` · ${p.note}` : ""}</p>
            <div className="mt-2 flex flex-wrap gap-x-4">
              <button className="min-h-11 text-[15px] font-medium text-sage" onClick={() => setMsg(p)}>{tr("Write a message")}</button>
              <button className="min-h-11 text-[15px] text-ink-soft" onClick={() => setEdit({ ...BLANK, ...p, phone: p.phone ?? "", email: p.email ?? "", note: p.note ?? "" })}>{tr("Edit")}</button>
              <button className="min-h-11 text-[15px] text-muted" onClick={async () => { if (confirm(tr("Remove {name}?", { name: p.name }))) { await del(`/support-circle/${p.id}`); c.reload(); } }}>{tr("Remove")}</button>
            </div>
          </li>))}</ul>)}
      <Button variant="secondary" full onClick={() => setEdit({ ...BLANK })}>{tr("Add someone")}</Button>
      <p className="px-1 text-[13px] text-muted">{d.reminder}</p>
      <Sheet open={!!edit} onClose={() => setEdit(null)} title={edit?.id ? tr("Edit") : tr("Add someone")}>
        {edit && <Editor d={d} initial={edit} onDone={() => { setEdit(null); c.reload(); }} />}
      </Sheet>
      <Sheet open={!!msg} onClose={() => setMsg(null)} title={msg ? tr("A message to {name}", { name: msg.name }) : tr("Message")}>
        {msg && <Compose p={msg} templates={d.templates} plan={plan.data?.data} />}
      </Sheet>
    </div>
  );
}

function Editor({ d, initial, onDone }: { d: any; initial: any; onDone: () => void }) {
  const [f, setF] = useState<any>(initial);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: string, v: any) => setF((x: any) => ({ ...x, [k]: v }));
  async function save() {
    setBusy(true); setErr(null);
    const body = { name: f.name, relationship: f.relationship, phone: f.phone || null, email: f.email || null, note: f.note || null, share: f.share, in_plan: f.in_plan };
    try { initial.id ? await put(`/support-circle/${initial.id}`, body) : await post("/support-circle", body); onDone(); }
    catch (e) { setErr(e instanceof ApiError ? e.message : tr("Couldn't save.")); } finally { setBusy(false); }
  }
  return (
    <div className="flex flex-col gap-4">
      <Field label={tr("Name")} htmlFor="n"><Input id="n" value={f.name} maxLength={80} onChange={(e) => set("name", e.target.value)} /></Field>
      <Field label={tr("Who are they to you?")} htmlFor="r"><Select id="r" value={f.relationship} onChange={(e) => set("relationship", e.target.value)}>
        {Object.entries(d.relationships).map(([k, v]) => <option key={k} value={k}>{v as string}</option>)}</Select></Field>
      <Field label={tr("Phone (optional)")} htmlFor="ph" hint={tr("Only used to open your own messages app when you tap.")}><Input id="ph" type="tel" value={f.phone} maxLength={40} onChange={(e) => set("phone", e.target.value)} /></Field>
      <Field label={tr("Email (optional)")} htmlFor="em"><Input id="em" type="email" value={f.email} maxLength={120} onChange={(e) => set("email", e.target.value)} /></Field>
      <Field label={tr("A note for yourself (optional)")} htmlFor="no"><Input id="no" value={f.note} maxLength={500} onChange={(e) => set("note", e.target.value)} placeholder={tr("For example: good listener, best in the evenings")} /></Field>
      <fieldset><legend className="mb-1 text-[15px] font-medium text-ink">{tr("What you're happy to share with them")}</legend>
        {[["plan", tr("My plan for staying well")], ["how_im_doing", tr("How I'm doing")]].map(([k, l]) => (
          <label key={k} className="flex min-h-11 items-center gap-3 text-[15px] text-ink-soft"><input type="checkbox" className="h-5 w-5" checked={f.share.includes(k)}
            onChange={(e) => set("share", e.target.checked ? [...f.share, k] : f.share.filter((x: string) => x !== k))} />{l}</label>))}
        <p className="text-[13px] text-muted">{tr("This only changes which message templates are offered. Nothing is ever sent automatically.")}</p>
      </fieldset>
      <label className="flex min-h-11 items-center gap-3 text-[15px] text-ink-soft"><input type="checkbox" className="h-5 w-5" checked={f.in_plan} onChange={(e) => set("in_plan", e.target.checked)} />{tr("Suggest them in my plan")}</label>
      <ErrorText error={err} />
      <Button full onClick={save} loading={busy} disabled={!f.name.trim()}>{tr("Save")}</Button>
    </div>
  );
}

function Compose({ p, templates, plan }: { p: any; templates: any[]; plan?: Record<string, string> }) {
  const allowed = templates.filter((t) => t.key !== "share_plan" || p.share.includes("plan"));
  const [k, setK] = useState(allowed[0]?.key);
  const t = allowed.find((x) => x.key === k);
  const planText = plan ? [plan.skills, plan.coping].filter(Boolean).join(". ") : "";
  const [text, setText] = useState(t ? t.text.replace("{name}", p.name).replace("{plan}", planText || "…") : "");
  const [copied, setCopied] = useState(false);
  const pick = (key: string) => { const x = allowed.find((y) => y.key === key); setK(key); setText(x.text.replace("{name}", p.name).replace("{plan}", planText || "…")); };
  const enc = encodeURIComponent(text);
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-2" role="radiogroup" aria-label={tr("Choose a starting point")}>{allowed.map((x) => (
        <button key={x.key} role="radio" aria-checked={k === x.key} onClick={() => pick(x.key)}
          className={cx("min-h-11 rounded-xl border px-4 py-2 text-start text-[15px]", k === x.key ? "border-primary bg-selected text-ink" : "border-border-strong/50 text-ink-soft")}>{x.title}</button>))}</div>
      <Field label={tr("Your message")} htmlFor="m" hint={tr("Change anything you like. You decide whether to send it.")}><Textarea id="m" className="min-h-28" value={text} onChange={(e) => setText(e.target.value)} /></Field>
      <div className="flex flex-col gap-2">
        {p.phone && <a href={`sms:${p.phone.replace(/[^0-9+]/g, "")}?&body=${enc}`} className="flex min-h-12 items-center justify-center rounded-full bg-primary px-5 font-medium text-primary-foreground">{tr("Open in Messages")}</a>}
        {p.phone && <a href={`https://wa.me/${p.phone.replace(/[^0-9]/g, "")}?text=${enc}`} target="_blank" rel="noreferrer" className="flex min-h-12 items-center justify-center rounded-full border border-border-strong/60 px-5 font-medium text-ink">{tr("Open in WhatsApp")}</a>}
        {p.email && <a href={`mailto:${p.email}?body=${enc}`} className="flex min-h-12 items-center justify-center rounded-full border border-border-strong/60 px-5 font-medium text-ink">{tr("Open in email")}</a>}
        <button onClick={async () => { try { await navigator.clipboard.writeText(text); setCopied(true); } catch { /* not available */ } }} className="min-h-11 text-[15px] font-medium text-sage">{copied ? tr("Copied") : tr("Copy the message")}</button>
      </div>
      <p className="text-[13px] text-muted">{tr("Nothing is sent from EUNOIA. These buttons open your own apps, and the message only goes if you send it there.")}</p>
    </div>
  );
}
