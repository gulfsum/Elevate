"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useEffect, useState } from "react";
import { HelpButton, Logo } from "@/components/AppShell";
import { LanguageLink } from "@/components/LanguageSwitch";
import { Button, ButtonLink, Input } from "@/components/ui";
import { post } from "@/lib/api";
import { useBeta } from "@/lib/beta";
import { get } from "@/lib/api";
import { useAuth } from "@/lib/auth";

interface Plan { key: string; name: string; monthly_aed: number; annual_aed: number; features: string[]; pricing_note: string | null }

const PILLARS = [
  { n: "01", title: "Understand", body: "Recognised screening questionnaires, like the PHQ-9 and GAD-7, alongside gentle reflective questions. Your answers are explained clearly and responsibly, never as a diagnosis." },
  { n: "02", title: "Heal with intention", body: "Six-week pathways of short sessions, built from well-studied approaches such as CBT, ACT, behavioural activation and self-compassion. You choose the focus and the pace." },
  { n: "03", title: "Become stronger", body: "Daily check-ins, journaling and progress over time, with measured changes kept separate from interpretation. No invented percentages." },
];

export default function Landing() {
  const { user } = useAuth();
  const [plans, setPlans] = useState<Plan[]>([]);
  useEffect(() => { get("/subscriptions/plans").then((d) => setPlans(d.plans)).catch(() => {}); }, []);
  const beta = useBeta();
  return (
    <div className="min-h-dvh">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5 sm:px-8">
        <Logo />
        <nav className="flex items-center gap-2 sm:gap-4 text-sm">
          <LanguageLink className="px-2" />
          <HelpButton className="px-3 sm:px-4" />
          {user ? <ButtonLink href="/dashboard" size="sm">{tr("Open EUNOIA")}</ButtonLink> : <>
            <Link href="/login" className="hidden px-2 text-ink-soft hover:text-ink sm:inline">{tr("Sign in")}</Link>
            <ButtonLink href="/register" size="sm">{tr("Get started")}</ButtonLink>
          </>}
        </nav>
      </header>

      <main>
        <section className="mx-auto max-w-6xl px-5 pb-20 pt-16 sm:px-8 sm:pt-28">
          <p className="fade-in mb-6 text-xs font-medium uppercase tracking-[0.2em] text-sage">{tr("EUNOIA · Elevate Project")}</p>
          <h1 className="fade-in max-w-4xl text-5xl leading-[1.05] text-ink sm:text-7xl">{tr("Take today")}<br /><span className="text-sage">{tr("one step at a time.")}</span></h1>
          <p className="fade-in mt-8 max-w-xl text-lg leading-relaxed text-ink-soft">{tr("EUNOIA helps you understand yourself, build healthier habits and make space for your wellbeing, one step at a time: a gentle programme of short sessions, a one-tap daily check-in, a private journal, and someone to talk to when you need it.")}</p>
          <div className="fade-in mt-10 flex flex-wrap gap-3">
            <ButtonLink href={user ? "/dashboard" : "/register"} size="lg">{tr("Begin privately")}</ButtonLink>
            <ButtonLink href="#how" variant="secondary" size="lg">{tr("How it works")}</ButtonLink>
          </div>
          {beta?.invite_only && !user && <p className="mt-6 text-[15px] text-ink-soft">{tr("EUNOIA is in a small, invite-only beta.")}{" "}<a href="#invite" className="underline">{tr("Ask for an invite")}</a>{" "}{tr("or sign up with the code you were sent.")}</p>}
          <p className="mt-6 text-sm text-muted">{tr("Not an emergency service. If you're in danger,")}{" "}<Link href="/help" className="underline">{tr("get help now")}</Link>.</p>
        </section>

        <section id="how" className="border-y border-line bg-paper">
          <div className="mx-auto grid max-w-6xl gap-10 px-5 py-20 sm:px-8 md:grid-cols-3">
            {PILLARS.map((p) => (
              <div key={p.n}>
                <p className="mb-4 font-display text-sm text-sage">{p.n}</p>
                <h2 className="mb-3 text-2xl text-ink">{tr(p.title)}</h2>
                <p className="leading-relaxed text-ink-soft">{tr(p.body)}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto grid max-w-6xl gap-12 px-5 py-20 sm:px-8 md:grid-cols-2">
          <div>
            <h2 className="mb-4 text-3xl text-ink">{tr("Honest and safe, by design")}</h2>
            <p className="leading-relaxed text-ink-soft">{tr("We only use screening questionnaires whose licences allow it, reproduced exactly as published. Every exercise links to its evidence, its limitations and when professional care is the better route. Specialised trauma therapies are explained, never imitated.")}</p>
          </div>
          <ul className="flex flex-col gap-4 text-ink-soft">
            {[tr("Screening results are never presented as a diagnosis"), tr("Safety support is free on every plan, always"), tr("Crisis detection runs on clear rules, not only AI"), tr("Your journal and conversations are encrypted, and never used to train AI without your consent"), tr("Export or delete your data at any time")].map((t) => (
              <li key={t} className="flex gap-3 border-b border-line pb-4"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-sage" />{t}</li>
            ))}
          </ul>
        </section>

        {beta?.invite_only && !user && <InviteRequest />}

        {plans.length > 0 && (
          <section className="border-t border-line bg-beige/40">
            <div className="mx-auto max-w-6xl px-5 py-20 sm:px-8">
              <h2 className="mb-2 text-3xl text-ink">{tr("Simple plans")}</h2>
              <p className="mb-10 text-ink-soft">{beta?.premium_free ? tr("Premium is free for everyone in the beta. Prices below apply after launch.") : tr("Start free. Upgrade when it helps. Cancel in one step.")}</p>
              <div className="grid gap-4 md:grid-cols-3">
                {plans.map((p) => (
                  <div key={p.key} className={`rounded-[1.25rem] border bg-paper p-6 ${p.key === "premium" ? "border-sage" : "border-line"}`}>
                    <h3 className="text-xl text-ink">{p.name}</h3>
                    <p className="mt-3 text-3xl text-ink">{tr("AED {monthly_aed}", { monthly_aed: p.monthly_aed })}<span className="text-base text-muted">{tr("/month")}</span></p>
                    {p.annual_aed > 0 && <p className="text-sm text-muted">{tr("or AED {annual_aed}/year", { annual_aed: p.annual_aed })}</p>}
                    <ul className="mt-6 flex flex-col gap-2 text-sm text-ink-soft">{p.features.map((f) => <li key={f}>— {f}</li>)}</ul>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-10 text-sm text-muted sm:flex-row sm:justify-between sm:px-8">
          <p>© {new Date().getFullYear()}{" "}{tr("EUNOIA (Elevate Project). Supports wellbeing; does not replace professional care.")}</p>
          <div className="flex gap-5"><Link href="/legal/privacy">{tr("Privacy")}</Link><Link href="/legal/terms">{tr("Terms")}</Link><Link href="/help">{tr("Crisis support")}</Link></div>
        </div>
      </footer>
    </div>
  );
}

/** Invite-only beta: leave an email and which phone you use. We never reveal whether an address is already listed. */
function InviteRequest() {
  const [email, setEmail] = useState("");
  const [platform, setPlatform] = useState<"iphone" | "android" | "web">("iphone");
  const [state, setState] = useState<"idle" | "busy" | "done" | "error">("idle");
  async function send(e: React.FormEvent) {
    e.preventDefault(); setState("busy");
    try { await post("/beta/waitlist", { email, platform }); setState("done"); } catch { setState("error"); }
  }
  return (
    <section id="invite" className="border-t border-line">
      <div className="mx-auto max-w-xl px-5 py-20 text-center sm:px-8">
        <h2 className="mb-3 text-3xl text-ink">{tr("Join the beta")}</h2>
        <p className="mb-8 text-ink-soft">{tr("We're opening EUNOIA to a small group first, on iPhone, Android and the web. Leave your email and we'll send you an invite.")}</p>
        {state === "done" ? <p className="rounded-2xl bg-selected px-5 py-4 text-ink">{tr("Thank you. We'll email you when there's a place for you.")}</p> : (
          <form onSubmit={send} className="flex flex-col gap-3 text-start">
            <label className="text-sm text-ink-soft" htmlFor="wl-email">{tr("Email")}</label>
            <Input id="wl-email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
            <div role="group" aria-label={tr("Which phone do you use?")} className="mt-1 grid grid-cols-3 gap-2">
              {([["iphone", "iPhone"], ["android", "Android"], ["web", "Web"]] as const).map(([k, l]) => (
                <button type="button" key={k} aria-pressed={platform === k} onClick={() => setPlatform(k)}
                  className={`min-h-11 rounded-full border text-sm ${platform === k ? "border-primary bg-selected text-ink" : "border-line text-ink-soft"}`}>{k === "web" ? tr("Web") : l}</button>))}
            </div>
            {state === "error" && <p role="alert" className="text-sm text-alert">{tr("That didn't go through. Please try again.")}</p>}
            <Button type="submit" size="lg" loading={state === "busy"} className="mt-2">{tr("Ask for an invite")}</Button>
            <p className="text-center text-xs text-muted">{tr("We only use your email to send your invite and beta news. See our")}{" "}<Link href="/legal/privacy" className="underline">{tr("Privacy Policy")}</Link>.</p>
          </form>
        )}
      </div>
    </section>
  );
}
