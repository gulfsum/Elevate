"use client";
import { patch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { LOCALES, setLocale, t as tr, useLocale, type Locale } from "@/lib/i18n";
import { cx } from "./ui";

/** English | العربية. Each option is written in its own language so anyone can find theirs. */
export function LanguageSwitch({ className, save = true }: { className?: string; save?: boolean }) {
  const l = useLocale();
  const { user } = useAuth();
  async function pick(k: Locale) {
    if (k === l) return;
    // Save on the account first, so server-written text (thoughts, replies, sessions) comes back in this language.
    if (save && user?.onboarding_completed) await patch("/users/me", { language: k }).catch(() => null);
    setLocale(k);
  }
  return (
    <div role="radiogroup" aria-label={tr("Language")} className={cx("grid grid-cols-2 gap-1 rounded-full bg-beige p-1", className)}>
      {LOCALES.map((o) => (
        <button key={o.key} role="radio" aria-checked={l === o.key} lang={o.key} onClick={() => pick(o.key)}
          className={cx("min-h-11 rounded-full px-3 text-[15px] leading-tight", l === o.key ? "bg-surface font-semibold text-ink shadow-sm" : "text-ink-soft")}>{o.native}</button>
      ))}
    </div>
  );
}

/** A small header link that offers the other language, written in that language ("العربية" / "English"). */
export function LanguageLink({ className }: { className?: string }) {
  const l = useLocale();
  const other = LOCALES.find((o) => o.key !== l)!;
  return (
    <button type="button" lang={other.key} onClick={() => setLocale(other.key)} aria-label={tr("Change language to {lang}", { lang: other.native })}
      className={cx("inline-flex min-h-11 items-center rounded-full px-3 text-[15px] text-ink-soft hover:bg-beige", className)}>{other.native}</button>
  );
}
