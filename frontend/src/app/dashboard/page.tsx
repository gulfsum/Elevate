"use client";
import Link from "next/link";
import { useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { ActivityCard, MiniLink, MoodCard, ProgrammeCard, ThoughtCard } from "@/components/today";
import { ErrorState, Loading } from "@/components/ui";
import { fmtTime, t as tr } from "@/lib/i18n";
import { useApi } from "@/lib/useApi";
import { syncThoughtWidget } from "@/lib/widget";
import { HELP_WITH, homeLine } from "@/lib/personal";

function greeting() {
  const h = new Date().getHours();
  return h < 5 ? tr("Welcome back") : h < 12 ? tr("Good morning") : h < 18 ? tr("Good afternoon") : tr("Good evening");
}
export default function Home() {
  return <AppShell><HomeInner /></AppShell>;
}

/* Home answers one question: what should I do today?
   Above the fold: a short greeting that follows today's feeling, the check-in and the single next programme step.
   On hard days a gentle "take a moment" card comes first. In the first days, a small card shows what the first run
   set up (focus, time, reminder), so the personalisation is visible and easy to change.
   Below: one idea, one thought, and at most three small "for you" links that appear only when relevant. */
function HomeInner() {
  const t = useApi<any>("/today");
  const q = useSearchParams();
  const askCheckin = q.get("checkin") === "1";   // opened from the evening reminder
  useEffect(() => { syncThoughtWidget(t.data?.thought); }, [t.data?.thought]);
  if (t.loading && !t.data) return <Loading label={tr("Loading today")} />;
  const d = t.data;
  if (!d) return <ErrorState message={tr("We couldn't load today.")} onRetry={t.reload} />;
  const j = d.journey;
  const feeling = d.checkin?.feeling as string | undefined;
  const hard = feeling === "struggling" || feeling === "not_great";
  const forYou = [
    j?.new_today && j.day > 1 && j.day <= 7 && { href: j.new_today.href ?? "/more", eyebrow: tr("New today"), text: j.new_today.title },
    d.wrapped && { href: "/wrapped", eyebrow: tr("EUNOIA Wrapped"), text: d.wrapped.message },
    d.letter && { href: "/letters", eyebrow: tr("A letter to myself"), text: d.letter.message },
    d.comfort && { href: "/comfort", eyebrow: tr("A little comfort"), text: d.comfort.item?.title ? tr("Revisit “{title}”", { title: d.comfort.item.title }) : d.comfort.message },
    d.soundtrack && { href: "/soundtrack", eyebrow: tr("Your soundtrack"), text: d.soundtrack.line ?? tr("Music for today") },
  ].filter(Boolean).slice(0, 3) as { href: string; eyebrow: string; text: string }[];
  return (
    <div className="flex flex-col gap-3 pb-4">
      <header className="px-1 pb-1">
        <h1 className="text-[26px] leading-tight text-ink">{d.name ? tr("{greeting}, {name}.", { greeting: greeting(), name: d.name }) : `${greeting()}.`}</h1>
        <p className="mt-0.5 text-[15px] text-ink-soft" data-testid="home-line">{homeLine(feeling)}</p>
      </header>
      <MoodCard checkin={d.checkin} onDone={() => t.reload()} ask={askCheckin} />
      {hard && <GentleCard struggling={feeling === "struggling"} />}
      <ProgrammeCard p={d.programme} />
      {d.personal && j?.day <= 3 && <StartingPoint personal={d.personal} />}
      {d.activity && <ActivityCard suggestion={d.activity} />}
      {d.thought && <ThoughtCard thought={d.thought} />}
      {forYou.length > 0 && (
        <section aria-labelledby="foryou-h" className="mt-1">
          <h2 id="foryou-h" className="font-sans mb-1.5 px-1 text-[13px] font-medium text-ink-soft">{tr("For you")}</h2>
          <div className="overflow-hidden rounded-[1.25rem] bg-surface">{forYou.map((x) => <MiniLink key={x.href} {...x} />)}</div>
        </section>
      )}
    </div>
  );
}

/** On a hard day: a calm first option, before anything that asks effort. */
function GentleCard({ struggling }: { struggling: boolean }) {
  return (
    <section className="rounded-[1.25rem] bg-reflection p-5" aria-labelledby="gentle-h" data-testid="gentle-card">
      <h2 id="gentle-h" className="font-display text-[21px] leading-tight text-ink">{struggling ? tr("Take a moment first") : tr("Start small today")}</h2>
      <p className="mt-1 text-[15px] leading-relaxed text-ink-soft">{struggling ? tr("A short guided pause, at your pace. Urgent help is always one tap away.") : tr("Your session has a shorter version today, about 5 minutes. Or simply take a breath with us.")}</p>
      <div className="mt-3 flex flex-wrap gap-x-4">
        <Link href="/moment" className="inline-flex min-h-11 items-center text-[15px] font-medium text-sage underline-offset-4 hover:underline">{tr("I need a moment")}</Link>
        <Link href="/companion" className="inline-flex min-h-11 items-center text-[15px] font-medium text-sage underline-offset-4 hover:underline">{tr("Talk it through")}</Link>
      </div>
    </section>
  );
}

/** What the first run set up, visible and changeable during the first days. */
function StartingPoint({ personal }: { personal: any }) {
  const areas = HELP_WITH.filter((h) => h.goals.some((g) => (personal.focus_areas ?? []).includes(g))).map((h) => tr(h.label).toLowerCase());
  const bits = [
    areas.length ? tr("Focusing on {list}", { list: areas.join(tr(", ")) }) : null,
    personal.daily_minutes ? tr("about {n} minutes a day", { n: personal.daily_minutes }) : null,
    personal.checkin_time ? tr("check-in reminder at {time}", { time: fmtTime(personal.checkin_time) }) : null,
  ].filter(Boolean);
  if (!bits.length) return null;
  return (
    <section className="flex items-start justify-between gap-3 rounded-[1.25rem] bg-surface px-5 py-4" aria-label={tr("Set up for you")} data-testid="starting-point">
      <p className="text-[14px] leading-relaxed text-ink-soft"><span className="block text-[13px] font-medium text-muted">{tr("Set up for you")}</span>{bits.join(" · ")}</p>
      <Link href="/reminders" className="inline-flex min-h-11 shrink-0 items-center text-[14px] font-medium text-sage">{tr("Change")}</Link>
    </section>
  );
}
