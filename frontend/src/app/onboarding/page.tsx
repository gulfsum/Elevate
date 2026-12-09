"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Logo } from "@/components/AppShell";
import { Button, Chip, ErrorText, Field, Input, Loading, ProgressBar, Select, Textarea, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useAuth, useRequireAuth } from "@/lib/auth";

const GOALS: [string, string][] = [
  ["self_understanding", "Understand myself better"], ["anxiety", "Feel less anxious"], ["overthinking", "Overthink less"],
  ["low_mood", "Lift low mood"], ["stress", "Manage stress"], ["burnout", "Recover from burnout"], ["self_esteem", "Build self-esteem"],
  ["confidence", "Feel more confident"], ["relationships", "Healthier relationships"], ["boundaries", "Set better boundaries"],
  ["emotions", "Manage strong emotions"], ["sleep", "Sleep better"], ["purpose", "Find motivation and purpose"],
];
const CHALLENGES: [string, string][] = [
  ["anxiety", "Worry or anxiety"], ["social_anxiety", "Social anxiety"], ["low_mood", "Low mood"], ["motivation", "Low motivation"],
  ["stress", "Chronic stress"], ["burnout", "Burnout"], ["self_esteem", "Low self-esteem or insecurity"], ["trust", "Difficulty trusting others"],
  ["relationships", "Relationship difficulties"], ["anger", "Anger"], ["emotions", "Feeling overwhelmed by emotions"], ["grief", "Grief or loss"],
  ["feeling_safe", "Not feeling safe or settled"], ["trauma", "Effects of difficult past experiences"],
];

const STEPS = ["Welcome", "About you", "Your goals", "What's been hard", "Support so far", "Personal goals", "Your rhythm", "Privacy"];
// A shorter path: four steps. The others stay available later in Settings and Programmes.
const FLOW = [0, 1, 2, 7];

export default function Onboarding() {
  const { ready, user } = useRequireAuth({ allowOnboarding: true });
  const { setUser } = useAuth();
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState({
    acknowledged_not_emergency_service: false, display_name: "", age_range: "", language: "en", country: "AE",
    wellness_goals: [] as string[], current_challenges: [] as string[], therapy_experience: "",
    development_goals: ["", "", ""], programme_intensity: "standard", daily_minutes: 15,
    consent_ai_processing: false, consent_research: false, consent_reminders: false,
  });
  if (!ready) return <Loading />;
  const name = f.display_name || user?.display_name || "";
  const toggle = (k: "wellness_goals" | "current_challenges", v: string) =>
    setF({ ...f, [k]: f[k].includes(v) ? f[k].filter((x) => x !== v) : [...f[k], v] });

  const canNext = [f.acknowledged_not_emergency_service, !!f.age_range && !!name.trim(), true, true, true, true, true, true][step];

  async function finish() {
    setBusy(true);
    setError(null);
    try {
      await post("/users/onboarding", { ...f, display_name: name.trim(), therapy_experience: f.therapy_experience || null,
        development_goals: f.development_goals.filter((g) => g.trim()) });
      const me = await post("/auth/refresh").catch(() => null);
      if (me) setUser(me);
      router.replace("/dashboard?welcome=1");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-dvh max-w-xl flex-col px-5 py-6">
      <div className="mb-8 flex items-center justify-between"><Logo /><a href="/help" className="text-sm text-alert">Get help now</a></div>
      <ProgressBar value={FLOW.indexOf(step) + 1} max={FLOW.length} label="Onboarding progress" />
      <p className="mt-3 text-xs uppercase tracking-[0.14em] text-muted">Step {FLOW.indexOf(step) + 1} of {FLOW.length} · {STEPS[step]}</p>
      <div className="fade-in mt-8 flex-1" key={step}>
        {step === 0 && (
          <div className="flex flex-col gap-5">
            <h1 className="text-4xl text-ink">Welcome{user?.display_name ? `, ${user.display_name}` : ""}.</h1>
            <p className="leading-relaxed text-ink-soft">This is a calm, private space to understand how you're feeling and build skills at your own pace. A few things before we begin:</p>
            <ul className="flex flex-col gap-3 text-ink-soft">
              <li className="rounded-2xl bg-paper p-4 border border-line">You can skip any question that feels too personal. You'll never be asked to describe traumatic events.</li>
              <li className="rounded-2xl bg-paper p-4 border border-line">EUNOIA supports wellbeing. It is not a replacement for professional mental health care, and it can't diagnose conditions.</li>
              <li className="rounded-2xl bg-alert-soft p-4 border border-alert-soft text-ink">EUNOIA is <strong>not an emergency service</strong>. If you're ever in danger, use "Get help now" or call your local emergency number.</li>
            </ul>
            <label className="flex gap-3 text-sm text-ink">
              <input type="checkbox" className="mt-1 accent-[#a3cbac]" checked={f.acknowledged_not_emergency_service}
                onChange={(e) => setF({ ...f, acknowledged_not_emergency_service: e.target.checked })} />
              I understand EUNOIA is not an emergency service or a replacement for professional care.
            </label>
          </div>
        )}
        {step === 1 && (
          <div className="flex flex-col gap-5">
            <h1 className="text-3xl text-ink">A little about you</h1>
            <Field label="Preferred name" htmlFor="dn"><Input id="dn" value={name} maxLength={80} onChange={(e) => setF({ ...f, display_name: e.target.value })} /></Field>
            <Field label="Age range" htmlFor="age" hint="EUNOIA is for adults aged 18 and over.">
              <Select id="age" value={f.age_range} onChange={(e) => setF({ ...f, age_range: e.target.value })}>
                <option value="">Select</option>{["18-24", "25-34", "35-44", "45-54", "55-64", "65+"].map((a) => <option key={a}>{a}</option>)}
              </Select>
            </Field>
            <Field label="Preferred language" htmlFor="lang" hint="Arabic content is in preparation; questionnaires are only shown in validated translations.">
              <Select id="lang" value={f.language} onChange={(e) => setF({ ...f, language: e.target.value })}><option value="en">English</option><option value="ar">العربية (Arabic)</option></Select>
            </Field>
            <Field label="Country" htmlFor="country" hint="Used to show the right emergency and support numbers.">
              <Select id="country" value={f.country} onChange={(e) => setF({ ...f, country: e.target.value })}>
                <option value="AE">United Arab Emirates</option><option value="SA">Saudi Arabia</option><option value="GB">United Kingdom</option><option value="US">United States</option><option value="XX">Other</option>
              </Select>
            </Field>
          </div>
        )}
        {step === 2 && (
          <div>
            <h1 className="mb-2 text-3xl text-ink">What would you like to work on?</h1>
            <p className="mb-6 text-ink-soft">Choose as many as you like.</p>
            <div className="flex flex-wrap gap-2">{GOALS.map(([k, l]) => <Chip key={k} selected={f.wellness_goals.includes(k)} onClick={() => toggle("wellness_goals", k)}>{l}</Chip>)}</div>
          </div>
        )}
        {step === 3 && (
          <div>
            <h1 className="mb-2 text-3xl text-ink">What's been difficult lately?</h1>
            <p className="mb-6 text-ink-soft">Optional. Skip this if you'd rather not say.</p>
            <div className="flex flex-wrap gap-2">{CHALLENGES.map(([k, l]) => <Chip key={k} selected={f.current_challenges.includes(k)} onClick={() => toggle("current_challenges", k)}>{l}</Chip>)}</div>
          </div>
        )}
        {step === 4 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-3xl text-ink">Have you had support before?</h1>
            <p className="text-ink-soft">Optional. For example therapy, counselling or a support group, and what did or didn't help. This is encrypted.</p>
            <Textarea aria-label="Previous support" maxLength={1000} value={f.therapy_experience} onChange={(e) => setF({ ...f, therapy_experience: e.target.value })} placeholder="You can leave this blank." />
          </div>
        )}
        {step === 5 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-3xl text-ink">Anything personal you're working towards?</h1>
            <p className="text-ink-soft">Optional. Small and specific works best, for example "Say no without feeling guilty" or "Walk three times a week".</p>
            {f.development_goals.map((g, i) => (
              <Input key={i} aria-label={`Personal goal ${i + 1}`} maxLength={120} value={g} placeholder={`Goal ${i + 1}`}
                onChange={(e) => setF({ ...f, development_goals: f.development_goals.map((x, j) => (j === i ? e.target.value : x)) })} />
            ))}
          </div>
        )}
        {step === 6 && (
          <div className="flex flex-col gap-6">
            <h1 className="text-3xl text-ink">Find your rhythm</h1>
            <fieldset>
              <legend className="mb-3 text-sm font-medium">Programme intensity</legend>
              <div className="grid gap-2 sm:grid-cols-3">
                {[["light", "Light", "3 short sessions a week"], ["standard", "Standard", "5 sessions a week"], ["intensive", "Intensive", "Daily practice"]].map(([k, l, d]) => (
                  <button key={k} type="button" aria-pressed={f.programme_intensity === k} onClick={() => setF({ ...f, programme_intensity: k })}
                    className={cx("rounded-2xl border p-4 text-left", f.programme_intensity === k ? "border-ink bg-paper" : "border-line bg-paper/60")}>
                    <span className="block font-medium">{l}</span><span className="text-sm text-muted">{d}</span>
                  </button>
                ))}
              </div>
            </fieldset>
            <Field label={`Time available each day: ${f.daily_minutes} minutes`} htmlFor="mins">
              <input id="mins" type="range" min={5} max={60} step={5} value={f.daily_minutes} onChange={(e) => setF({ ...f, daily_minutes: Number(e.target.value) })} />
            </Field>
          </div>
        )}
        {step === 7 && (
          <div className="flex flex-col gap-4">
            <h1 className="text-3xl text-ink">Your privacy choices</h1>
            <p className="text-ink-soft">You can change these any time in Settings.</p>
            {[
              ["consent_ai_processing", "Allow the AI companion", "Your messages are sent to our AI provider, Anthropic, to generate replies. They're encrypted in our database and not used to train AI models."],
              ["consent_research", "Help improve EUNOIA", "Allow anonymised, aggregated use of your data to improve the service and train models. Off by default."],
              ["consent_reminders", "Gentle reminders", "Occasional emails reminding you of your check-in or programme."],
            ].map(([k, l, d]) => (
              <label key={k} className="flex gap-4 rounded-2xl border border-line bg-paper p-4">
                <input type="checkbox" className="mt-1 accent-[#a3cbac]" checked={(f as any)[k]} onChange={(e) => setF({ ...f, [k]: e.target.checked })} />
                <span><span className="block font-medium text-ink">{l}</span><span className="text-sm text-muted">{d}</span></span>
              </label>
            ))}
            <ErrorText error={error} />
          </div>
        )}
      </div>
      <div className="sticky bottom-0 mt-10 flex justify-between gap-3 bg-ivory py-4">
        <Button variant="ghost" onClick={() => setStep(FLOW[Math.max(0, FLOW.indexOf(step) - 1)])} disabled={step === 0}>Back</Button>
        {step !== FLOW[FLOW.length - 1]
          ? <Button onClick={() => setStep(FLOW[FLOW.indexOf(step) + 1])} disabled={!canNext}>Continue</Button>
          : <Button onClick={finish} loading={busy}>Finish</Button>}
      </div>
    </div>
  );
}
