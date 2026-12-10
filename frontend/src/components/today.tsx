"use client";
import Link from "next/link";
import { useState } from "react";
import { post, put, del, get } from "@/lib/api";
import { ArtTile, ACTIVITY_SCENE, Scene } from "./Scene";
import { SafetyPanel } from "./SafetyPanel";
import { Button, cx } from "./ui";

export const FEELINGS = [
  { key: "great", label: "Great", emoji: "😊" },
  { key: "good", label: "Good", emoji: "🙂" },
  { key: "okay", label: "Okay", emoji: "😐" },
  { key: "not_great", label: "Low", emoji: "😔" },
  { key: "struggling", label: "Hard", emoji: "😣" },
];
const TAGS = ["tired", "anxious", "lonely", "unmotivated", "overwhelmed", "stressed", "energetic"];

export function DarkCard({ className, children, ...rest }: React.HTMLAttributes<HTMLElement>) {
  return <section className={cx("rounded-[1.4rem] bg-paper p-5", className)} {...rest}>{children}</section>;
}

export function MoodCard({ checkin, onDone }: { checkin: any; onDone: () => void }) {
  const [busy, setBusy] = useState<string | null>(null);
  const [res, setRes] = useState<any>(null);
  const [tags, setTags] = useState<string[]>(checkin?.feeling_tags ?? []);
  const current = res?.entry?.feeling ?? checkin?.feeling;
  async function pick(f: string, t = tags) {
    setBusy(f);
    try { setRes(await post("/mood/quick", { feeling: f, tags: t })); onDone(); } finally { setBusy(null); }
  }
  const response = res?.response ?? checkin?.response;
  return (
    <DarkCard aria-labelledby="mood-h">
      <p className="text-[12px] uppercase tracking-[0.14em] text-muted">Your daily check-in</p>
      <h2 id="mood-h" className="mt-1 font-sans text-[17px] font-medium text-ink">How are you feeling today?</h2>
      <div className="mt-4 grid grid-cols-5 gap-1" role="radiogroup" aria-label="How are you feeling today?">
        {FEELINGS.map((f) => (
          <button key={f.key} role="radio" aria-checked={current === f.key} disabled={!!busy} onClick={() => pick(f.key)}
            className={cx("flex flex-col items-center gap-1.5 rounded-2xl py-2 transition", current === f.key ? "bg-beige ring-1 ring-sage" : "hover:bg-beige/60")}>
            <span className={cx("text-[30px] leading-none transition-transform", busy === f.key && "scale-110")} aria-hidden="true">{f.emoji}</span>
            <span className="text-[13px] text-ink-soft">{f.label}</span>
          </button>
        ))}
      </div>
      {response && <p className="fade-in mt-4 text-[15px] leading-relaxed text-ink-soft">{response}</p>}
      {current && (
        <details className="mt-3 text-sm">
          <summary className="cursor-pointer text-muted">Anything shaping today? (optional)</summary>
          <div className="mt-3 flex flex-wrap gap-2">
            {TAGS.map((t) => (
              <button key={t} aria-pressed={tags.includes(t)} onClick={() => { const n = tags.includes(t) ? tags.filter((x) => x !== t) : [...tags, t]; setTags(n); pick(current, n); }}
                className={cx("rounded-full border px-3 py-1 text-[13px] capitalize", tags.includes(t) ? "border-sage bg-sage-soft text-ink" : "border-line text-ink-soft")}>{t}</button>
            ))}
          </div>
        </details>
      )}
      {(res?.offer_support || checkin?.offer_support) && (
        <div className="mt-4 rounded-2xl bg-beige px-4 py-3 text-sm text-ink-soft">
          Hard days are real. <Link href="/companion" className="underline">Talk it through</Link> or <Link href="/help" className="underline">find support now</Link>.
        </div>
      )}
      {res?.safety && <div className="mt-4"><SafetyPanel safety={res.safety} /></div>}
    </DarkCard>
  );
}

export function ThoughtCard({ thought: initial }: { thought: any }) {
  const [thought, setThought] = useState(initial);
  const [seen, setSeen] = useState<string[]>([initial.id]);
  const [fav, setFav] = useState<boolean>(initial.favourite);
  async function another() {
    const n = await get<any>(`/thoughts/another?exclude=${seen.join(",")}`);
    setThought(n); setFav(n.favourite); setSeen([...seen, n.id]);
  }
  async function toggle() {
    setFav(!fav);
    try { fav ? await del(`/thoughts/${thought.id}/favourite`) : await put(`/thoughts/${thought.id}/favourite`, {}); } catch { setFav(fav); }
  }
  async function share() {
    const text = `“${thought.text}” — ${thought.author ?? "EUNOIA"}`;
    try { if (navigator.share) await navigator.share({ text }); else await navigator.clipboard.writeText(text); } catch { /* cancelled */ }
  }
  return (
    <section className="rounded-[1.4rem] bg-cream p-5 text-forest" aria-label="Today's thought">
      <span className="inline-block rounded-full bg-[#dfe8d9] px-3 py-1 text-[12px] font-medium uppercase tracking-[0.12em] text-[#3d6b48]">A thought for today</span>
      <blockquote className="mt-3 font-display text-[22px] leading-snug">“{thought.text}”</blockquote>
      <div className="mt-3 flex items-center justify-between">
        <p className="text-[13px] text-moss">{thought.author ? `${thought.author}${thought.source ? ` · ${thought.source}` : ""}` : thought.source}</p>
        <div className="flex gap-1">
          <button onClick={another} aria-label="Show another thought" className="rounded-full p-2 hover:bg-[#e6e0d2]">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#3d6b48" strokeWidth="1.7" strokeLinecap="round"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 5v6h-6" /></svg>
          </button>
          <button onClick={toggle} aria-pressed={fav} aria-label={fav ? "Remove from favourites" : "Save to favourites"} className="rounded-full p-2 hover:bg-[#e6e0d2]">
            <svg width="18" height="18" viewBox="0 0 24 24" fill={fav ? "#3d6b48" : "none"} stroke="#3d6b48" strokeWidth="1.7"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></svg>
          </button>
          <button onClick={share} aria-label="Share" className="rounded-full p-2 hover:bg-[#e6e0d2]">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#3d6b48" strokeWidth="1.7" strokeLinecap="round"><path d="M12 15V4M8 8l4-4 4 4M5 14v5h14v-5" /></svg>
          </button>
        </div>
      </div>
    </section>
  );
}

export function ActivityCard({ suggestion }: { suggestion: any }) {
  const [s, setS] = useState(suggestion);
  const [state, setState] = useState<"idle" | "accepted" | "done" | "rated">("idle");
  const [seen, setSeen] = useState<string[]>([suggestion?.primary?.key].filter(Boolean));
  const a = s?.primary;
  if (!a) return null;
  async function fb(action: string, rating?: number) { await post(`/activities/${a.key}/feedback`, rating ? { action, rating } : { action }); }
  async function another() {
    await fb("skipped");
    const ex = [...seen];
    const n = await get<any>(`/activities/suggestion?exclude=${ex.join(",")}`);
    setSeen([...ex, n.primary?.key].filter(Boolean)); setS(n); setState("idle");
  }
  const mins = a.minutes >= 45 ? `${a.minutes - 15}–${a.minutes + 15} minutes` : `${a.minutes} minutes`;
  return (
    <DarkCard>
      <div className="flex items-center justify-between">
        <h2 className="font-sans text-[17px] font-medium">A little something for today</h2>
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#e9bb84" strokeWidth="1.6" aria-hidden="true"><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></svg>
      </div>
      <p className="mt-1 text-[13px] text-muted">One optional idea, based on your preferences and energy.</p>
      <div className="mt-4 aspect-[21/9] overflow-hidden rounded-2xl"><Scene kind={ACTIVITY_SCENE[a.category] ?? "hills"} /></div>
      <h3 className="mt-4 font-sans text-[18px] font-semibold">{a.title}</h3>
      <p className="mt-1.5 text-[15px] leading-relaxed text-ink-soft">{a.text}</p>
      <p className="mt-2 text-[13px] text-muted">{mins} · {a.effort === 1 ? "Gentle activity" : a.effort === 2 ? "Easy-going" : "A little effort"}</p>
      {state === "idle" && (
        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" variant="primary" onClick={async () => { await fb("accepted"); setState("accepted"); }}>I&apos;ll try this</Button>
          <Button size="sm" variant="ghost" onClick={another}>Show me another</Button>
          <Button size="sm" variant="ghost" onClick={() => fb("saved")}>Save</Button>
        </div>
      )}
      {state === "accepted" && <div className="mt-4 flex items-center gap-3 text-sm text-ink-soft">Lovely. <Button size="sm" variant="secondary" onClick={async () => { await fb("completed"); setState("done"); }}>I did it</Button></div>}
      {state === "done" && (
        <div className="mt-4 text-sm text-ink-soft">How was it?
          <div className="mt-2 flex gap-1">{[1, 2, 3, 4, 5].map((r) => <button key={r} aria-label={`${r} of 5`} onClick={async () => { await fb("completed", r); setState("rated"); }} className="rounded-full px-2 text-xl">{"★"}</button>)}</div>
        </div>
      )}
      {state === "rated" && <p className="mt-4 text-sm text-ink-soft">Thank you. That helps the next ideas fit you better.</p>}
    </DarkCard>
  );
}

export function SoundtrackCard({ data }: { data: any }) {
  return (
    <DarkCard>
      <div className="flex items-center justify-between">
        <div><p className="text-[12px] uppercase tracking-[0.14em] text-sage">Your soundtrack</p>
          <h2 className="mt-1 font-sans text-[17px] font-medium">{data.line}</h2></div>
      </div>
      <div className="mt-4 flex gap-3 overflow-x-auto no-scrollbar">
        {data.tracks.map((t: any) => (
          <a key={t.key} href={t.links.spotify} target="_blank" rel="noopener noreferrer" className="w-28 shrink-0">
            <ArtTile seed={t.key} artwork={t.artwork_url} className="w-28" />
            <p className="mt-2 truncate text-[13px] text-ink">{t.title}</p>
            <p className="truncate text-[12px] text-muted">{t.artist}</p>
          </a>
        ))}
      </div>
      <Link href="/soundtrack" className="mt-4 inline-flex text-sm font-medium text-sage">Explore your soundtrack →</Link>
    </DarkCard>
  );
}

export function ComfortCard({ data }: { data: any }) {
  const [done, setDone] = useState(false);
  return (
    <DarkCard>
      <p className="text-[12px] uppercase tracking-[0.14em] text-sage">A little comfort</p>
      <p className="mt-2 text-[15px] leading-relaxed text-ink-soft">{data.message}</p>
      <div className="mt-3 flex gap-3 text-sm">
        {!done ? <button onClick={async () => { await post(`/comfort/items/${data.item.id}/revisited`, {}); setDone(true); }} className="text-sage">I did this today</button>
          : <span className="text-muted">Noted. Glad you made time for it.</span>}
        <Link href="/comfort" className="text-muted">Open my list</Link>
      </div>
    </DarkCard>
  );
}

export function Banner({ href, eyebrow, text }: { href: string; eyebrow: string; text: string }) {
  return (
    <Link href={href} className="rise flex items-center justify-between rounded-[1.4rem] border border-sage/40 bg-sage-soft px-5 py-4">
      <span><span className="block text-[12px] uppercase tracking-[0.14em] text-sage">{eyebrow}</span><span className="mt-1 block font-display text-[18px] text-ink">{text}</span></span>
      <span aria-hidden="true" className="text-sage">→</span>
    </Link>
  );
}

export function ProgrammeCard({ p }: { p: any }) {
  const eyebrow = <span className="inline-block rounded-full bg-sage-soft px-3 py-1 text-[12px] font-medium uppercase tracking-[0.12em] text-sage">Your programme</span>;
  const shell = "rise rounded-[1.4rem] border border-sage/30 bg-paper p-5";
  if (!p || p.state === "none" || p.state === "finished")
    return (
      <section className={shell} aria-label="Your programme">
        {eyebrow}
        <h2 className="mt-3 font-display text-[26px] leading-tight">{p?.state === "finished" ? "You finished your programme." : "Let’s find a starting point."}</h2>
        <p className="mt-1.5 text-[15px] text-ink-soft">{p?.state === "finished" ? `${p.title}. Take a moment to notice how far you’ve come. When you’re ready, you can choose another.` : "A programme is a gentle, step-by-step journey: a few short sessions a week, at your own pace."}</p>
        <Link href="/programmes" className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full bg-cream px-5 text-[16px] font-medium text-forest">Explore programmes →</Link>
      </section>
    );
  const s = p.session;
  return (
    <section className={shell} aria-label="Your programme">
      <div className="flex items-center justify-between">{eyebrow}<span className="text-[13px] text-muted">Week {p.week} of {p.length_weeks}</span></div>
      <p className="mt-3 text-[14px] text-muted">{p.title}</p>
      {p.state === "done_today" ? (
        <>
          <h2 className="mt-1 font-display text-[26px] leading-tight">You’ve completed today’s session.</h2>
          <p className="mt-1.5 text-[15px] text-ink-soft">That’s enough for today. Rest is part of it too.{s ? ` Next time: ${s.title}.` : ""}</p>
          <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-beige"><div className="h-full rounded-full bg-sage" style={{ width: `${p.percent}%` }} /></div>
          <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm">
            <Link href="/programmes" className="text-sage">See your journey →</Link>
            {s && <Link href={`/programmes/session?id=${p.programme_id}&week=${s.week}&day=${s.day}`} className="text-muted">Start the next one early</Link>}
          </div>
        </>
      ) : p.state === "paused" ? (
        <>
          <h2 className="mt-1 font-display text-[26px] leading-tight">Your programme is paused.</h2>
          <p className="mt-1.5 text-[15px] text-ink-soft">Pick it up whenever you’re ready. Nothing is lost.</p>
          <Link href="/programmes" className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full bg-cream px-5 text-[16px] font-medium text-forest">Open my programme →</Link>
        </>
      ) : s ? (
        <>
          <h2 className="mt-1 font-display text-[26px] leading-tight">Today’s next step.</h2>
          <p className="mt-2 text-[15px] text-ink-soft"><span className="text-muted">Today’s session: </span>{s.title}</p>
          <p className="mt-1 text-[13px] text-muted">{s.minutes_label} · {s.type}{s.status === "in_progress" ? " · Started" : ""}</p>
          <Link href={`/programmes/session?id=${p.programme_id}&week=${s.week}&day=${s.day}`}
            className="mt-4 flex min-h-12 w-full items-center justify-center rounded-full bg-cream px-5 text-[16px] font-medium text-forest">{s.status === "in_progress" ? "Continue where you left off →" : "Continue programme →"}</Link>
        </>
      ) : (
        <>
          <h2 className="mt-1 font-display text-[26px] leading-tight">This week is done.</h2>
          <p className="mt-1.5 text-[15px] text-ink-soft">The next week opens soon. Until then, there’s nothing you need to do.</p>
          <Link href="/programmes" className="mt-4 inline-flex text-sm text-sage">See your journey →</Link>
        </>
      )}
    </section>
  );
}

export function MiniLink({ href, eyebrow, text }: { href: string; eyebrow: string; text: string }) {
  return (
    <Link href={href} className="flex min-h-14 items-center justify-between gap-3 border-t border-line px-1 py-3 first:border-t-0">
      <span className="min-w-0"><span className="block text-[11px] uppercase tracking-[0.14em] text-sage">{eyebrow}</span><span className="block truncate text-[15px] text-ink">{text}</span></span>
      <span aria-hidden="true" className="text-muted">→</span>
    </Link>
  );
}
