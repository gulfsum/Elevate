"use client";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { ActivityCard, Banner, ComfortCard, DarkCard, MoodCard, SoundtrackCard, ThoughtCard } from "@/components/today";
import { Loading } from "@/components/ui";
import { useApi } from "@/lib/useApi";

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export default function Today() {
  return <AppShell><TodayInner /></AppShell>;
}

function TodayInner() {
  const t = useApi<any>("/today");
  if (t.loading && !t.data) return <Loading />;
  const d = t.data;
  if (!d) return <p className="text-muted">We couldn&apos;t load today. Please try again.</p>;
  const j = d.journey;
  return (
    <div className="flex flex-col gap-4 pb-4">
      <header className="rise pt-2">
        <h1 className="text-[38px] leading-tight">{greeting()}{d.name ? `, ${d.name}` : ""}.</h1>
        <p className="mt-1 text-[17px] text-muted">Take today one step at a time.</p>
      </header>

      {d.wrapped && <Banner href="/wrapped" eyebrow="EUNOIA Wrapped" text={d.wrapped.message} />}
      {d.letter && <Banner href="/letters" eyebrow="A letter to myself" text={d.letter.message} />}
      {j.new_today && j.day > 1 && j.day <= 7 && (
        <p className="rounded-2xl bg-beige px-4 py-3 text-sm text-ink-soft">New today: {j.new_today.title}.</p>
      )}

      <MoodCard checkin={d.checkin} onDone={() => t.reload()} />
      {d.thought && <ThoughtCard thought={d.thought} />}
      {d.activity && <ActivityCard suggestion={d.activity} />}
      {d.exercise && (
        <DarkCard>
          <p className="text-[12px] uppercase tracking-[0.14em] text-sage">{d.exercise.subtitle}</p>
          <h2 className="mt-1 font-sans text-[17px] font-medium">{d.exercise.title}</h2>
          <p className="mt-1 text-sm text-muted">{d.exercise.minutes} minutes</p>
          {d.exercise.instructions && (
            <details className="mt-2 text-sm text-ink-soft"><summary className="cursor-pointer text-sage">Start</summary>
              <ol className="mt-2 list-decimal space-y-1 pl-5">{d.exercise.instructions.map((s: string, i: number) => <li key={i}>{s}</li>)}</ol>
            </details>
          )}
          {d.exercise.href && <Link href={d.exercise.href} className="mt-2 inline-flex text-sm text-sage">Open today&apos;s session →</Link>}
        </DarkCard>
      )}
      {d.soundtrack && <SoundtrackCard data={d.soundtrack} />}
      {d.comfort && <ComfortCard data={d.comfort} />}
      {j.unlocked.includes("companion") && (
        <Link href="/companion" className="block">
          <DarkCard className="flex gap-3 hover:bg-beige/60">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#e9bb84" strokeWidth="1.6" aria-hidden="true"><path d="M12 4c4.4 0 8 3 8 6.8s-3.6 6.7-8 6.7c-.9 0-1.8-.1-2.6-.3L5 19l1-3.4C4.8 14.4 4 12.7 4 10.8 4 7 7.6 4 12 4z" /><path d="M9.5 10.5c.5-1 2-1 2.5 0 .5-1 2-1 2.5 0 .4 1-1 2.3-2.5 3-1.5-.7-2.9-2-2.5-3z" /></svg>
            <div><h2 className="font-sans text-[17px] font-medium">Your companion</h2>
              <p className="mt-1 text-[15px] text-ink-soft">Want to talk about anything today? I&apos;m here to listen.</p></div>
          </DarkCard>
        </Link>
      )}
      {j.next && <p className="px-1 text-center text-[13px] text-muted">Coming {j.next.day === j.day + 1 ? "tomorrow" : `on day ${j.next.day}`}: {j.next.title.toLowerCase()}.</p>}
    </div>
  );
}
