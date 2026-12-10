"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Icon, Logo, TABS } from "@/components/AppShell";
import { FEELINGS } from "@/components/today";
import { Button, ErrorText, Field, Loading, ProgressBar, Select, cx } from "@/components/ui";
import { ApiError, get, post } from "@/lib/api";
import { useAuth, useRequireAuth } from "@/lib/auth";

/* Onboarding in four short screens, then Home:
   1 Welcome (the only required answers: adult age range and "not an emergency service")
   2 The five places   3 A starting programme (optional)   4 A first check-in (optional)
   Name comes from sign-up, so it isn't asked again. Privacy choices are asked in context, when a feature first needs them. */

const PLACES: Record<string, string> = {
  Home: "What to do today: your check-in and your next small step.",
  Program: "Your programme: short guided sessions, at your own pace.",
  Companion: "Someone to talk things through with, any time.",
  Journal: "A private space to write.",
  Progress: "A personal look at how you’ve been doing. Never a score.",
};
const STEPS = ["Welcome", "Your five places", "A starting point", "How you feel today"];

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
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [age, setAge] = useState("");
  const [ack, setAck] = useState(false);
  const [saved, setSaved] = useState(false);
  const [options, setOptions] = useState<any[] | null>(null);
  const [focus, setFocus] = useState<string | null>(null);
  const [feeling, setFeeling] = useState<string | null>(null);
  if (!ready) return <div className="mx-auto max-w-xl px-5 pt-16"><Loading /></div>;

  async function saveProfile() {
    if (saved) return true;
    setBusy(true); setError(null);
    try {
      await post("/users/onboarding", { display_name: (user?.display_name || "Friend").trim(), age_range: age, language: "en", country: guessCountry(),
        acknowledged_not_emergency_service: ack });
      setSaved(true);
      get("/programmes/recommendations").then((r) => setOptions(r.options.slice(0, 4))).catch(() => setOptions([]));
      return true;
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
      return false;
    } finally { setBusy(false); }
  }
  async function next() {
    if (step === 0 && !(await saveProfile())) return;
    setStep(step + 1);
  }
  async function finish() {
    setBusy(true); setError(null);
    let dest = "/dashboard";
    try {
      if (feeling) await post("/mood/quick", { feeling, tags: [] }).catch(() => null);
      if (focus) {
        try { await post("/programmes", { focus, length_weeks: 8, intensity: "standard" }); }
        catch { dest = `/programmes?focus=${focus}`; }   // e.g. needs a plan: open its details instead
      }
      const me = await post("/auth/refresh").catch(() => null);
      if (me) setUser(me);
      router.replace(dest);
    } finally { setBusy(false); }
  }
  const canNext = step === 0 ? !!age && ack : true;
  const last = step === STEPS.length - 1;

  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col px-5 pb-4 pt-[max(env(safe-area-inset-top),16px)]">
      <div className="mb-5 flex items-center justify-between"><Logo sub={false} /><a href="/help" className="inline-flex min-h-11 items-center text-[15px] font-medium text-alert">Get help</a></div>
      <ProgressBar value={step + 1} max={STEPS.length} label="Getting started" />
      <p className="mt-2 text-[13px] text-muted">Step {step + 1} of {STEPS.length}</p>
      <div className="fade-in mt-6 flex-1" key={step}>
        {step === 0 && (
          <div className="flex flex-col gap-5">
            <h1 className="text-[32px] leading-tight text-ink">Welcome to EUNOIA{user?.display_name ? `, ${user.display_name}` : ""}.</h1>
            <p className="text-[18px] leading-relaxed text-ink-soft">A space to understand yourself and build healthier habits, one step at a time.</p>
            <div className="flex flex-col gap-4 rounded-[1.25rem] bg-surface p-5">
              <Field label="Your age range" htmlFor="age" hint="EUNOIA is for adults aged 18 and over.">
                <Select id="age" value={age} onChange={(e) => setAge(e.target.value)}>
                  <option value="">Choose</option>{["18-24", "25-34", "35-44", "45-54", "55-64", "65+"].map((a) => <option key={a}>{a}</option>)}
                </Select>
              </Field>
              <label className="flex min-h-11 gap-3 text-[15px] leading-relaxed text-ink">
                <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={ack} onChange={(e) => setAck(e.target.checked)} />
                I understand EUNOIA supports wellbeing. It isn&apos;t an emergency service or a replacement for professional care.
              </label>
            </div>
            <p className="text-[14px] text-muted">You can skip anything that feels too personal. If you&apos;re ever in danger, tap “Get help” at the top of any screen.</p>
          </div>
        )}
        {step === 1 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">Five simple places</h1>
            <p className="text-[16px] text-ink-soft">Everything lives in one of these, always at the bottom of your screen.</p>
            <ul className="flex flex-col overflow-hidden rounded-[1.25rem] bg-surface">
              {TABS.map((t) => (
                <li key={t.href} className="flex items-start gap-4 border-t border-line px-4 py-3.5 first:border-t-0">
                  <span className="mt-0.5 grid h-10 w-10 shrink-0 place-items-center rounded-full bg-selected text-ink"><Icon name={t.icon} /></span>
                  <span><span className="block text-[16px] font-semibold text-ink">{t.label}</span><span className="text-[15px] text-ink-soft">{PLACES[t.label]}</span></span>
                </li>))}
            </ul>
          </div>
        )}
        {step === 2 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">Would you like a starting point?</h1>
            <p className="text-[16px] text-ink-soft">Optional. A programme is a few short sessions a week. Choose one now, or look around first.</p>
            {options === null ? <Loading /> : (
              <div className="flex flex-col gap-2" role="radiogroup" aria-label="Starting programme">
                {[...options, { focus: null, short: "I’ll decide later", description: "You can explore every programme in the Program tab." }].map((o) => (
                  <button key={o.focus ?? "later"} role="radio" aria-checked={focus === o.focus} onClick={() => setFocus(o.focus)}
                    className={cx("flex items-start gap-3 rounded-2xl border-2 p-4 text-left", focus === o.focus ? "border-primary bg-selected" : "border-transparent bg-surface")}>
                    <span aria-hidden="true" className={cx("mt-1 grid h-5 w-5 shrink-0 place-items-center rounded-full border-2", focus === o.focus ? "border-primary" : "border-border-strong")}>
                      {focus === o.focus && <span className="h-2.5 w-2.5 rounded-full bg-primary" />}</span>
                    <span><span className="block text-[16px] font-semibold text-ink">{o.short ?? o.name}</span><span className="text-[15px] text-ink-soft">{o.description}</span></span>
                  </button>))}
              </div>
            )}
          </div>
        )}
        {step === 3 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-[28px] leading-tight text-ink">How are you feeling today?</h1>
            <p className="text-[16px] text-ink-soft">Optional. One tap, whenever you like. It helps EUNOIA suggest things that fit.</p>
            <div className="grid grid-cols-5 gap-1.5" role="radiogroup" aria-label="How are you feeling today?">
              {FEELINGS.map((x) => (
                <button key={x.key} role="radio" aria-checked={feeling === x.key} onClick={() => setFeeling(feeling === x.key ? null : x.key)}
                  className={cx("flex min-h-[76px] flex-col items-center justify-center gap-1.5 rounded-2xl border-2", feeling === x.key ? "border-primary bg-selected" : "border-transparent bg-surface")}>
                  <span className="text-[28px] leading-none" aria-hidden="true">{x.emoji}</span><span className="text-[13px] text-ink-soft">{x.label}</span></button>))}
            </div>
          </div>
        )}
        <div className="mt-4"><ErrorText error={error} /></div>
      </div>
      <div className="sticky bottom-0 mt-8 flex items-center gap-3 bg-background pb-[max(env(safe-area-inset-bottom),8px)] pt-3">
        {step > 0 && <Button variant="ghost" onClick={() => setStep(step - 1)}>Back</Button>}
        <div className="flex-1" />
        {!last
          ? <Button onClick={next} loading={busy} disabled={!canNext} className="min-w-36">{step === 2 && !focus ? "Skip" : "Continue"}</Button>
          : <Button onClick={finish} loading={busy} className="min-w-36">Go to Home</Button>}
      </div>
    </div>
  );
}
