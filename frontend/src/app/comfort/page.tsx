"use client";
import { t as tr } from "@/lib/i18n";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SafetyPanel } from "@/components/SafetyPanel";
import { DarkCard } from "@/components/today";
import { Button, cx, ErrorText, Field, Input, Loading, PageHeader, SectionHeading, Select, Textarea } from "@/components/ui";
import { del, patch, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Comfort() {
  return <AppShell><Inner /></AppShell>;
}

const EMPTY = { category: "places", title: "", description: "", notes: "", photo: null as string | null, favourite: false, private: false, easy_to_reach: false };

async function shrink(file: File): Promise<string> {
  const img = await createImageBitmap(file);
  const s = Math.min(1, 900 / Math.max(img.width, img.height));
  const c = document.createElement("canvas");
  c.width = img.width * s; c.height = img.height * s;
  c.getContext("2d")!.drawImage(img, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.78);
}

function Inner() {
  const o = useApi<any>("/comfort");
  const saved = useApi<any[]>("/activities/saved");
  const [cat, setCat] = useState<string>("all");
  const [edit, setEdit] = useState<any>(null);
  const [newCat, setNewCat] = useState("");
  const [err, setErr] = useState<string | null>(null);
  const [safety, setSafety] = useState<any>(null);
  if (o.loading && !o.data) return <Loading />;
  const d = o.data;
  if (!d) return null;
  const cats: any[] = d.categories;
  const catOf = (k: string) => cats.find((c) => c.key === k);
  const items = d.items.filter((i: any) => cat === "all" || i.category === cat);

  async function save() {
    setErr(null);
    try {
      const body = { ...edit, description: edit.description || null, notes: edit.notes || null };
      const r = edit.id ? await put(`/comfort/items/${edit.id}`, body) : await post("/comfort/items", body);
      setSafety(r.safety); setEdit(null); o.reload();
    } catch (e: any) { setErr(e.message); }
  }

  if (edit) {
    const c = catOf(edit.category);
    return (
      <div className="flex flex-col gap-4 pb-8">
        <button onClick={() => setEdit(null)} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("My Comfort List")}</button>
        <h1 className="text-3xl">{edit.id ? tr("Edit") : tr("Add something")}</h1>
        <Field label={tr("Category")}><Select value={edit.category} onChange={(e) => setEdit({ ...edit, category: e.target.value })}>
          {cats.map((x) => <option key={x.key} value={x.key}>{x.title}</option>)}</Select></Field>
        <Field label={tr("What is it?")} hint={c?.hint}><Input value={edit.title} maxLength={200} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></Field>
        {edit.category === "people" && <p className="text-xs text-muted">{tr("A name or nickname is plenty. Please don't add phone numbers or addresses; EUNOIA never contacts anyone.")}</p>}
        <Field label={tr("Why it helps (optional)")}><Textarea value={edit.description ?? ""} onChange={(e) => setEdit({ ...edit, description: e.target.value })} /></Field>
        <Field label={tr("Personal notes (optional)")}><Textarea value={edit.notes ?? ""} onChange={(e) => setEdit({ ...edit, notes: e.target.value })} /></Field>
        <Field label={tr("Photo (optional)")}>
          <input type="file" accept="image/jpeg,image/png,image/webp" onChange={async (e) => { const f = e.target.files?.[0]; if (f) setEdit({ ...edit, photo: await shrink(f) }); }} className="text-sm" />
        </Field>
        {edit.photo && <div className="flex items-center gap-3"><img src={edit.photo} alt="" className="h-20 w-20 rounded-xl object-cover" /><button className="text-sm text-muted" onClick={() => setEdit({ ...edit, photo: null })}>{tr("Remove")}</button></div>}
        <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={edit.favourite} onChange={(e) => setEdit({ ...edit, favourite: e.target.checked })} />{" "}{tr("Favourite")}</label>
        <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={edit.private} onChange={(e) => setEdit({ ...edit, private: e.target.checked })} />
          <span>{tr("Keep private")}<span className="block text-xs text-muted">{tr("Never suggested, never used in letters or anywhere else.")}</span></span></label>
        {edit.category === "places" && <label className="flex items-start gap-2 text-sm"><input type="checkbox" className="mt-1" checked={edit.easy_to_reach} onChange={(e) => setEdit({ ...edit, easy_to_reach: e.target.checked })} />
          <span>{tr("Easy and safe for me to get to")}<span className="block text-xs text-muted">{tr("Only then will we ever suggest going there.")}</span></span></label>}
        <ErrorText error={err} />
        <div className="flex gap-3"><Button onClick={save} disabled={!edit.title.trim()}>{tr("Save")}</Button>
          {edit.id && <Button variant="ghost" onClick={async () => { await del(`/comfort/items/${edit.id}`); setEdit(null); o.reload(); }}>{tr("Delete")}</Button>}</div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5 pb-8">
      <PageHeader title={tr("My Comfort List")} subtitle={tr("Little things that make life feel a little lighter.")}
        action={<Button size="sm" onClick={() => setEdit({ ...EMPTY, category: cat === "all" ? "places" : cat })}>{tr("Add")}</Button>} />
      {safety && <SafetyPanel safety={safety} />}
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 no-scrollbar">
        {[{ key: "all", title: tr("All") }, ...cats].map((c) => (
          <button key={c.key} onClick={() => setCat(c.key)} aria-pressed={cat === c.key}
            className={cx("min-h-10 shrink-0 rounded-full border px-4 text-[14px]", cat === c.key ? "border-primary bg-selected text-ink" : "border-border-strong/60 text-ink-soft")}>{c.icon ? `${c.icon} ` : ""}{c.title}</button>
        ))}
      </div>
      {items.length === 0 ? (
        <DarkCard className="text-center">
          <p className="font-display text-xl">{cat === "all" ? tr("Your list is waiting for you.") : tr("Nothing in {v} yet.", { v: catOf(cat)?.title })}</p>
          <p className="mx-auto mt-2 max-w-sm text-sm text-muted">{cat === "all" ? tr("A coffee shop, a song, a film, a person you love talking to. Add whatever makes things feel a little lighter.") : catOf(cat)?.hint}</p>
        </DarkCard>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {items.map((i: any) => (
            <li key={i.id}>
              <DarkCard className="flex h-full gap-3 p-4">
                {i.photo ? <img src={i.photo} alt="" className="h-16 w-16 shrink-0 rounded-xl object-cover" />
                  : <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-beige text-2xl" aria-hidden="true">{catOf(i.category)?.icon ?? "✦"}</div>}
                <button onClick={() => setEdit({ ...EMPTY, ...i })} className="min-w-0 flex-1 text-start">
                  <p className="text-[15px] text-ink">{i.title}</p>
                  {i.description && <p className="mt-0.5 line-clamp-2 text-[13px] text-muted">{i.description}</p>}
                  <p className="mt-1 text-[11px] text-muted">{catOf(i.category)?.title}{i.private ? " · Private" : ""}</p>
                </button>
                <button className="grid h-11 w-11 shrink-0 place-items-center rounded-full text-amber" aria-label={i.favourite ? tr("Unfavourite") : tr("Favourite")} aria-pressed={i.favourite} onClick={async () => { await patch(`/comfort/items/${i.id}/favourite`, { favourite: !i.favourite }); o.reload(); }}>
                  <svg width="18" height="18" viewBox="0 0 24 24" fill={i.favourite ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.6"><path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z" /></svg>
                </button>
              </DarkCard>
            </li>
          ))}
        </ul>
      )}
      {(saved.data ?? []).length > 0 && (
        <section aria-labelledby="saved-h">
          <SectionHeading id="saved-h">{tr("Ideas you saved for later")}</SectionHeading>
          <ul className="overflow-hidden rounded-[1.25rem] bg-surface">
            {(saved.data ?? []).map((a: any) => (
              <li key={a.key} className="flex min-h-14 items-center justify-between gap-3 border-t border-line px-4 py-2 first:border-t-0">
                <span className="min-w-0"><span className="block text-[15px] text-ink">{a.title}</span><span className="block truncate text-[13px] text-muted">{a.text}</span></span>
                <button className="min-h-11 shrink-0 px-1 text-[14px] text-muted" onClick={async () => { await post(`/activities/${a.key}/feedback`, { action: "unsaved" }); saved.reload(); }} aria-label={tr("Remove {title}", { title: a.title })}>{tr("Remove")}</button>
              </li>))}
          </ul>
        </section>
      )}
      <details className="text-sm">
        <summary className="cursor-pointer text-muted">{tr("Create your own category")}</summary>
        <div className="mt-2 flex gap-2"><Input value={newCat} maxLength={60} onChange={(e) => setNewCat(e.target.value)} placeholder={tr("e.g. Little rituals")} />
          <Button variant="secondary" size="sm" onClick={async () => { if (newCat.trim()) { await post("/comfort/categories", { name: newCat.trim() }); setNewCat(""); o.reload(); } }}>{tr("Add")}</Button></div>
      </details>
      <p className="text-[12px] text-muted">{d.privacy_note}</p>
    </div>
  );
}
