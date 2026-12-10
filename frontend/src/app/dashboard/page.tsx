"use client";
import { AppShell } from "@/components/AppShell";
import { ActivityCard, ComfortCard, MiniLink, MoodCard, ProgrammeCard, ThoughtCard } from "@/components/today";
import { Loading } from "@/components/ui";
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

function HomeInner() {
  const t = useApi<any>("/today");
  if (t.loading && !t.data) return <Loading />;
  const d = t.data;
  if (!d) return <p className="text-muted">We couldn&apos;t load today. Please try again.</p>;
  const j = d.journey;
  const extras = [
    d.wrapped && { href: "/wrapped", eyebrow: "EUNOIA Wrapped", text: d.wrapped.message },
    d.letter && { href: "/letters", eyebrow: "A letter to myself", text: d.letter.message },
    d.soundtrack && { href: "/soundtrack", eyebrow: "Your soundtrack", text: d.soundtrack.tracks?.length ? `${d.soundtrack.tracks.map((x: any) => x.title).slice(0, 2).join(", ")} and more` : d.soundtrack.line },
  ].filter(Boolean) as { href: string; eyebrow: string; text: string }[];
  return (
    <div className="flex flex-col gap-4 pb-4">
      <header className="rise pt-2">
        <h1 className="text-[36px] leading-tight">{greeting()}{d.name ? `, ${d.name}` : ""}.</h1>
        <p className="mt-1 text-[17px] text-muted">{line()}</p>
      </header>

      {j.new_today && j.day > 1 && j.day <= 7 && (
        <p className="rounded-2xl bg-beige px-4 py-3 text-sm text-ink-soft">New today: {j.new_today.title}.</p>
      )}
      <MoodCard checkin={d.checkin} onDone={() => t.reload()} />
      <ProgrammeCard p={d.programme} />
      {d.thought && <ThoughtCard thought={d.thought} />}
      {d.activity && <ActivityCard suggestion={d.activity} />}
      {d.comfort && <ComfortCard data={d.comfort} />}
      {extras.length > 0 && (
        <section aria-label="Also for you" className="rounded-[1.4rem] bg-paper/60 px-4 py-2">
          {extras.map((x) => <MiniLink key={x.href} {...x} />)}
        </section>
      )}
      {j.next && <p className="px-1 text-center text-[13px] text-muted">Coming {j.next.day === j.day + 1 ? "tomorrow" : `on day ${j.next.day}`}: {j.next.title.toLowerCase()}.</p>}
    </div>
  );
}
