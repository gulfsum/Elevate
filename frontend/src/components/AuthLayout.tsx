"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { Logo } from "./AppShell";
import { LanguageLink } from "./LanguageSwitch";

export function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <div className="flex min-h-dvh flex-col items-center px-5 py-6">
      <div className="w-full max-w-md">
        <div className="mb-14 flex items-center justify-between"><Logo /><div className="flex items-center gap-1"><LanguageLink /><Link href="/help" className="inline-flex min-h-11 items-center px-1 text-sm text-alert">{tr("Get help now")}</Link></div></div>
        <h1 className="mb-2 text-4xl text-ink">{title}</h1>
        <p className="mb-8 text-ink-soft">{subtitle}</p>
        {children}
      </div>
    </div>
  );
}
