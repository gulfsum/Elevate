/**
 * Languages: English (default) and Arabic (right to left).
 *
 * Strings are written in English in the code and wrapped in t("..."). The English text is the key, and
 * src/locales/ar.ts holds the Arabic for each one (tests/i18n.test.ts checks that every key has an entry).
 * Placeholders use {name}: t("Week {n} of {total}", { n: 2, total: 6 }).
 *
 * The choice is stored on this device and, once signed in, on the account (profile.language), so content the
 * server writes (Daily Thoughts, check-in replies, sessions) comes back in the same language.
 */
import { useCallback, useSyncExternalStore } from "react";
import { AR } from "@/locales/ar";

export type Locale = "en" | "ar";
export const LOCALES: { key: Locale; label: string; native: string }[] = [
  { key: "en", label: "English", native: "English" },
  { key: "ar", label: "Arabic", native: "العربية" },
];
import { LANG_KEY as KEY } from "./lang-boot";
export { LANG_BOOT } from "./lang-boot";
const subs = new Set<() => void>();
// Starts in English so the first render matches the server's HTML (otherwise React reports a hydration mismatch
// and redraws the page). LocaleRoot switches to the saved language before the first paint.
let current: Locale = "en";

/** Switch to the language saved on this device. Called once, before the first paint. */
export function loadSavedLocale() {
  const l = read();
  if (l !== current) {
    current = l;
    applyLocale(l);
    subs.forEach((f) => f());
  }
}

function read(): Locale {
  try {
    const v = localStorage.getItem(KEY);
    if (v === "ar" || v === "en") return v;
  } catch { /* private mode or server */ }
  return "en";
}

export const isRtl = (l: Locale = current) => l === "ar";
export function getLocale(): Locale {
  return current;
}

export function applyLocale(l: Locale = current) {
  if (typeof document === "undefined") return;
  document.documentElement.lang = l;
  document.documentElement.dir = isRtl(l) ? "rtl" : "ltr";
}

export function setLocale(l: Locale) {
  if (l === current) return;
  current = l;
  try { localStorage.setItem(KEY, l); } catch { /* applies for this visit */ }
  applyLocale(l);
  subs.forEach((f) => f());
}

/** Runs before first paint (inlined in <head>) so Arabic never flashes left to right. */

function subscribe(f: () => void) {
  subs.add(f);
  return () => { subs.delete(f); };
}
export function useLocale(): Locale {
  return useSyncExternalStore(subscribe, () => current, () => "en");
}

function fill(s: string, vars?: Record<string, string | number | null | undefined>) {
  if (!vars) return s;
  return s.replace(/\{(\w+)\}/g, (m, k) => (vars[k] === undefined || vars[k] === null ? m : String(vars[k])));
}

/** Translate an English source string. Unknown strings fall back to English, never to a blank. */
export function t(s: string, vars?: Record<string, string | number | null | undefined>, l: Locale = current): string {
  return fill(l === "ar" ? AR[s] ?? s : s, vars);
}

/** The hook components use, so they re-render when the language changes. */
export function useT() {
  const l = useLocale();
  return useCallback((s: string, vars?: Record<string, string | number | null | undefined>) => t(s, vars, l), [l]);
}

/** Dates and times in the current language (Western digits, as is usual in the UAE). */
export function fmtDate(d: Date | string, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "long" }, l: Locale = current) {
  const date = typeof d === "string" ? new Date(d) : d;
  return date.toLocaleDateString(l === "ar" ? "ar-AE-u-nu-latn" : "en-GB", opts);
}
export function fmtTime(hhmm: string, l: Locale = current) {
  const [h, m] = hhmm.split(":").map(Number);
  const d = new Date(2000, 0, 1, h, m);
  return d.toLocaleTimeString(l === "ar" ? "ar-AE-u-nu-latn" : "en-US", { hour: "numeric", minute: "2-digit", hour12: true });
}

/** Quotation marks that suit the text: «Arabic» and “English”. */
export const quote = (s: string) => (/[؀-ۿ]/.test(s) ? `«${s}»` : `“${s}”`);
