"use client";
import { useRouter } from "next/navigation";
import { track } from "@/lib/analytics";
import { useEffect, useState } from "react";
import { Logo } from "@/components/AppShell";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { FEELINGS } from "@/components/today";
import { Button, ErrorText, Field, Loading, ProgressBar, Select, cx } from "@/components/ui";
import { ApiError, get, post, put } from "@/lib/api";
import { useAuth, useRequireAuth } from "@/lib/auth";
import { fmtTime, getLocale, t as tr } from "@/lib/i18n";
import { enableReminders } from "@/lib/reminders";
import { HELP_WITH, firstStepFor } from "@/lib/personal";

/* A first run of about a minute: five short screens, mostly single taps, then a Home shaped by the answers.
   1 Welcome: language, adult age range and "not an emergency service" (the only required answers)
   2 How you feel right now           3 What you'd like help with (up to three)
   4 Time on most days, and an optional gentle check-in reminder
   5 Your starting point: a pathway that fits, and a first step that fits today's feeling
   Name comes from sign-up. Privacy choices are asked in context, when a feature first needs them. */

const MINUTES: [number, string][] = [[5, "About 5 minutes"], [10, "About 10 minutes"], [15, "15 minutes or more"]];
const REMIND: [string, string, string][] = [["evening", "A gentle evening check-in", "20:30"], ["morning", "A calm morning check-in", "08:30"], ["none", "No reminders for now", ""]];
const STEPS = 5;

function guessCountry() {
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
    if (tz === "Asia/Dubai") return "AE";
    if (tz === "Asia/Riyadh") return "SA";
    if (tz === "Europe/London") return "GB";
    if (tz.startsWith("America/")) return "US";
  } catch { /* fall through */ }
  return "AE";
}

export default function Onboarding() {
  const { ready, user } = useRequireAuth({ allowOnboarding: true });
  const { setUser } = useAuth();
  const router = useRouter();
  const [step, setStep] = useState(0);
  useEffect(() => { track("onboarding_started"); }, []);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [age, setAge] = useState("");
  const [ack, setAck] = useState(false);
  const [feeling, setFeeling] = useState<string | null>(null);
  const [help, setHelp] = useState<string[]>([]);
  const [minutes, setMinutes] = useState<number | null>(null);
  const [remind, setRemind] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [pick, setPick] = useState<any>(null);       // the suggested pathway
  const [start, setStart] = useState(true);
  if (!ready) return <div className="mx-auto max-w-xl px-5 pt-16"><Loading /></div>;

  const chosen = HELP_WITH.filter((h) => help.includes(h.key));
  async function saveAll() {
    if (saved) return true;
    setBusy(true); setError(null);
    try {
      track("onboarding_completed");
      await post("/users/onboarding", {
        display_name: (user?.display_name || "Friend").trim(), age_range: age, language: getLocale(), country: guessCountry(),
        current_challenges: chosen.flatMap((h) => h.goals), daily_minutes: minutes ?? 15,
        programme_intensity: (minutes ?? 15) <= 5 ? "light" : "standard",
        acknowledged_not_emergency_service: ack,
      });
      const prefs = await get<any>("/users/me/preferences").catch(() => null);
      if (prefs) {
        const r = REMIND.find((x) => x[0] === remind);
        const interests = [...new Set(chosen.flatMap((h) => h.interests))];
        const n = { ...prefs,
          activities: { ...prefs.activities, interests: interests.length ? interests : prefs.activities.interests, max_minutes: minutes && minutes <= 5 ? 15 : prefs.activities.max_minutes },
          notifications: r && r[0] !== "none" ? { ...prefs.notifications, enabled: true, checkin_reminder: true, checkin_time: r[2] } : prefs.notifications };
        await put("/users/me/preferences", n).catch(() => null);
        if (r && r[0] !== "none") await enableReminders(n.notifications).catch(() => null);
      }
      const rec = await get<any>("/programmes/recommendations").catch(() => null);
      const opts = (rec?.options ?? []).filter((o: any) => o.available !== false);
      setPick(opts.find((o: any) => o.recommended) ?? null);
      setStart(!!opts.find((o: any) => o.recommended));
      setSaved(true);
      return true;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : tr("Something went wrong. Please try again."));
      return false;
    } finally { setBusy(false); }
  }
  async function next() {
    if (step === 3 && !(await saveAll())) return;
    setStep(step + 1);
  }
  async function finish() {
    setBusy(true); setError(null);
    let dest = "/dashboard";
    try {
      if (feeling) await post("/mood/quick", { feeling, tags: [] }).catch(() => null);
      if (pick && start) {
        try { await post("/programmes", { focus: pick.focus, length_weeks: pick.length_weeks ?? 6, intensity: (minutes ?? 15) <= 5 ? "light" : "standard",
          session_length: (minutes ?? 15) <= 5 || feeling === "not_great" ? "short" : undefined }); }
        catch { dest = `/programmes?focus=${pick.focus}`; }   // e.g. needs a plan or support first: open its details instead
      }
      if (feeling === "struggling") dest = "/moment";
      const me = await post("/auth/refresh").catch(() => null);
      if (me) setUser(me);
      router.replace(dest);
    } finally { setBusy(false); }
  }
  const canNext = step === 0 ? !!age && ack : true;
  const last = step === STEPS - 1;
  const skippable = (step === 1 && !feeling) || (step === 2 && !help.length) || (step === 3 && !minutes && !remind);
  const first = firstStepFor(feeling);
  const remindChoice = REMIND.find((x) => x[0] === remind);

  const radioCls = (on: boolean) => cx("flex min-h-14 w-full items-center gap-3 rounded-2xl border-2 px-4 py-3 text-start text-[16px]", on ? "border-primary bg-selected text-ink" : "border-transparent bg-surface text-ink");
  const dot = (on: boolean) => <span aria-hidden="true" className={cx("grid h-5 w-5 shrink-0 place-items-center rounded-full border-2", on ? "border-primary" : "border-border-strong")}>{on && <span className="h-2.5 w-2.5 rounded-full bg-primary" />}</span>;

  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col px-5 pb-4 pt-[max(env(safe-area-inset-top),16px)]">
      <div className="mb-5 flex items-center justify-between"><Logo sub={false} /><a href="/help" className="inline-flex min-h-11 items-center text-[15px] font-medium text-alert">{tr("Get help")}</a></div>
      <ProgressBar value={step + 1} max={STEPS} label={tr("Getting started")} />
      <p className="mt-2 text-[13px] text-muted">{tr("Step {n} of {total}", { n: step + 1, total: STEPS })}{step === 0 ? ` · ${tr("about a minute")}` : ""}</p>
      <div className="fade-in mt-6 flex-1" key={step}>
        {step === 0 && (
          <div className="flex flex-col gap-5">
            <LanguageSwitch save={false} />
            <h1 className="text-[30px] leading-tight text-ink">{user?.display_name ? tr("Welcome to EUNOIA, {name}.", { name: user.display_name }) : tr("Welcome to EUNOIA.")}</h1>
            <p className="text-[17px] leading-relaxed text-ink-soft">{tr("A few quick questions, about a minute, so EUNOIA can fit around you.")}</p>
            <div className="flex flex-col gap-4 rounded-[1.25rem] bg-surface p-5">
              <Field label={tr("Your age range")} htmlFor="age" hint={tr("EUNOIA is for adults aged 18 and over.")}>
                <Select id="age" value={age} onChange={(e) => setAge(e.target.value)}>
                  <option value="">{tr("Choose")}</option>{["18-24", "25-34", "35-44", "45-54", "55-64", "65+"].map((a) => <option key={a} value={a}>{a}</option>)}
                </Select>
              </Field>
              <label className="flex min-h-11 gap-3 text-[15px] leading-relaxed text-ink">
                <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={ack} onChange={(e) => setAck(e.target.checked)} />
                {tr("I understand EUNOIA supports wellbeing. It isn't an emergency service or a replacement for professional care.")}
              </label>
            </div>
          </div>
        )}
        {step === 1 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">{tr("How are you feeling right now?")}</h1>
            <p className="text-[16px] text-ink-soft">{tr("One tap. There's no right answer, and Home will start from here.")}</p>
            <div className="grid grid-cols-5 gap-1.5" role="radiogroup" aria-label={tr("How are you feeling right now?")}>
              {FEELINGS.map((x) => (
                <button key={x.key} role="radio" aria-checked={feeling === x.key} onClick={() => setFeeling(feeling === x.key ? null : x.key)}
                  className={cx("flex min-h-[80px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2", feeling === x.key ? "border-primary bg-selected" : "border-transparent bg-surface")}>
                  <span className="text-[30px] leading-none" aria-hidden="true">{x.emoji}</span><span className="text-[13px] text-ink-soft">{tr(x.label)}</span></button>))}
            </div>
            {(feeling === "struggling" || feeling === "not_great") && (
              <p role="status" className="rounded-2xl bg-beige px-4 py-3 text-[15px] leading-relaxed text-ink-soft">{tr("Thank you for saying so. We'll keep things gentle today. If you're not safe right now, tap “Get help” at the top.")}</p>)}
          </div>
        )}
        {step === 2 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">{tr("What would you like help with?")}</h1>
            <p className="text-[16px] text-ink-soft">{tr("Choose up to three. You can change this any time.")}</p>
            <div className="flex flex-wrap gap-2" role="group" aria-label={tr("What would you like help with?")}>
              {HELP_WITH.map((h) => {
                const on = help.includes(h.key);
                const full = !on && help.length >= 3;
                return (
                  <button key={h.key} aria-pressed={on} disabled={full} onClick={() => setHelp(on ? help.filter((x) => x !== h.key) : [...help, h.key])}
                    className={cx("inline-flex min-h-12 items-center gap-1.5 rounded-full border px-4 text-[15px]", on ? "border-primary bg-selected text-ink" : "border-border-strong/70 bg-surface text-ink", full && "opacity-50")}>
                    {on && <span aria-hidden="true">✓</span>}{tr(h.label)}</button>);
              })}
            </div>
          </div>
        )}
        {step === 3 && (
          <div className="flex flex-col gap-5">
            <div>
              <h1 className="text-[28px] leading-tight text-ink">{tr("How much time feels right on most days?")}</h1>
              <div className="mt-3 flex flex-col gap-2" role="radiogroup" aria-label={tr("How much time feels right on most days?")}>
                {MINUTES.map(([m, l]) => <button key={m} role="radio" aria-checked={minutes === m} onClick={() => setMinutes(m)} className={radioCls(minutes === m)}>{dot(minutes === m)}{tr(l)}</button>)}
              </div>
            </div>
            <div>
              <h2 className="font-sans text-[17px] font-semibold text-ink">{tr("Would a gentle reminder help?")}</h2>
              <p className="mt-0.5 text-[15px] text-ink-soft">{tr("One soft nudge a day, never about streaks. Turn it off any time.")}</p>
              <div className="mt-3 flex flex-col gap-2" role="radiogroup" aria-label={tr("Would a gentle reminder help?")}>
                {REMIND.map(([k, l, time]) => (
                  <button key={k} role="radio" aria-checked={remind === k} onClick={() => setRemind(k)} className={radioCls(remind === k)}>
                    {dot(remind === k)}<span className="flex-1">{tr(l)}</span>{time && <span className="text-[14px] text-muted">{fmtTime(time)}</span>}</button>))}
              </div>
            </div>
          </div>
        )}
        {step === 4 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">{tr("Here's your starting point")}</h1>
            <p className="text-[16px] text-ink-soft">{chosen.length ? tr("Based on what you told us: {list}.", { list: chosen.map((h) => tr(h.label).toLowerCase()).join(tr(", ")) }) : tr("A calm place to begin. You can explore everything at your own pace.")}</p>
            <section className="rounded-[1.25rem] bg-programme p-5" aria-labelledby="start-h">
              <p className="text-[13px] font-medium text-ink-soft">{tr("Today")}</p>
              <h2 id="start-h" className="mt-0.5 font-display text-[22px] leading-tight text-ink">{tr(first.title)}</h2>
              <p className="mt-1 text-[15px] leading-relaxed text-ink-soft">{tr(first.body)}</p>
            </section>
            {pick ? (
              <button role="switch" aria-checked={start} onClick={() => setStart(!start)} className={cx("flex items-start gap-3 rounded-[1.25rem] border-2 p-4 text-start", start ? "border-primary bg-surface" : "border-transparent bg-surface")}>
                <span aria-hidden="true" className={cx("mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-md border-2 text-[14px]", start ? "border-primary bg-primary text-primary-foreground" : "border-border-strong")}>{start && "✓"}</span>
                <span><span className="block text-[13px] text-muted">{tr("Suggested pathway · {n} weeks", { n: pick.length_weeks ?? 6 })}</span>
                  <span className="block text-[17px] font-semibold text-ink">{pick.name}</span>
                  <span className="block text-[15px] text-ink-soft">{pick.short ?? pick.description}</span></span>
              </button>
            ) : (
              <p className="rounded-2xl bg-surface px-4 py-3 text-[15px] text-ink-soft">{tr("You can choose a pathway in the Program tab whenever you're ready.")}</p>
            )}
            {remindChoice && remindChoice[0] !== "none" && (
              <p className="flex items-center gap-2 px-1 text-[15px] text-ink-soft"><span aria-hidden="true">🔔</span>{tr("Check-in reminder at {time}. You can change it in More.", { time: fmtTime(remindChoice[2]) })}</p>)}
          </div>
        )}
        <div className="mt-4"><ErrorText error={error} /></div>
      </div>
      <div className="sticky bottom-0 mt-8 flex items-center gap-3 bg-background pb-[max(env(safe-area-inset-bottom),8px)] pt-3">
        {step > 0 && <Button variant="ghost" onClick={() => setStep(step - 1)}>{tr("Back")}</Button>}
        <div className="flex-1" />
        {!last
          ? <Button onClick={next} loading={busy} disabled={!canNext} className="min-w-36">{skippable ? tr("Skip") : tr("Continue")}</Button>
          : <Button onClick={finish} loading={busy} className="min-w-36">{feeling === "struggling" ? tr("Take a moment") : tr("Go to Home")}</Button>}
      </div>
    </div>
  );
}
