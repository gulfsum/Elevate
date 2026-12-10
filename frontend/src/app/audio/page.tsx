"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Loading, Notice, PageHeader, Select } from "@/components/ui";
import { useApi } from "@/lib/useApi";

/** Audio Companion: text first. "Listen" reads the script aloud with your device's own voices. */
export default function Audio() {
  return <AppShell><Suspense fallback={<Loading />}><AudioInner /></Suspense></AppShell>;
}

function AudioInner() {
  const list = useApi<any[]>("/audio");
  const play = useSearchParams().get("play");
  const [open, setOpen] = useState<string | null>(play);
  if (!list.data) return <Loading label="Loading" />;
  if (open) return <Player k={open} onBack={() => setOpen(null)} />;
  return (
    <div className="flex flex-col gap-4 pb-4">
      <PageHeader title="Audio companion" subtitle="Short guided moments. Read them, or listen with your device's voice." />
      <ul className="flex flex-col gap-2">{list.data.map((a) => (
        <li key={a.key}><button onClick={() => setOpen(a.key)} className="flex min-h-16 w-full items-center justify-between gap-3 rounded-[1.25rem] bg-surface px-5 py-3 text-left hover:bg-beige">
          <span><span className="block text-[17px] text-ink">{a.title}</span><span className="block text-[14px] text-ink-soft">{a.purpose}</span></span>
          <span className="shrink-0 text-[14px] text-muted">{a.minutes} min</span></button></li>))}</ul>
      <p className="px-1 text-[13px] text-muted">Recorded voices will be added once scripts have been clinically reviewed. Until then, every script is here as text, and your device can read it aloud.</p>
    </div>
  );
}

function Player({ k, onBack }: { k: string; onBack: () => void }) {
  const s = useApi<any>(`/audio/${k}`);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voice, setVoice] = useState("");
  const [rate, setRate] = useState(0.9);
  const [at, setAt] = useState(-1);
  const stopRef = useRef(false);
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  useEffect(() => {
    if (!supported) return;
    const load = () => setVoices(window.speechSynthesis.getVoices());
    load(); window.speechSynthesis.addEventListener?.("voiceschanged", load);
    return () => { window.speechSynthesis.removeEventListener?.("voiceschanged", load); window.speechSynthesis.cancel(); };
  }, [supported]);
  if (!s.data) return <Loading />;
  const a = s.data;
  async function listen() {
    stopRef.current = false;
    for (let n = 0; n < a.segments.length; n++) {
      if (stopRef.current) break;
      setAt(n);
      await new Promise<void>((done) => {
        const u = new SpeechSynthesisUtterance(a.segments[n].text);
        const v = voices.find((x) => x.name === voice); if (v) u.voice = v;
        u.rate = rate; u.onend = () => done(); u.onerror = () => done();
        window.speechSynthesis.speak(u);
      });
      if (stopRef.current) break;
      await new Promise((r) => setTimeout(r, a.segments[n].pause * 1000));
    }
    setAt(-1);
  }
  function stop() { stopRef.current = true; window.speechSynthesis.cancel(); setAt(-1); }
  return (
    <div className="flex flex-col gap-4 pb-4">
      <button onClick={() => { stop(); onBack(); }} className="inline-flex min-h-11 items-center gap-1 self-start text-[15px] text-sage"><span aria-hidden="true">‹</span> Audio companion</button>
      <PageHeader title={a.title} subtitle={`${a.purpose} About ${a.minutes} ${a.minutes === 1 ? "minute" : "minutes"}.`} />
      <div className="flex flex-wrap gap-2"><Badge tone="amber">{a.review}</Badge></div>
      {supported ? (
        <div className="flex flex-col gap-3 rounded-[1.25rem] bg-surface p-4">
          {at < 0 ? <Button full onClick={listen}>Listen</Button> : <Button full variant="secondary" onClick={stop}>Stop</Button>}
          <div className="grid grid-cols-2 gap-3">
            <label className="text-[14px] text-ink-soft">Voice
              <Select value={voice} onChange={(e) => setVoice(e.target.value)} className="mt-1">
                <option value="">Device default</option>
                {voices.map((v) => <option key={v.name} value={v.name}>{v.name} ({v.lang})</option>)}
              </Select></label>
            <label className="text-[14px] text-ink-soft">Speed
              <Select value={String(rate)} onChange={(e) => setRate(Number(e.target.value))} className="mt-1">
                <option value="0.8">Slower</option><option value="0.9">Gentle</option><option value="1">Normal</option></Select></label>
          </div>
        </div>
      ) : <Notice>Your device can&apos;t read aloud here, but you can follow the words below at your own pace.</Notice>}
      <ol className="flex flex-col gap-4 rounded-[1.25rem] bg-reflection p-5" aria-label="Script">
        {a.segments.map((g: any, n: number) => (
          <li key={n} aria-current={at === n ? "step" : undefined} className={at === n ? "text-[18px] leading-relaxed text-ink" : "text-[18px] leading-relaxed text-ink-soft"}>
            {g.text}{g.pause >= 8 && <span className="block text-[13px] text-muted">Take your time here.</span>}</li>))}
      </ol>
      <p className="px-1 text-[13px] text-muted">If you&apos;re not safe, stop and use Need a moment, or call your local emergency number.</p>
    </div>
  );
}
