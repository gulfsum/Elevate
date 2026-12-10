"use client";
import { AppShell } from "@/components/AppShell";
import { ActivityCard, MiniLink, MoodCard, ProgrammeCard, ThoughtCard } from "@/components/today";
import { ErrorState, Loading } from "@/components/ui";
import { useApi } from "@/lib/useApi";

function greeting() {
  const h = new Date().getHours();
  return h < 5 ? "Welcome back" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}
// A different gentle line each day, so it doesn't feel repetitive.
const LINES = ["Take today one step at a time.", "You don’t have to figure everything out today.", "Small steps still count.",
  "Be gentle with yourself today.", "However today goes, you’re allowed to go slowly.", "One thing at a time is enough."];
const line = () => LINES[Math.floor(Date.now() / 86_400_000) % LINES.length];

export default function Home() {
  return <AppShell><HomeInner /></AppShell>;
}

/* Home answers one question: what should I do today?
   Above the fold: a short greeting, the check-in and the single next programme step.
   Below: one idea, one thought, and at most three small "for you" links that appear only when relevant. */
function HomeInner() {
  const t = useApi<any>("/today");
  if (t.loading && !t.data) return <Loading label="Loading today" />;
  const d = t.data;
  if (!d) return <ErrorState message="We couldn't load today." onRetry={t.reload} />;
  const j = d.journey;
  const forYou = [
    j?.new_today && j.day > 1 && j.day <= 7 && { href: j.new_today.href ?? "/more", eyebrow: "New today", text: j.new_today.title },
    d.wrapped && { href: "/wrapped", eyebrow: "EUNOIA Wrapped", text: d.wrapped.message },
    d.letter && { href: "/letters", eyebrow: "A letter to myself", text: d.letter.message },
    d.comfort && { href: "/comfort", eyebrow: "A little comfort", text: d.comfort.item?.title ? `Revisit “${d.comfort.item.title}”` : d.comfort.message },
    d.soundtrack && { href: "/soundtrack", eyebrow: "Your soundtrack", text: d.soundtrack.line ?? "Music for today" },
  ].filter(Boolean).slice(0, 3) as { href: string; eyebrow: string; text: string }[];
  return (
    <div className="flex flex-col gap-3 pb-4">
      <header className="px-1 pb-1">
        <h1 className="text-[26px] leading-tight text-ink">{greeting()}{d.name ? `, ${d.name}` : ""}.</h1>
        <p className="mt-0.5 text-[15px] text-ink-soft">{line()}</p>
      </header>
      <MoodCard checkin={d.checkin} onDone={() => t.reload()} />
      <ProgrammeCard p={d.programme} />
      {d.activity && <ActivityCard suggestion={d.activity} />}
      {d.thought && <ThoughtCard thought={d.thought} />}
      {forYou.length > 0 && (
        <section aria-labelledby="foryou-h" className="mt-1">
          <h2 id="foryou-h" className="font-sans mb-1.5 px-1 text-[13px] font-medium text-ink-soft">For you</h2>
          <div className="overflow-hidden rounded-[1.25rem] bg-surface">{forYou.map((x) => <MiniLink key={x.href} {...x} />)}</div>
        </section>
      )}
    </div>
  );
}
