"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth, useRequireAuth } from "@/lib/auth";
import { cx, Loading } from "./ui";

const I = {
  today: <path d="M4 11.5 12 5l8 6.5V20a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z" />,
  program: <><path d="M5 19c2-6 5-10 14-14" /><circle cx="5" cy="19" r="1.6" /><circle cx="11.5" cy="11" r="1.6" /><circle cx="19" cy="5" r="1.6" /></>,
  companion: <path d="M12 4c4.4 0 8 3 8 6.8s-3.6 6.7-8 6.7c-.9 0-1.8-.1-2.6-.3L5 19l1-3.4C4.8 14.4 4 12.7 4 10.8 4 7 7.6 4 12 4z" />,
  journal: <><rect x="5" y="3.5" width="14" height="17" rx="2" /><path d="M9 3.5v17M12 8h4M12 11h4" /></>,
  progress: <><path d="M4 20h16" /><path d="M7 16v-4M11 16V8M15 16v-6M19 16V5" /></>,
};
function Icon({ name }: { name: keyof typeof I }) {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{I[name]}</svg>;
}

export const TABS = [
  { href: "/dashboard", label: "Home", icon: "today" as const },
  { href: "/programmes", label: "Program", icon: "program" as const },
  { href: "/companion", label: "Companion", icon: "companion" as const },
  { href: "/journal", label: "Journal", icon: "journal" as const },
  { href: "/progress", label: "Progress", icon: "progress" as const },
];

// Everything else lives one tap away, under More.
export const MORE = [
  { href: "/soundtrack", label: "Your Soundtrack", hint: "Music for wherever your mind is" },
  { href: "/comfort", label: "My Comfort List", hint: "Little things that make life lighter" },
  { href: "/letters", label: "A Letter to Myself", hint: "Look how far you've come" },
  { href: "/wrapped", label: "EUNOIA Wrapped", hint: "Another month of being you" },
  { href: "/twin", label: "EUNOIA Twin", hint: "Someone nearby shares your vibe" },
  { href: "/thoughts", label: "Daily Thoughts", hint: "History and favourites" },
  { href: "/assessments", label: "Check-ups", hint: "Recognised questionnaires" },
  { href: "/library", label: "Library", hint: "Short reads and exercises" },
  { href: "/wellness", label: "Women's Wellness", hint: "Optional cycle tracking" },
  { href: "/settings", label: "Settings & privacy", hint: "Notifications, preferences, your data" },
  { href: "/billing", label: "Plan", hint: "Your subscription" },
];

export function Logo({ className, sub = true }: { className?: string; sub?: boolean }) {
  return (
    <Link href="/" className={cx("flex flex-col leading-none text-ink", className)} aria-label="EUNOIA home">
      <span className="font-display text-[22px] tracking-[0.18em]">EUNOIA</span>
      {sub && <span className="mt-1 text-[9px] uppercase tracking-[0.32em] text-muted">Elevate Project</span>}
    </Link>
  );
}

export function HelpButton({ className }: { className?: string }) {
  return (
    <Link href="/help" className={cx("inline-flex shrink-0 items-center gap-2 whitespace-nowrap rounded-full border border-alert/30 bg-alert-soft px-4 py-2 text-sm font-medium text-alert hover:bg-alert-soft/70", className)}>
      <span aria-hidden="true">●</span> Get help now
    </Link>
  );
}

export function AppShell({ children, roles, allowOnboarding, wide }: { children: React.ReactNode; roles?: ("user" | "clinical_admin" | "admin")[]; allowOnboarding?: boolean; wide?: boolean }) {
  const { ready, user } = useRequireAuth({ roles, allowOnboarding });
  const { logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  if (!ready) return <Loading />;
  const isAdmin = user?.role === "admin" || user?.role === "clinical_admin";
  const active = (h: string) => path === h || path.startsWith(h + "/");
  const inMore = MORE.some((m) => active(m.href)) || active("/more");
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[250px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-paper focus:px-3 focus:py-2">Skip to content</a>
      <aside className="hidden border-r border-line bg-ivory px-5 py-6 lg:flex lg:flex-col lg:gap-7 lg:sticky lg:top-0 lg:h-dvh lg:overflow-y-auto">
        <Logo />
        <nav aria-label="Main" className="flex flex-col gap-1">
          {TABS.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={cx("flex items-center gap-3 rounded-xl px-3 py-2 text-[15px] transition-colors", active(n.href) ? "bg-beige text-ink font-medium" : "text-ink-soft hover:bg-beige/60")}>
              <Icon name={n.icon} />{n.label}
            </Link>
          ))}
        </nav>
        <nav aria-label="More" className="flex flex-col gap-0.5 text-sm">
          <p className="px-3 pb-1 text-[11px] uppercase tracking-[0.16em] text-muted">More</p>
          {MORE.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={cx("rounded-xl px-3 py-1.5", active(n.href) ? "bg-beige text-ink" : "text-ink-soft hover:bg-beige/60")}>{n.label}</Link>
          ))}
        </nav>
        <div className="mt-auto flex flex-col gap-1 text-sm">
          <HelpButton className="mb-3 justify-center" />
          {isAdmin && <Link href="/admin" className="rounded-xl px-3 py-2 text-ink-soft hover:bg-beige/60">Admin</Link>}
          <button onClick={async () => { await logout(); router.replace("/"); }} className="rounded-xl px-3 py-2 text-left text-ink-soft hover:bg-beige/60">Sign out</button>
        </div>
      </aside>
      <div className="flex min-h-dvh flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between bg-ivory/90 px-5 pb-2 pt-[max(env(safe-area-inset-top),12px)] backdrop-blur lg:hidden">
          <Logo sub={false} />
          <div className="flex items-center gap-2">
            <HelpButton className="px-3 py-1.5 text-xs" />
            <Link href="/more" aria-label="More" aria-current={inMore ? "page" : undefined}
              className={cx("rounded-full p-2 hover:bg-beige", inMore ? "bg-beige text-ink" : "text-ink-soft")}>
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true"><path d="M5 7h14M5 12h14M5 17h9" /></svg>
            </Link>
          </div>
        </header>
        <main id="main" className={cx("mx-auto w-full flex-1 px-4 pb-28 pt-4 sm:px-8 lg:pb-12 lg:pt-8", wide ? "max-w-5xl" : "max-w-3xl")}>{children}</main>
        <nav aria-label="Main mobile" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-ivory/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
          {TABS.map((n) => (
            <Link key={n.href} href={n.href} aria-current={active(n.href) ? "page" : undefined}
              className={cx("relative flex min-h-[56px] flex-col items-center justify-center gap-1 pb-2.5 pt-3 text-[11.5px] transition-colors", active(n.href) ? "text-ink font-medium" : "text-muted")}>
              <span aria-hidden="true" className={cx("absolute top-0 h-[3px] w-8 rounded-b-full bg-sage transition-opacity", active(n.href) ? "opacity-100" : "opacity-0")} />
              <span className={cx("rounded-full px-3 py-0.5 transition-colors", active(n.href) && "bg-beige")}><Icon name={n.icon} /></span>{n.label}
            </Link>
          ))}
        </nav>
      </div>
    </div>
  );
}
