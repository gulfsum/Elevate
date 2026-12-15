"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth, useRequireAuth } from "@/lib/auth";
import { useEffect } from "react";
import { applyTheme, watchSystemTheme } from "@/lib/theme";
import { cx, Loading } from "./ui";
import { ReminderBanner } from "./ReminderBanner";
import { get } from "@/lib/api";
import { isNativeApp, refreshReminders } from "@/lib/reminders";
import { FeedbackButton } from "./Feedback";
import { setAnalyticsEnabled, track } from "@/lib/analytics";
import { useBeta } from "@/lib/beta";
import { storeLogout } from "@/lib/purchases";

const I = {
  today: <path d="M4 11.5 12 5l8 6.5V20a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z" />,
  program: <><path d="M5 19c2-6 5-10 14-14" /><circle cx="5" cy="19" r="1.6" /><circle cx="11.5" cy="11" r="1.6" /><circle cx="19" cy="5" r="1.6" /></>,
  companion: <path d="M12 4c4.4 0 8 3 8 6.8s-3.6 6.7-8 6.7c-.9 0-1.8-.1-2.6-.3L5 19l1-3.4C4.8 14.4 4 12.7 4 10.8 4 7 7.6 4 12 4z" />,
  journal: <><rect x="5" y="3.5" width="14" height="17" rx="2" /><path d="M9 3.5v17M12 8h4M12 11h4" /></>,
  progress: <><path d="M4 20h16" /><path d="M7 16v-4M11 16V8M15 16v-6M19 16V5" /></>,
};
export function Icon({ name }: { name: keyof typeof I }) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{I[name]}</svg>;
}

export const TABS = [
  { href: "/dashboard", label: "Home", icon: "today" as const },
  { href: "/programmes", label: "Program", icon: "program" as const },
  { href: "/companion", label: "Companion", icon: "companion" as const },
  { href: "/journal", label: "Journal", icon: "journal" as const },
  { href: "/progress", label: "Progress", icon: "progress" as const },
];

// Everything else, grouped so it reads as a few small sets rather than one long list.
export const MORE_GROUPS: { title: string; items: { href: string; label: string; hint: string }[] }[] = [
  { title: "Everyday", items: [
    { href: "/reminders", label: "Reminders & widget", hint: "A gentle check-in nudge, and today's thought on your Home Screen" },
    { href: "/audio", label: "Audio companion", hint: "Grounding, mornings, evenings, sleep" },
    { href: "/support-circle", label: "Support Circle", hint: "The people you'd turn to" },
    { href: "/plan", label: "My plan for staying well", hint: "What helps, in your own words" },
    { href: "/soundtrack", label: "Your Soundtrack", hint: "Music for wherever your mind is" },
    { href: "/comfort", label: "My Comfort List", hint: "Little things that make life lighter" },
    { href: "/thoughts", label: "Daily Thoughts", hint: "Thoughts you saved" },
  ] },
  { title: "Reflections", items: [
    { href: "/letters", label: "A Letter to Myself", hint: "A monthly letter about your month" },
    { href: "/wrapped", label: "EUNOIA Wrapped", hint: "Your month, gently summed up" },
  ] },
  { title: "Optional", items: [
    { href: "/wellness", label: "Women's Wellness", hint: "Private cycle tracking, if you want it" },
    { href: "/twin", label: "EUNOIA Twin", hint: "Meet someone nearby with similar interests" },
  ] },
  { title: "Tools", items: [
    { href: "/library", label: "Library", hint: "Short reads and exercises" },
    { href: "/assessments", label: "Check-ups", hint: "Recognised questionnaires" },
  ] },
  { title: "Account", items: [
    { href: "/settings", label: "Settings & privacy", hint: "Appearance, notifications, your data" },
    { href: "/billing", label: "Plan", hint: "Your subscription" },
  ] },
];
export const MORE = MORE_GROUPS.flatMap((g) => g.items);

// Secondary screens belong to one of the five places, so the right tab stays lit and there's always a way back.
const PARENT: Record<string, { href: string; label: string }> = {
  "/wrapped": { href: "/progress", label: "Progress" }, "/letters": { href: "/progress", label: "Progress" },
  "/library": { href: "/programmes", label: "Program" }, "/assessments": { href: "/programmes", label: "Program" },
  "/comfort": { href: "/dashboard", label: "Home" }, "/thoughts": { href: "/dashboard", label: "Home" },
  "/inner-map": { href: "/journal", label: "Journal" }, "/plan": { href: "/progress", label: "Progress" },
};

export function Logo({ className, sub = true }: { className?: string; sub?: boolean }) {
  return (
    <Link href="/" className={cx("flex flex-col leading-none text-ink", className)} aria-label={tr("EUNOIA home")}>
      <span className="latin font-display text-[20px] tracking-[0.18em]">EUNOIA</span>
      {sub && <span className="latin mt-1 text-[9px] uppercase tracking-[0.32em] text-muted">Elevate Project</span>}
    </Link>
  );
}

export function HelpButton({ className }: { className?: string }) {
  return (
    <Link href="/moment" aria-label={tr("Need a moment? Support right now, including urgent help")} className={cx("inline-flex min-h-10 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border border-primary/50 px-3.5 text-[14px] font-medium text-primary hover:bg-selected", className)}>
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></svg>{tr("Need a moment")}</Link>
  );
}

export function AppShell({ children, roles, allowOnboarding, wide }: { children: React.ReactNode; roles?: ("user" | "clinical_admin" | "admin")[]; allowOnboarding?: boolean; wide?: boolean }) {
  const { ready, user } = useRequireAuth({ roles, allowOnboarding });
  const { logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const beta = useBeta();
  useEffect(() => { applyTheme(); return watchSystemTheme(); }, []);
  // Beta analytics: which screens get used (the path only). Respects the Settings switch.
  useEffect(() => {
    if (!ready) return;
    get("/users/me/preferences").then((p) => { setAnalyticsEnabled(p.analytics !== false); track("app_open"); }).catch(() => null);
  }, [ready]);
  useEffect(() => { if (ready) track("screen_view", path); }, [ready, path]);
  // In the phone app: keep the next two weeks of gentle reminders scheduled, and route reminder taps.
  useEffect(() => {
    if (!ready || !isNativeApp()) return;
    get("/users/me/preferences").then((p) => refreshReminders(p.notifications, (h) => router.push(h))).catch(() => null);
  }, [ready, router]);
  if (!ready) return <div className="mx-auto max-w-3xl px-4 pt-16"><Loading /></div>;
  const isAdmin = user?.role === "admin" || user?.role === "clinical_admin";
  const under = (h: string) => path === h || path.startsWith(h + "/");
  const parentKey = Object.keys(PARENT).find(under);
  const parent = parentKey ? PARENT[parentKey] : null;
  const active = (h: string) => under(h) || parent?.href === h;
  const inMore = !parent && (MORE.some((m) => under(m.href)) || under("/more"));
  const more = MORE.filter((m) => m.href !== "/twin" || beta?.twin);
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[248px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:start-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-paper focus:px-3 focus:py-2">{tr("Skip to content")}</a>
      <aside className="hidden border-e border-line bg-background px-5 py-6 lg:sticky lg:top-0 lg:flex lg:h-dvh lg:flex-col lg:gap-7 lg:overflow-y-auto">
        <Logo />
        <nav aria-label={tr("Main")} className="flex flex-col gap-1">
          {TABS.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={cx("flex min-h-11 items-center gap-3 rounded-xl px-3 text-[15px]", active(n.href) ? "bg-selected font-semibold text-ink" : "text-ink-soft hover:bg-beige")}>
              <Icon name={n.icon} />{tr(n.label)}
            </Link>
          ))}
        </nav>
        <details className="group text-[14px]">
          <summary className="flex min-h-10 cursor-pointer list-none items-center justify-between rounded-xl px-3 text-ink-soft hover:bg-beige [&::-webkit-details-marker]:hidden">{tr("More")}<span aria-hidden="true" className="rtl-flip transition-transform group-open:rotate-90">›</span></summary>
          <div className="mt-1 flex flex-col gap-0.5">
            {more.map((n) => (
              <Link key={n.href} href={n.href} aria-current={under(n.href) ? "page" : undefined}
                className={cx("rounded-xl px-3 py-2", under(n.href) ? "bg-beige text-ink" : "text-ink-soft hover:bg-beige")}>{tr(n.label)}</Link>
            ))}
          </div>
        </details>
        <div className="mt-auto flex flex-col gap-1 text-[14px]">
          <HelpButton className="mb-3 justify-center" />
          <FeedbackButton label />
          {isAdmin && <Link href="/admin" className="rounded-xl px-3 py-2 text-ink-soft hover:bg-beige">{tr("Admin")}</Link>}
          <button onClick={async () => { await storeLogout(); await logout(); router.replace("/"); }} className="rounded-xl px-3 py-2 text-start text-ink-soft hover:bg-beige">{tr("Sign out")}</button>
        </div>
      </aside>
      <div className="flex min-h-dvh flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between bg-background/95 px-4 pb-2 pt-[max(env(safe-area-inset-top),10px)] backdrop-blur lg:hidden">
          <Logo sub={false} />
          <div className="flex items-center gap-1">
            <HelpButton />
            <FeedbackButton />
            <Link href="/more" aria-label={tr("More: other features and settings")} aria-current={inMore ? "page" : undefined}
              className={cx("grid h-11 w-11 place-items-center rounded-full", inMore ? "bg-selected text-ink" : "text-ink-soft hover:bg-beige")}>
              <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="5.5" cy="12" r="1.7" /><circle cx="12" cy="12" r="1.7" /><circle cx="18.5" cy="12" r="1.7" /></svg>
            </Link>
          </div>
        </header>
        <main id="main" className={cx("mx-auto w-full flex-1 px-4 pb-28 pt-2 sm:px-8 lg:pb-12 lg:pt-8", wide ? "max-w-5xl" : "max-w-2xl")}>
          {parent && <Link href={parent.href} className="mb-1 inline-flex min-h-11 items-center gap-1 text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span> {tr(parent.label)}</Link>}
          {inMore && !under("/more") && <Link href="/more" className="mb-1 inline-flex min-h-11 items-center gap-1 text-[15px] text-sage"><span aria-hidden="true" className="rtl-flip">‹</span>{" "}{tr("More")}</Link>}
          {children}
        </main>
        <ReminderBanner />
        <nav aria-label={tr("Main mobile")} className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-background/97 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
          {TABS.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={cx("flex min-h-[60px] flex-col items-center justify-center gap-0.5 pb-2 pt-2 text-[12px]", active(n.href) ? "font-semibold text-ink" : "text-muted")}>
              <span className={cx("grid h-8 w-14 place-items-center rounded-full", active(n.href) && "bg-selected")}><Icon name={n.icon} /></span>{tr(n.label)}
            </Link>
          ))}
        </nav>
      </div>
    </div>
  );
}
