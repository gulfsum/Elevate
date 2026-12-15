"use client";
import { Fragment, useEffect } from "react";
import { applyLocale, useLocale } from "@/lib/i18n";

/** Re-renders the whole app in the new language (and direction) when it changes. Language changes are rare,
 *  so a clean remount is simpler and safer than threading the language through every component. */
export function LocaleRoot({ children }: { children: React.ReactNode }) {
  const l = useLocale();
  useEffect(() => applyLocale(l), [l]);
  return <Fragment key={l}>{children}</Fragment>;
}
