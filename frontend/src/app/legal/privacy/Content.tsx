"use client";
// Client component so it follows the language chosen in the app (static export renders server components once, in English).
import { t as tr } from "@/lib/i18n";
import Link from "next/link";


export default function Content() {
  return (
    <main className="mx-auto max-w-2xl px-5 py-12">
      <Link href="/" className="text-sm text-muted underline">{tr("Back")}</Link>
      <h1 className="mb-4 mt-6 text-4xl">{tr("Privacy Policy")}</h1>
      <p className="mb-6 rounded-xl bg-amber-soft px-4 py-3 text-sm text-amber">{tr("Draft placeholder. This document must be written and reviewed by qualified legal counsel (UAE PDPL, GDPR where applicable, health-data rules) before launch.")}</p>
      <p className="leading-relaxed text-ink-soft">{tr("EUNOIA (Elevate Project) supports mental wellbeing. It is not a medical device, does not provide diagnosis or treatment, and is not an emergency service.")}</p>
    </main>
  );
}
