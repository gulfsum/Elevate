"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppShell, MORE_GROUPS } from "@/components/AppShell";
import { ThemePicker } from "@/components/ThemePicker";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { PageHeader } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { useBeta } from "@/lib/beta";
import { storeLogout } from "@/lib/purchases";
import { FeedbackButton } from "@/components/Feedback";

export default function More() {
  return <AppShell><MoreInner /></AppShell>;
}

function MoreInner() {
  const { logout, user } = useAuth();
  const router = useRouter();
  const beta = useBeta();
  return (
    <div className="flex flex-col gap-6 pb-4">
      <PageHeader title={tr("More")} subtitle={tr("Everything else in EUNOIA. Your five main places are always at the bottom of the screen.")} />
      <div className="flex items-center justify-between rounded-[1.25rem] bg-surface px-4 py-3">
        <span><span className="block text-[16px] text-ink">{tr("Help shape EUNOIA")}</span><span className="block text-[14px] text-muted">{tr("Tell us what's working and what isn't")}</span></span>
        <FeedbackButton />
      </div>
      {MORE_GROUPS.map((g) => (
        <section key={g.title} aria-labelledby={`g-${g.title}`}>
          <h2 id={`g-${g.title}`} className="font-sans mb-2 px-1 text-[14px] font-semibold text-ink-soft">{tr(g.title)}</h2>
          <ul className="overflow-hidden rounded-[1.25rem] bg-surface">
            {g.items.filter((m) => m.href !== "/twin" || beta?.twin).map((m) => (
              <li key={m.href} className="border-t border-line first:border-t-0">
                <Link href={m.href} className="flex min-h-14 items-center justify-between gap-3 px-4 py-3 hover:bg-beige">
                  <span><span className="block text-[16px] text-ink">{tr(m.label)}</span><span className="block text-[14px] text-muted">{tr(m.hint)}</span></span>
                  <span aria-hidden="true" className="rtl-flip text-muted">›</span>
                </Link>
              </li>
            ))}
            {g.title === "Account" && (user?.role === "admin" || user?.role === "clinical_admin") && (
              <li className="border-t border-line"><Link href="/admin" className="flex min-h-14 items-center px-4 hover:bg-beige">{tr("Admin")}</Link></li>)}
          </ul>
          {g.title === "Account" && (
            <div className="mt-4 px-1">
              <p className="mb-2 text-[14px] font-semibold text-ink-soft">{tr("Appearance")}</p>
              <ThemePicker />
              <p className="mb-2 mt-5 text-[14px] font-semibold text-ink-soft">{tr("Language")}</p>
              <LanguageSwitch />
            </div>
          )}
        </section>
      ))}
      <button onClick={async () => { await storeLogout(); await logout(); router.replace("/"); }} className="min-h-12 w-full rounded-full border border-border-strong text-[15px] text-ink-soft">{tr("Sign out")}</button>
    </div>
  );
}
