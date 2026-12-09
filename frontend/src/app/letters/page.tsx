"use client";
import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { DarkCard } from "@/components/today";
import { Button, Chip, cx, ErrorText, Loading } from "@/components/ui";
import { api, del, get, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Letters() {
  return <AppShell><Inner /></AppShell>;
}

function Inner() {
  const o = useApi<any>("/letters");
  const [reading, setReading] = useState<any>(null);
  const [consent, setConsent] = useState(false);
  const [choose, setChoose] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  if (o.loading && !o.data) return <Loading />;
  const d = o.data;
  if (!d) return null;
  if (reading) return <Reader letter={reading} onClose={() => { setReading(null); o.reload(); }} onChange={setReading} />;
  if (!d.permission.enabled || consent) return <Consent d={d} onDone={() => { setConsent(false); o.reload(); }} />;
  if (choose) return <Choose month={d.suggested_month} onDone={() => setChoose(false)} />;

  async function open(month: string) { setReading(await get(`/letters/${month}`)); }
  async function write(month: string) {
    setBusy(true); setErr(null);
    try { setReading(await post("/letters/generate", { month })); } catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }
  const ready = d.ready;
  const label = new Date(d.suggested_month + "-02").toLocaleDateString(undefined, { month: "long", year: "numeric" });
  return (
    <div className="flex flex-col gap-5 pb-8">
      <header className="rise pt-2">
        <p className="text-[12px] uppercase tracking-[0.14em] text-sage">A letter to myself</p>
        <h1 className="mt-1 text-[34px] leading-tight">Look how far you&apos;ve come.</h1>
      </header>
      <section className="paper-light letter-in rounded-[1.4rem] bg-[#f6f2e8] p-6 text-ink">
        <p className="text-[12px] uppercase tracking-[0.16em] text-sage">{ready?.generated ? "Ready for you" : "This month's letter"}</p>
        <h2 className="mt-2 font-display text-[26px] leading-snug">Your letter for {label}</h2>
        <p className="mt-2 text-sm text-muted">Written only from what you chose to share. Private to you, always.</p>
        <div className="mt-5 flex flex-wrap gap-3">
          {d.archive.some((a: any) => a.month === d.suggested_month)
            ? <Button onClick={() => open(d.suggested_month)} className="!bg-[#1c3528] !text-[#f2ede1]">Read my letter</Button>
            : <Button loading={busy} onClick={() => write(d.suggested_month)} className="!bg-[#1c3528] !text-[#f2ede1]">Write my letter</Button>}
          <Button variant="ghost" onClick={() => setChoose(true)}>Choose what&apos;s included</Button>
        </div>
        <ErrorText error={err} />
      </section>
      {d.archive.length > 0 && (
        <section>
          <h2 className="mb-2 font-sans text-[17px] font-medium">Your letters</h2>
          <ul className="divide-y divide-line overflow-hidden rounded-[1.25rem] bg-paper">
            {d.archive.map((a: any) => (
              <li key={a.month}><button onClick={() => open(a.month)} className="flex w-full items-center justify-between px-5 py-4 text-left hover:bg-beige/50">
                <span><span className="block font-display text-lg">{a.month_label}</span><span className="text-xs text-muted">{a.edited ? "Edited by you" : "Original"}{a.read ? "" : " · New"}</span></span>
                <span aria-hidden="true" className="text-muted">›</span></button></li>
            ))}
          </ul>
        </section>
      )}
      <button onClick={() => setConsent(true)} className="self-start text-sm text-muted underline">Sources and style</button>
    </div>
  );
}

function Consent({ d, onDone }: { d: any; onDone: () => void }) {
  const [src, setSrc] = useState<Record<string, boolean>>(d.permission.enabled ? d.permission.sources : { journal: true, mood: true, activities: true, goals: true, milestones: true, comfort: false });
  const [style, setStyle] = useState(d.permission.style || "gentle");
  const [err, setErr] = useState<string | null>(null);
  return (
    <div className="flex flex-col gap-5 pb-8">
      <header className="pt-2">
        <p className="text-[12px] uppercase tracking-[0.14em] text-sage">A letter to myself</p>
        <h1 className="mt-1 text-[30px] leading-tight">Before we write anything</h1>
        <p className="mt-2 text-ink-soft">Each month, EUNOIA can write you a private letter from things you recorded. You decide exactly what it may read. You can leave out single entries, edit the letter, export it or delete it. It&apos;s never shared.</p>
      </header>
      <DarkCard>
        <h2 className="font-sans text-[16px] font-medium">What may your letter use?</h2>
        <ul className="mt-3 space-y-2">
          {Object.entries(d.sources).map(([k, v]: any) => (
            <li key={k}><label className="flex items-center justify-between gap-3 text-[15px]"><span>{v}</span>
              <input type="checkbox" className="h-5 w-5" checked={!!src[k]} onChange={(e) => setSrc({ ...src, [k]: e.target.checked })} /></label></li>
          ))}
        </ul>
      </DarkCard>
      <section>
        <h2 className="mb-2 font-sans text-[16px] font-medium">How should it sound?</h2>
        <div className="flex flex-wrap gap-2">{Object.entries(d.styles).map(([k, v]: any) => <Chip key={k} selected={style === k} onClick={() => setStyle(k)}>{v}</Chip>)}</div>
      </section>
      <ErrorText error={err} />
      <div className="flex flex-wrap gap-3">
        <Button onClick={async () => { try { await put("/letters/permission", { consent: true, sources: src, style }); onDone(); } catch (e: any) { setErr(e.message); } }}>I&apos;m happy with this</Button>
        {d.permission.enabled && <Button variant="ghost" onClick={async () => { if (confirm("Turn off letters and delete all of them?")) { await post("/letters/permission/revoke", { delete_letters: true }); onDone(); } }}>Turn off and delete letters</Button>}
      </div>
    </div>
  );
}

function Choose({ month, onDone }: { month: string; onDone: () => void }) {
  const c = useApi<any>(`/letters/candidates?month=${month}`);
  if (!c.data) return <Loading />;
  return (
    <div className="flex flex-col gap-4 pb-8">
      <button onClick={onDone} className="self-start text-sm text-muted">← Back</button>
      <h1 className="text-3xl">Choose what&apos;s included</h1>
      <p className="text-sm text-muted">Untick anything you&apos;d rather your letter didn&apos;t mention. {c.data.mood_days ? `Your check-ins from ${c.data.mood_days} days are counted, never quoted.` : ""}</p>
      {c.data.items.length === 0 && <p className="text-sm text-muted">Nothing from this month in the sources you allowed.</p>}
      <ul className="divide-y divide-line rounded-[1.25rem] bg-paper">
        {c.data.items.map((it: any) => (
          <li key={it.source_type + it.source_id}><label className="flex items-center gap-3 px-5 py-3">
            <input type="checkbox" className="h-5 w-5" checked={!it.excluded} onChange={async (e) => {
              await put("/letters/exclusions", { source_type: it.source_type, source_id: it.source_id, excluded: !e.target.checked }); c.reload();
            }} />
            <span className="min-w-0"><span className="block truncate text-[15px]">{it.label}</span><span className="text-xs capitalize text-muted">{it.source_type}{it.date ? ` · ${it.date}` : ""}</span></span>
          </label></li>
        ))}
      </ul>
    </div>
  );
}

function Reader({ letter, onClose, onChange }: { letter: any; onClose: () => void; onChange: (l: any) => void }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<any>(letter);
  async function save() { onChange(await put(`/letters/${letter.month}`, { sections: draft.sections, intentions: draft.intentions })); setEditing(false); }
  async function download() {
    const text = await api<string>(`/letters/${letter.month}/export`);
    const blob = new Blob([typeof text === "string" ? text : JSON.stringify(text)], { type: "text/plain" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = `eunoia-letter-${letter.month}.txt`; a.click();
  }
  const L = editing ? draft : letter;
  return (
    <div className="pb-10">
      <div className="mb-4 flex items-center justify-between"><button onClick={onClose} className="text-sm text-muted">← Letters</button>
        <div className="flex gap-3 text-sm">{editing ? <><button onClick={save} className="text-sage">Save</button><button onClick={() => { setDraft(letter); setEditing(false); }} className="text-muted">Cancel</button></>
          : <><button onClick={() => { setDraft(structuredClone(letter)); setEditing(true); }} className="text-sage">Edit</button><button onClick={download} className="text-muted">Export</button>
            <button onClick={async () => { if (confirm("Delete this letter?")) { await del(`/letters/${letter.month}`); onClose(); } }} className="text-muted">Delete</button></>}</div></div>
      <article className="paper-light letter-in rounded-[1.6rem] bg-[#f6f2e8] px-6 py-9 text-ink shadow-[0_20px_60px_-30px_rgba(0,0,0,.6)] sm:px-12">
        <p className="text-center text-[11px] uppercase tracking-[0.3em] text-sage">EUNOIA</p>
        <h1 className="mt-3 text-center font-display text-[28px] leading-tight">{letter.title}</h1>
        <div className="mx-auto my-6 h-px w-16 bg-[#cfd9cc]" />
        {L.sections.map((s: any, si: number) => (
          <section key={s.key} className="mb-6">
            {s.heading && <h2 className="mb-2 text-[12px] font-sans font-medium uppercase tracking-[0.18em] text-sage">{s.heading}</h2>}
            {s.paragraphs.map((p: any, pi: number) => editing ? (
              <textarea key={pi} value={p.text} onChange={(e) => { const n = structuredClone(draft); n.sections[si].paragraphs[pi].text = e.target.value; setDraft(n); }}
                className="mb-2 w-full rounded-lg border border-line bg-paper p-2 font-display text-[17px] leading-relaxed" rows={Math.max(2, Math.ceil(p.text.length / 60))} />
            ) : (
              <p key={pi} className={cx("mb-3 whitespace-pre-line font-display text-[18px] leading-[1.7]", p.kind === "interpretation" && "italic text-ink-soft")}>{p.text}</p>
            ))}
            {s.key === "looking_ahead" && (
              <div className="mt-3 space-y-2">
                {(L.intentions ?? ["", ""]).map((t: string, i: number) => editing || !t ? (
                  <input key={i} value={t} placeholder={`Intention ${i + 1}`} disabled={!editing} onChange={(e) => { const n = structuredClone(draft); n.intentions[i] = e.target.value; setDraft(n); }}
                    className="w-full border-b border-dashed border-[#cfd9cc] bg-transparent py-1 font-display text-[17px] placeholder:text-muted/60" />
                ) : <p key={i} className="font-display text-[17px]">— {t}</p>)}
                {!editing && <button onClick={() => { setDraft(structuredClone(letter)); setEditing(true); }} className="text-sm text-sage">Write your intentions</button>}
              </div>
            )}
          </section>
        ))}
        <p className="mt-8 border-t border-[#e3ddd0] pt-4 text-[12px] leading-relaxed text-muted">{letter.about} Italic lines are gentle readings, not facts.</p>
      </article>
    </div>
  );
}
