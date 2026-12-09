"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth, useRequireAuth } from "@/lib/auth";
import { cx, Loading } from "./ui";

const NAV = [
  { href: "/dashboard", label: "Today" },
  { href: "/check-in", label: "Check-in" },
  { href: "/programmes", label: "Programme" },
  { href: "/assessments", label: "Assessments" },
  { href: "/companion", label: "Companion" },
  { href: "/journal", label: "Journal" },
  { href: "/progress", label: "Progress" },
  { href: "/library", label: "Library" },
];
const MOBILE_NAV = ["/dashboard", "/check-in", "/programmes", "/companion", "/journal"];

export function Logo({ className }: { className?: string }) {
  return (
    <Link href="/" className={cx("flex items-center gap-2 text-ink", className)} aria-label="Project Elevate home">
      <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true">
        <circle cx="16" cy="16" r="15" fill="none" stroke="currentColor" strokeWidth="1.5" />
        <path d="M8 21 L16 9 L24 21" fill="none" stroke="#4f6b58" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
        <path d="M12 21 h8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
      <span className="font-display text-lg tracking-tight">Elevate</span>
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

export function AppShell({ children, roles, allowOnboarding }: { children: React.ReactNode; roles?: ("user" | "clinical_admin" | "admin")[]; allowOnboarding?: boolean }) {
  const { ready, user } = useRequireAuth({ roles, allowOnboarding });
  const { logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  if (!ready) return <Loading />;
  const isAdmin = user?.role === "admin" || user?.role === "clinical_admin";
  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[240px_1fr]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-paper focus:px-3 focus:py-2">Skip to content</a>
      <aside className="hidden border-r border-line bg-ivory px-5 py-6 lg:flex lg:flex-col lg:gap-8 lg:sticky lg:top-0 lg:h-dvh">
        <Logo />
        <nav aria-label="Main" className="flex flex-col gap-1">
          {NAV.map((n) => (
            <Link key={n.href} href={n.href} aria-current={path.startsWith(n.href) ? "page" : undefined}
              className={cx("rounded-xl px-3 py-2 text-[15px] transition-colors", path.startsWith(n.href) ? "bg-beige text-ink font-medium" : "text-ink-soft hover:bg-beige/60")}>
              {n.label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto flex flex-col gap-1 text-sm">
          <HelpButton className="mb-3 justify-center" />
          {isAdmin && <Link href="/admin" className="rounded-xl px-3 py-2 text-ink-soft hover:bg-beige/60">Admin</Link>}
          <Link href="/billing" className="rounded-xl px-3 py-2 text-ink-soft hover:bg-beige/60">Plan & billing</Link>
          <Link href="/settings" className="rounded-xl px-3 py-2 text-ink-soft hover:bg-beige/60">Settings & privacy</Link>
          <button onClick={async () => { await logout(); router.replace("/"); }} className="rounded-xl px-3 py-2 text-left text-ink-soft hover:bg-beige/60">Sign out</button>
        </div>
      </aside>
      <div className="flex min-h-dvh flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-ivory/90 px-4 py-3 backdrop-blur lg:hidden">
          <Logo />
          <div className="flex items-center gap-2">
            <HelpButton className="px-3 py-1.5 text-xs" />
            <Link href="/settings" aria-label="Settings" className="rounded-full p-2 text-ink-soft hover:bg-beige">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><circle cx="12" cy="8" r="4" /><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" /></svg>
            </Link>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-5xl flex-1 px-4 pb-28 pt-8 sm:px-8 lg:pb-12">{children}</main>
        <nav aria-label="Main mobile" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-ivory/95 pb-[env(safe-area-inset-bottom)] backdrop-blur lg:hidden">
          {NAV.filter((n) => MOBILE_NAV.includes(n.href)).map((n) => (
            <Link key={n.href} href={n.href} aria-current={path.startsWith(n.href) ? "page" : undefined}
              className={cx("flex flex-col items-center py-3 text-xs", path.startsWith(n.href) ? "text-ink font-medium" : "text-muted")}>
              <span className={cx("mb-1 h-1 w-1 rounded-full", path.startsWith(n.href) ? "bg-sage" : "bg-transparent")} />
              {n.label}
            </Link>
          ))}
        </nav>
      </div>
    </div>
  );
}
