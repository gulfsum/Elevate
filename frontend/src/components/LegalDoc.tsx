"use client";
// Client component so it follows the language chosen in the app (static export renders server components once, in English).
import Link from "next/link";
import { t as tr, useLocale } from "@/lib/i18n";
import { UPDATED } from "@/content/legal";

const SUPPORT = process.env.NEXT_PUBLIC_SUPPORT_EMAIL || "";

export function LegalDoc({ doc }: { doc: Record<"en" | "ar", { title: string; intro: string; sections: { h: string; p: string[] }[] }> }) {
  const d = doc[useLocale()];
  const fill = (s: string) => s.replaceAll("{support}", SUPPORT || tr("Send feedback in the app"));
  return (
    <main className="mx-auto max-w-2xl px-5 py-12">
      <Link href="/" className="text-sm text-muted underline">{tr("Back")}</Link>
      <h1 className="mb-2 mt-6 text-4xl">{d.title}</h1>
      <p className="mb-8 text-sm text-muted">{tr("Last updated {date}", { date: tr(UPDATED) })}</p>
      <p className="mb-8 text-[17px] leading-relaxed text-ink">{d.intro}</p>
      {d.sections.map((s) => (
        <section key={s.h} className="mb-7">
          <h2 className="mb-2 font-sans text-[18px] font-semibold text-ink">{s.h}</h2>
          {s.p.map((p) => <p key={p} className="mb-2 leading-relaxed text-ink-soft">{fill(p)}</p>)}
        </section>
      ))}
    </main>
  );
}
