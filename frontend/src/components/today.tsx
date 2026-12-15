"use client";
import { t as tr, quote } from "@/lib/i18n";
import { track } from "@/lib/analytics";
import Link from "next/link";
import { useState } from "react";
import { post, put, del, get } from "@/lib/api";
import { ArtTile, ACTIVITY_SCENE, Scene } from "./Scene";
import { SafetyPanel } from "./SafetyPanel";
import { Button, ButtonLink, ProgressBar, TextLink, cx } from "./ui";

export const FEELINGS = [
  { key: "great", label: "Great", emoji: "😊" },
  { key: "good", label: "Good", emoji: "🙂" },
  { key: "okay", label: "Okay", emoji: "😐" },
  { key: "not_great", label: "Low", emoji: "😔" },
  { key: "struggling", label: "Hard", emoji: "😣" },
];
const TAGS = ["tired", "anxious", "lonely", "unmotivated", "overwhelmed", "stressed", "energetic"];

/** Plain surface card (name kept for pages that already use it). */
export function DarkCard({ className, children, ...rest }: React.HTMLAttributes<HTMLElement>) {
  return <section className={cx("rounded-[1.25rem] bg-surface p-5", className)} {...rest}>{children}</section>;
}

const FOLLOW_UP = new Set(["okay", "not_great", "struggling"]);

/** One-tap check-in. Once done today it folds to a single line, so returning users aren't asked again. */
export function MoodCard({ checkin, onDone, ask }: { checkin: any; onDone: () => void; ask?: boolean }) {
  const [busy, setBusy] = useState<string | null>(null);
  const [res, setRes] = useState<any>(null);
  const [tags, setTags] = useState<string[]>(checkin?.feeling_tags ?? []);
  const [changing, setChanging] = useState(!!ask);   // opened from the check-in reminder: ready to tap
  const current = res?.entry?.feeling ?? checkin?.feeling;
  async function pick(f: string, t = tags) {
    setBusy(f);
    try { setRes(await post("/mood/quick", { feeling: f, tags: t })); track("checkin_done"); setChanging(false); onDone(); } finally { setBusy(null); }
  }
  const response = res?.response ?? checkin?.response;
  const chosen = FEELINGS.find((f) => f.key === current);
  const folded = chosen && !res && !changing;
  if (folded)
    return (
      <section aria-label={tr("Your daily check-in")} className="flex min-h-14 items-center justify-between gap-3 rounded-[1.25rem] bg-surface px-5 py-2">
        <p className="text-[15px] text-ink-soft"><span aria-hidden="true" className="me-2 text-[20px] align-middle">{chosen.emoji}</span>{tr("Today you're feeling")}{" "}<span className="font-medium text-ink">{tr(chosen.label).toLowerCase()}</span>.</p>
        <button onClick={() => setChanging(true)} className="min-h-11 shrink-0 px-1 text-[15px] font-medium text-sage">{tr("Change")}</button>
      </section>
    );
  return (
    <section aria-labelledby="mood-h" className="rounded-[1.25rem] bg-surface px-4 pb-4 pt-4">
      <h2 id="mood-h" className="px-1 font-sans text-[17px] font-semibold text-ink">{tr("How are you feeling today?")}</h2>
      <div className="mt-3 grid grid-cols-5 gap-1.5" role="radiogroup" aria-label={tr("How are you feeling today?")}>
        {FEELINGS.map((f) => (
          <button key={f.key} role="radio" aria-checked={current === f.key} disabled={!!busy} onClick={() => pick(f.key)}
            className={cx("flex min-h-[68px] flex-col items-center justify-center gap-1 rounded-2xl border-2 transition-colors",
              current === f.key ? "border-primary bg-selected" : "border-transparent hover:bg-beige")}>
            <span className="text-[28px] leading-none" aria-hidden="true">{f.emoji}</span>
            <span className={cx("text-[13px]", current === f.key ? "font-semibold text-ink" : "text-ink-soft")}>{tr(f.label)}</span>
          </button>
        ))}
      </div>
      {response && <p className="fade-in mt-3 px-1 text-[15px] leading-relaxed text-ink-soft" role="status">{response}</p>}
      {res && current && FOLLOW_UP.has(current) && (
        <div className="mt-3 px-1">
          <p className="text-[14px] text-muted">{tr("Anything shaping today? Optional.")}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {TAGS.map((t) => (
              <button key={t} aria-pressed={tags.includes(t)} onClick={() => { const n = tags.includes(t) ? tags.filter((x) => x !== t) : [...tags, t]; setTags(n); pick(current, n); }}
                className={cx("min-h-10 rounded-full border px-3.5 text-[14px] capitalize", tags.includes(t) ? "border-primary bg-selected text-ink" : "border-border-strong/60 text-ink-soft")}>
                {tags.includes(t) && <span aria-hidden="true">✓ </span>}{tr(t)}</button>
            ))}
          </div>
        </div>
      )}
      {(res?.offer_support || checkin?.offer_support) && (
        <p className="mt-3 rounded-2xl bg-beige px-4 py-3 text-[15px] text-ink-soft">{tr("Hard days are real.")}{" "}<Link href="/companion" className="font-medium text-sage underline underline-offset-2">{tr("Talk it through")}</Link>{" "}{tr("or")}{" "}<Link href="/help" className="font-medium text-sage underline underline-offset-2">{tr("find support now")}</Link>.
        </p>
      )}
      {res?.safety && <div className="mt-4"><SafetyPanel safety={res.safety} /></div>}
    </section>
  );
}

const Icon = ({ d, fill }: { d: string; fill?: boolean }) => (
  <svg width="20" height="20" viewBox="0 0 24 24" fill={fill ? "currentColor" : "none"} stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
);
const HEART = "M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z";
const SHARE = "M12 15V4M8 8l4-4 4 4M5 14v5h14v-5";

/** The daily thought: one quote, save or share. */
export function ThoughtCard({ thought, compact }: { thought: any; compact?: boolean }) {
  const [fav, setFav] = useState<boolean>(thought.favourite);
  const [shared, setShared] = useState(false);
  async function toggle() {
    setFav(!fav);
    try { fav ? await del(`/thoughts/${thought.id}/favourite`) : await put(`/thoughts/${thought.id}/favourite`, {}); } catch { setFav(fav); }
  }
  async function share() {
    const text = `${quote(thought.text)} — ${thought.author ?? "EUNOIA"}`;
    try { if (navigator.share) await navigator.share({ text }); else { await navigator.clipboard.writeText(text); setShared(true); setTimeout(() => setShared(false), 2500); } } catch { /* cancelled */ }
  }
  return (
    <section className="rounded-[1.25rem] bg-reflection px-5 pb-3 pt-4" aria-label={tr("A thought for today")}>
      <p className="text-[13px] font-medium text-ink-soft">{tr("A thought for today")}</p>
      <blockquote className={cx("mt-2 font-display leading-snug text-ink", compact ? "text-[19px]" : "text-[21px]")}>{quote(thought.text)}</blockquote>
      <div className="mt-1 flex items-center justify-between gap-2">
        <p className="text-[13px] text-muted">{thought.author ? `${thought.author}${thought.source ? ` · ${thought.source}` : ""}` : thought.source}</p>
        <div className="flex shrink-0 text-sage">
          <button onClick={toggle} aria-pressed={fav} aria-label={fav ? tr("Saved. Remove from saved thoughts") : tr("Save this thought")} className="grid h-11 w-11 place-items-center rounded-full hover:bg-reflection-strong/40"><Icon d={HEART} fill={fav} /></button>
          <button onClick={share} aria-label={tr("Share this thought")} className="grid h-11 w-11 place-items-center rounded-full hover:bg-reflection-strong/40"><Icon d={SHARE} /></button>
        </div>
      </div>
      {shared && <p role="status" className="pb-1 text-[13px] text-ink-soft">{tr("Copied, ready to paste.")}</p>}
    </section>
  );
}

/** One optional idea for today. Three quiet actions, none of them a big primary button. */
export function ActivityCard({ suggestion }: { suggestion: any }) {
  const [s, setS] = useState(suggestion);
  const [state, setState] = useState<"idle" | "accepted" | "done" | "rated" | "saved">("idle");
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
  const mins = a.minutes >= 45 ? tr("{a}–{b} min", { a: a.minutes - 15, b: a.minutes + 15 }) : tr("{n} min", { n: a.minutes });
  return (
    <section className="rounded-[1.25rem] bg-surface p-4" aria-labelledby="idea-h">
      <h2 id="idea-h" className="px-1 font-sans text-[13px] font-medium text-ink-soft">{tr("An idea for today")}</h2>
      <div className="mt-2 flex gap-4 px-1">
        <div className="h-[72px] w-[72px] shrink-0 overflow-hidden rounded-2xl"><Scene kind={ACTIVITY_SCENE[a.category] ?? "hills"} /></div>
        <div className="min-w-0">
          <h3 className="font-sans text-[17px] font-semibold text-ink">{a.title}</h3>
          <p className="mt-0.5 text-[15px] leading-snug text-ink-soft">{a.text}</p>
          <p className="mt-1 text-[13px] text-muted">{mins} · {a.effort === 1 ? tr("Gentle") : a.effort === 2 ? tr("Easy-going") : tr("A little effort")}</p>
        </div>
      </div>
      {state === "idle" && (
        <div className="mt-3 flex flex-wrap items-center gap-x-0.5 gap-y-1 [&>button]:px-3.5">
          <Button size="sm" variant="secondary" onClick={async () => { await fb("accepted"); setState("accepted"); }}>{tr("Try this")}</Button>
          <Button size="sm" variant="ghost" onClick={async () => { await fb("saved"); setState("saved"); }}>{tr("Save for later")}</Button>
          <Button size="sm" variant="ghost" onClick={another} aria-label={tr("Show me another idea")}>{tr("Another idea")}</Button>
        </div>
      )}
      {state === "saved" && <p role="status" className="mt-3 px-1 text-[15px] text-ink-soft">{tr("Saved for later. You'll find it in")}{" "}<Link href="/comfort" className="font-medium text-sage underline underline-offset-2">{tr("My Comfort List")}</Link>.</p>}
      {state === "accepted" && <div role="status" className="mt-3 flex flex-wrap items-center gap-3 px-1 text-[15px] text-ink-soft">{tr("Enjoy it. No rush.")}{" "}<Button size="sm" variant="secondary" onClick={async () => { await fb("completed"); setState("done"); }}>{tr("I did it")}</Button></div>}
      {state === "done" && (
        <div className="mt-3 px-1 text-[15px] text-ink-soft">{tr("How was it?")}<div className="mt-1 flex gap-1" role="group" aria-label={tr("Rate it from 1 to 5")}>{[1, 2, 3, 4, 5].map((r) => <button key={r} aria-label={tr("{r} of 5", { r })} onClick={async () => { await fb("completed", r); setState("rated"); }} className="grid h-11 w-11 place-items-center rounded-full text-xl text-sage hover:bg-beige">★</button>)}</div>
        </div>
      )}
      {state === "rated" && <p role="status" className="mt-3 px-1 text-[15px] text-ink-soft">{tr("Thank you. That helps the next ideas fit you better.")}</p>}
    </section>
  );
}

export function SoundtrackCard({ data }: { data: any }) {
  return (
    <DarkCard>
      <div className="flex items-center justify-between">
        <div><p className="text-[13px] font-medium text-ink-soft">{tr("Your soundtrack")}</p>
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
      <Link href="/soundtrack" className="mt-4 inline-flex text-sm font-medium text-sage">{tr("Explore your soundtrack →")}</Link>
    </DarkCard>
  );
}

export function ComfortCard({ data }: { data: any }) {
  const [done, setDone] = useState(false);
  return (
    <DarkCard>
      <p className="text-[13px] font-medium text-ink-soft">{tr("A little comfort")}</p>
      <p className="mt-2 text-[15px] leading-relaxed text-ink-soft">{data.message}</p>
      <div className="mt-2 flex gap-4">
        {!done ? <TextLink onClick={async () => { await post(`/comfort/items/${data.item.id}/revisited`, {}); setDone(true); }}>{tr("I did this today")}</TextLink>
          : <span className="inline-flex min-h-11 items-center text-[15px] text-muted">{tr("Noted. Glad you made time for it.")}</span>}
        <TextLink href="/comfort" tone="muted">{tr("Open my list")}</TextLink>
      </div>
    </DarkCard>
  );
}

export const sessionHref = (id: string, s: any) => `/programmes/session?id=${id}&week=${s.week}&day=${s.day}`;

/** Home's most important card: the single next step in the person's programme. One button, always. */
export function ProgrammeCard({ p }: { p: any }) {
  const shell = "rounded-[1.25rem] bg-programme p-5";
  if (!p || p.state === "none" || p.state === "finished") {
    const finished = p?.state === "finished";
    return (
      <section className={shell} aria-labelledby="next-h">
        <p className="text-[13px] font-medium text-ink-soft">{tr("Your programme")}</p>
        <h2 id="next-h" className="mt-1 font-display text-[24px] leading-tight text-ink">{finished ? tr("You finished your programme.") : tr("Let’s find a starting point.")}</h2>
        <p className="mt-1.5 text-[15px] leading-relaxed text-ink-soft">{finished ? tr("Take a moment to notice how far you’ve come. When you’re ready, you can choose another.") : tr("A programme is a gentle path of short sessions, a few times a week, at your own pace.")}</p>
        <ButtonLink href="/programmes" full className="mt-4">{tr("Explore programmes")}</ButtonLink>
      </section>
    );
  }
  const s = p.session;
  const head = (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <p className="text-[13px] font-semibold text-ink-soft">{tr("Your programme")}</p>
        <p className="shrink-0 text-[13px] text-ink-soft">{tr("Week {week} of {length_weeks}", { week: p.week, length_weeks: p.length_weeks })}</p>
      </div>
      <p className="truncate text-[14px] text-ink-soft">{p.title}</p>
    </div>
  );
  if (p.state === "next" && s)
    return (
      <section className={shell} aria-labelledby="next-h">
        {head}
        <p className="mt-3 text-[13px] font-medium uppercase tracking-[0.08em] text-ink-soft">{s.status === "in_progress" ? tr("Partway through") : tr("Today’s session")}</p>
        <h2 id="next-h" className="mt-0.5 font-display text-[24px] leading-tight text-ink">{s.title}</h2>
        <p className="mt-1 text-[14px] text-ink-soft">{s.minutes_label} · {tr(s.type)}</p>
        {p.adaptive?.message && ["offer_short", "welcome_back", "suggest_pause"].includes(p.adaptive.action) && (
          <p className="mt-3 rounded-xl bg-surface/70 px-3 py-2 text-[14px] leading-relaxed text-ink-soft">{p.adaptive.action === "suggest_pause" ? <>{p.adaptive.message} <Link href="/help" className="underline">{tr("Find support")}</Link></> : p.adaptive.message}</p>)}
        <ButtonLink href={sessionHref(p.programme_id, s) + (p.adaptive?.variant === "short" && s.type === "Core session" ? "&variant=short" : "")} full className="mt-4">{s.status === "in_progress" ? tr("Continue session") : p.adaptive?.variant === "short" && s.type === "Core session" ? tr("Start the shorter version") : tr("Continue")}</ButtonLink>
      </section>
    );
  const copy: Record<string, [string, string]> = {
    done_today: [tr("Today’s session is complete."), tr("That’s enough for today. Rest is part of it too.") + (s ? " " + tr("Next time: {title}.", { title: s.title }) : "")],
    paused: [tr("Your programme is paused."), tr("Pick it up whenever you’re ready. Nothing is lost.")],
    week_done: [tr("This week is complete."), tr("The next week opens soon. Until then, there’s nothing you need to do.")],
    upgrade: [tr("You’ve finished week 1."), tr("The rest of this pathway is part of Premium. Everything you’ve done is kept.")],
  };
  const [title, body] = copy[p.state] ?? copy.week_done;
  return (
    <section className={shell} aria-labelledby="next-h">
      {head}
      <h2 id="next-h" className="mt-3 font-display text-[24px] leading-tight text-ink">{title}</h2>
      <p className="mt-1.5 text-[15px] leading-relaxed text-ink-soft">{body}</p>
      {p.state === "done_today" && <ProgressBar className="mt-3 bg-ink/10" value={p.completed_sessions} max={p.total_sessions} label={tr("Programme completed")} />}
      <ButtonLink href="/programmes" variant="secondary" full className="mt-4">{p.state === "paused" ? tr("Open your programme") : tr("View your programme")}</ButtonLink>
    </section>
  );
}

/** Small secondary entry point. Shown only when relevant. */
export function MiniLink({ href, eyebrow, text }: { href: string; eyebrow: string; text: string }) {
  return (
    <Link href={href} className="flex min-h-14 items-center justify-between gap-3 border-t border-line px-4 py-3 first:border-t-0 hover:bg-beige">
      <span className="min-w-0"><span className="block text-[13px] text-muted">{eyebrow}</span><span className="block truncate text-[15px] text-ink">{text}</span></span>
      <span aria-hidden="true" className="rtl-flip text-muted">›</span>
    </Link>
  );
}

export function Banner({ href, eyebrow, text }: { href: string; eyebrow: string; text: string }) {
  return <section className="overflow-hidden rounded-[1.25rem] bg-surface"><MiniLink href={href} eyebrow={eyebrow} text={text} /></section>;
}
