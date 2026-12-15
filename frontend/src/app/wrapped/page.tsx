"use client";
import { t as tr } from "@/lib/i18n";
import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Scene } from "@/components/Scene";
import { DarkCard } from "@/components/today";
import { Button, cx, ErrorText, Loading } from "@/components/ui";
import { get, post, put } from "@/lib/api";
import { useApi } from "@/lib/useApi";

export default function Wrapped() {
  return <AppShell><Inner /></AppShell>;
}

function Inner() {
  const o = useApi<any>("/wrapped");
  const [w, setW] = useState<any>(null);
  const [playing, setPlaying] = useState(false);
  const [share, setShare] = useState(false);
  const [setup, setSetup] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (o.loading && !o.data) return <Loading />;
  const d = o.data;
  if (!d) return null;
  if (!d.enabled || setup) return <Consent d={d} onDone={() => { setSetup(false); o.reload(); }} />;
  if (w && playing) return <Story w={w} onClose={() => { setPlaying(false); o.reload(); }} onShare={() => { setPlaying(false); setShare(true); }} />;
  if (w && share) return <Share w={w} onDone={(nw) => { setW(nw); setShare(false); }} />;

  async function load(month: string, gen = false) {
    setBusy(true); setErr(null);
    try { const x = gen ? await post("/wrapped/generate", { month }) : await get(`/wrapped/${month}`); setW(x); setPlaying(true); }
    catch (e: any) { setErr(e.message); } finally { setBusy(false); }
  }
  const label = new Date(d.suggested_month + "-02").toLocaleDateString(undefined, { month: "long", year: "numeric" });
  const has = d.archive.some((a: any) => a.month === d.suggested_month);
  return (
    <div className="flex flex-col gap-5 pb-8">
      <header className="rise pt-2">
        <p className="text-[13px] font-medium text-muted">{tr("EUNOIA Wrapped")}</p>
        <h1 className="mt-1 text-[34px] leading-tight">{tr("Another month of being you.")}</h1>
      </header>
      <button onClick={() => load(d.suggested_month, !has)} className="rise-2 overflow-hidden rounded-[1.6rem] bg-paper text-start">
        <div className="aspect-[16/10]"><Scene kind="dusk" /></div>
        <div className="p-5">
          <p className="text-[13px] font-medium text-muted">{label}</p>
          <p className="mt-1 font-display text-[26px] leading-tight">{tr("Look at everything {v} held for you.", { v: label.split(" ")[0] })}</p>
          <span className="mt-4 inline-flex h-11 items-center rounded-full bg-ink px-6 text-[15px] font-medium text-ivory">{busy ? tr("Opening…") : has ? tr("Replay") : tr("Play my Wrapped")}</span>
        </div>
      </button>
      <ErrorText error={err} />
      {d.archive.length > 0 && (
        <section><h2 className="mb-2 font-sans text-[17px] font-medium">{tr("Previous months")}</h2>
          <ul className="divide-y divide-line overflow-hidden rounded-[1.25rem] bg-paper">
            {d.archive.map((a: any) => <li key={a.month}><button onClick={() => load(a.month)} className="flex w-full justify-between px-5 py-4 text-start hover:bg-beige/50">
              <span className="font-display text-lg">{a.month_label}</span><span className="text-sm text-muted">{a.saved ? tr("Saved") : tr("Watch")}</span></button></li>)}
          </ul></section>
      )}
      <p className="text-[12px] text-muted">{tr("Private by default. Nothing is shared unless you pick specific slides, and check-ins, journal and reflections can never be shared.")}</p>
      <button onClick={() => setSetup(true)} className="self-start text-sm text-muted underline">{tr("What Wrapped may use")}</button>
    </div>
  );
}

function Consent({ d, onDone }: { d: any; onDone: () => void }) {
  const [src, setSrc] = useState<Record<string, boolean>>(d.selected);
  return (
    <div className="flex flex-col gap-5 pb-8">
      <header className="pt-2"><p className="text-[13px] font-medium text-muted">{tr("EUNOIA Wrapped")}</p>
        <h1 className="mt-1 text-[30px] leading-tight">{tr("Your month, as a story.")}</h1>
        <p className="mt-2 text-ink-soft">{tr("At the start of each month, Wrapped turns what you recorded into a short story, just for you. Choose what it may use. It only ever shows real numbers, and never what you wrote.")}</p></header>
      <DarkCard><ul className="space-y-2">{Object.entries(d.sources).map(([k, v]: any) => (
        <li key={k}><label className="flex items-center justify-between gap-3 text-[15px]"><span>{v}</span><input type="checkbox" className="h-5 w-5" checked={!!src[k]} onChange={(e) => setSrc({ ...src, [k]: e.target.checked })} /></label></li>))}</ul></DarkCard>
      <div className="flex gap-3"><Button onClick={async () => { await put("/wrapped/preferences", { consent: true, sources: src }); onDone(); }}>{tr("Turn on Wrapped")}</Button>
        {d.enabled && <Button variant="ghost" onClick={async () => { await post("/wrapped/preferences/off", {}); onDone(); }}>{tr("Turn off")}</Button>}</div>
    </div>
  );
}

function MoodBars({ chart }: { chart: any[] }) {
  const max = Math.max(1, ...chart.map((c) => c.count));
  return (
    <div className="mt-6 flex h-40 items-end gap-3" role="img" aria-label={chart.map((c) => `${c.label}: ${c.count}`).join(", ")}>
      {chart.map((c) => (
        <div key={c.key} className="flex flex-1 flex-col items-center gap-1">
          <span className="text-sm text-ink">{c.count}</span>
          <div className="w-full rounded-t-md bg-sage/80" style={{ height: `${(c.count / max) * 100}%`, minHeight: 4 }} />
          <span className="text-[11px] text-ink-soft">{c.label}</span>
        </div>
      ))}
    </div>
  );
}

function Slide({ s }: { s: any }) {
  const light = s.visual === "ivory";
  return (
    <div className={cx("flex h-full flex-col", light && "paper-light bg-background")}>
      {!["chart", "ivory"].includes(s.visual) && <div className="h-[38%] shrink-0 overflow-hidden"><Scene kind={s.visual} /></div>}
      <div className="flex flex-1 flex-col justify-center px-7 pb-16">
        {s.eyebrow && <p className="rise text-[13px] font-medium text-muted">{s.eyebrow}</p>}
        <h2 className={cx("rise-2 mt-3 font-display leading-[1.08]", s.key === "music" ? "text-[40px] text-amber" : s.key === "quote" ? "text-[28px]" : "text-[44px]")}>{s.headline}</h2>
        {s.sub && <p className="rise-3 mt-4 text-[17px] leading-relaxed text-ink-soft">{s.sub}</p>}
        {s.chart && <MoodBars chart={s.chart} />}
        {s.list && <ul className="rise-3 mt-5 space-y-2.5">{s.list.map((x: string) => <li key={x} className="flex gap-3 text-[17px]"><span className="text-sage">✦</span>{x}</li>)}</ul>}
        {s.detail && <p className="rise-3 mt-5 text-[13px] text-muted">{s.detail.saved ? tr("{saved} songs saved", { saved: s.detail.saved }) : ""}{s.detail.recommended ? `${s.detail.saved ? " · " : ""}${s.detail.recommended} recommended` : ""}{s.detail.listening ? ` · ${s.detail.listening}` : ""}</p>}
      </div>
    </div>
  );
}

function Story({ w, onClose, onShare }: { w: any; onClose: () => void; onShare: () => void }) {
  const [i, setI] = useState(0);
  const touch = useRef<number | null>(null);
  const n = w.slides.length;
  const go = (d: number) => setI((x) => Math.max(0, Math.min(n - 1, x + d)));
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "ArrowRight") go(1); if (e.key === "ArrowLeft") go(-1); if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  });
  const last = i === n - 1;
  return (
    <div className="fixed inset-0 z-50 flex justify-center bg-black" role="dialog" aria-label={tr("Your EUNOIA Wrapped, {month_label}", { month_label: w.month_label })}>
      <div className="relative h-full w-full max-w-md overflow-hidden bg-ivory"
        onTouchStart={(e) => (touch.current = e.touches[0].clientX)}
        onTouchEnd={(e) => { if (touch.current === null) return; const dx = e.changedTouches[0].clientX - touch.current; if (Math.abs(dx) > 40) go(dx < 0 ? 1 : -1); touch.current = null; }}>
        <div className="absolute inset-x-0 top-0 z-10 flex gap-1 px-3 pt-[max(env(safe-area-inset-top),12px)]">
          {w.slides.map((_: any, k: number) => <div key={k} className="h-0.5 flex-1 rounded bg-white/25"><div className={cx("h-full rounded bg-white transition-all duration-500", k <= i ? "w-full" : "w-0")} /></div>)}
        </div>
        <button onClick={onClose} aria-label={tr("Close")} className="absolute end-3 top-[max(env(safe-area-inset-top),12px)] z-20 mt-3 rounded-full bg-black/30 px-3 py-1 text-sm text-white">✕</button>
        <div key={i} className="h-full fade-in"><Slide s={w.slides[i]} /></div>
        <button aria-label={tr("Previous")} onClick={() => go(-1)} className="absolute inset-y-0 start-0 w-1/4" />
        {!last && <button aria-label={tr("Next")} onClick={() => go(1)} className="absolute inset-y-0 end-0 w-3/4" />}
        {last && (
          <div className="absolute inset-x-0 bottom-0 z-10 flex flex-wrap justify-center gap-2 px-6 pb-[max(env(safe-area-inset-bottom),20px)]">
            <Button size="sm" onClick={() => setI(0)}>{tr("Replay")}</Button>
            <Button size="sm" variant="secondary" onClick={async () => { await post(`/wrapped/${w.month}/save`, {}); onClose(); }}>{tr("Save")}</Button>
            <Button size="sm" variant="secondary" onClick={onShare}>{tr("Share cards")}</Button>
          </div>
        )}
      </div>
    </div>
  );
}

function wrapText(ctx: CanvasRenderingContext2D, text: string, x: number, y: number, max: number, lh: number) {
  const words = text.split(" "); let line = ""; let yy = y;
  for (const w of words) { const t = line ? line + " " + w : w; if (ctx.measureText(t).width > max && line) { ctx.fillText(line, x, yy); line = w; yy += lh; } else line = t; }
  if (line) ctx.fillText(line, x, yy);
  return yy;
}

async function renderCard(c: any): Promise<Blob> {
  const cv = document.createElement("canvas"); cv.width = 1080; cv.height = 1350;
  const g = cv.getContext("2d")!;
  const grad = g.createLinearGradient(0, 0, 0, 1350); grad.addColorStop(0, "#263D34"); grad.addColorStop(1, "#192A21");
  g.fillStyle = grad; g.fillRect(0, 0, 1080, 1350);
  g.fillStyle = "#789B91"; g.beginPath(); g.moveTo(0, 1150); g.bezierCurveTo(300, 1060, 600, 1120, 1080, 1080); g.lineTo(1080, 1350); g.lineTo(0, 1350); g.fill();
  g.fillStyle = "#f6b26b"; g.beginPath(); g.arc(800, 1040, 90, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#F1EEE4"; g.font = "500 40px Georgia, serif"; g.fillText("E U N O I A", 90, 140);
  g.fillStyle = "#A9C5D5"; g.font = "28px -apple-system, Helvetica, Arial"; g.fillText((c.eyebrow || "").toUpperCase(), 90, 330);
  g.fillStyle = "#F1EEE4"; g.font = "88px Georgia, serif"; let y = wrapText(g, c.headline, 90, 450, 900, 100);
  g.font = "38px -apple-system, Helvetica, Arial"; g.fillStyle = "#C3CEC4";
  if (c.sub) y = wrapText(g, c.sub, 90, y + 90, 900, 54);
  if (c.list) for (const it of c.list) y = wrapText(g, "✦  " + it, 90, y + 70, 900, 54);
  g.fillStyle = "#B3C0B6"; g.font = "28px -apple-system, Helvetica, Arial"; g.fillText(`EUNOIA Wrapped · ${c.month_label}`, 90, 1290);
  return await new Promise((r) => cv.toBlob((b) => r(b!), "image/png"));
}

function Share({ w, onDone }: { w: any; onDone: (w: any) => void }) {
  const shareable = w.slides.filter((s: any) => s.shareable && s.key !== "intro");
  const [sel, setSel] = useState<string[]>(w.shared_slides ?? []);
  const [msg, setMsg] = useState<string | null>(null);
  async function go() {
    await put(`/wrapped/${w.month}/share`, { slides: sel });
    const files: File[] = [];
    for (const k of sel) {
      const c = await get(`/wrapped/${w.month}/card/${k}`);
      files.push(new File([await renderCard(c)], `eunoia-wrapped-${w.month}-${k}.png`, { type: "image/png" }));
    }
    if (navigator.canShare?.({ files })) { try { await navigator.share({ files, title: tr("My EUNOIA Wrapped") }); } catch { /* cancelled */ } }
    else for (const f of files) { const a = document.createElement("a"); a.href = URL.createObjectURL(f); a.download = f.name; a.click(); }
    setMsg(`${files.length} card${files.length === 1 ? "" : "s"} ready.`);
  }
  return (
    <div className="flex flex-col gap-4 pb-8">
      <button onClick={() => onDone({ ...w, shared_slides: sel })} className="self-start text-sm text-muted">{tr("← Back")}</button>
      <h1 className="text-3xl">{tr("Choose what to share")}</h1>
      <p className="text-sm text-muted">{tr("Nothing is selected until you choose. Your moods, check-in themes, journal and reflection stay private and aren't offered here.")}</p>
      <ul className="space-y-2">{shareable.map((s: any) => (
        <li key={s.key}><label className={cx("flex items-center gap-3 rounded-2xl border px-4 py-3", sel.includes(s.key) ? "border-sage bg-sage-soft" : "border-line bg-paper")}>
          <input type="checkbox" className="h-5 w-5" checked={sel.includes(s.key)} onChange={() => setSel(sel.includes(s.key) ? sel.filter((x) => x !== s.key) : [...sel, s.key])} />
          <span><span className="block text-[13px] font-medium text-muted">{s.eyebrow}</span><span className="font-display text-lg">{s.headline}</span></span></label></li>))}</ul>
      <Button disabled={!sel.length} onClick={go} className="self-start">{tr("Download / share")}{" "}{sel.length || ""}{" "}{tr("card")}{sel.length === 1 ? "" : "s"}</Button>
      {msg && <p className="text-sm text-sage">{msg}</p>}
    </div>
  );
}
