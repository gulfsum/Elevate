"use client";
import { t as tr } from "@/lib/i18n";
import Link from "next/link";
import { forwardRef, useEffect, useRef } from "react";
import { createPortal } from "react-dom";

/* EUNOIA component kit (3.0). Every component reads the semantic colour tokens in globals.css,
   so light and dark themes come for free. One look per action: primary, secondary, quiet. */

export function cx(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "lg";
type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: Size; loading?: boolean; full?: boolean };

const variants: Record<Variant, string> = {
  primary: "bg-primary text-primary-foreground hover:bg-primary-hover",
  secondary: "bg-surface text-ink border border-border-strong hover:bg-surface-secondary",
  ghost: "text-sage hover:bg-surface-secondary",
  danger: "bg-alert text-paper hover:opacity-90",
};
const sizes: Record<Size, string> = { sm: "min-h-10 px-4 text-[14px]", md: "min-h-12 px-5 text-[15px]", lg: "min-h-14 px-7 text-[16px]" };
const base = "inline-flex items-center justify-center gap-2 rounded-full font-medium transition-colors text-center";

export const Button = forwardRef<HTMLButtonElement, BtnProps>(function Button(
  { variant = "primary", size = "md", loading, full, className, children, disabled, type = "button", ...rest }, ref) {
  return (
    <button ref={ref} type={type} disabled={disabled || loading} aria-busy={loading || undefined}
      className={cx(base, "disabled:cursor-not-allowed disabled:opacity-50", variants[variant], sizes[size], full && "w-full", className)} {...rest}>
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
});

export function ButtonLink({ href, variant = "primary", size = "md", full, className, children, ...rest }:
  { href: string; variant?: Variant; size?: Size; full?: boolean; className?: string; children: React.ReactNode } & Omit<React.AnchorHTMLAttributes<HTMLAnchorElement>, "href">) {
  return <Link href={href} className={cx(base, variants[variant], sizes[size], full && "w-full", className)} {...rest}>{children}</Link>;
}

/** A small text action with a comfortable 44px tap area. */
export function TextLink({ href, onClick, children, className, tone = "primary" }: { href?: string; onClick?: () => void; children: React.ReactNode; className?: string; tone?: "primary" | "muted" }) {
  const cls = cx("inline-flex min-h-11 items-center gap-1 text-[15px] font-medium underline-offset-4 hover:underline", tone === "primary" ? "text-sage" : "text-muted", className);
  return href ? <Link href={href} className={cls}>{children}</Link> : <button type="button" onClick={onClick} className={cls}>{children}</button>;
}

const tones = {
  surface: "bg-surface",
  quiet: "bg-surface-secondary",
  programme: "bg-programme",
  reflection: "bg-reflection",
  editorial: "bg-editorial text-on-editorial",
  outline: "border border-line bg-transparent",
};
export function Card({ className, children, tone = "surface", as: As = "section", ...rest }: React.HTMLAttributes<HTMLElement> & { as?: any; tone?: keyof typeof tones }) {
  return <As className={cx("rounded-[1.25rem] p-5", tones[tone], className)} {...rest}>{children}</As>;
}

/** Screen title. Compact on purpose: the screen's main action should sit above the fold. */
export function PageHeader({ title, subtitle, action, eyebrow }: { title: string; subtitle?: React.ReactNode; action?: React.ReactNode; eyebrow?: string }) {
  return (
    <header className="mb-5 flex items-start justify-between gap-4 pt-1">
      <div className="min-w-0">
        {eyebrow && <p className="mb-1 text-[13px] font-medium text-muted">{eyebrow}</p>}
        <h1 className="text-[28px] leading-tight text-ink">{title}</h1>
        {subtitle && <p className="mt-1 text-[15px] leading-relaxed text-ink-soft">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </header>
  );
}

export function SectionHeading({ children, action, id }: { children: React.ReactNode; action?: React.ReactNode; id?: string }) {
  return (
    <div className="mb-2 flex min-h-11 items-center justify-between gap-3 px-1">
      <h2 id={id} className="font-sans text-[16px] font-semibold text-ink">{children}</h2>
      {action}
    </div>
  );
}

export function Field({ label, hint, error, children, htmlFor }: { label: string; hint?: string; error?: string; children: React.ReactNode; htmlFor?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={htmlFor} className="text-[15px] font-medium text-ink">{label}</label>
      {children}
      {hint && !error && <p className="text-[13px] text-muted">{hint}</p>}
      {error && <p role="alert" className="text-[13px] text-alert">{error}</p>}
    </div>
  );
}

const inputCls = "w-full rounded-xl border border-border-strong bg-surface px-4 py-3 text-[16px] text-ink placeholder:text-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/30";
export const Input = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(function Input({ className, ...p }, ref) {
  return <input ref={ref} className={cx(inputCls, className)} {...p} />;
});
export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea({ className, ...p }, ref) {
  return <textarea ref={ref} className={cx(inputCls, "min-h-28 leading-relaxed", className)} {...p} />;
});
export function Select({ className, ...p }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cx(inputCls, "appearance-none", className)} {...p} />;
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "sage" | "amber" | "alert"; children: React.ReactNode }) {
  const t = { neutral: "bg-beige text-ink-soft", sage: "bg-selected text-ink", amber: "bg-amber-soft text-amber", alert: "bg-alert-soft text-alert" }[tone];
  return <span className={cx("inline-flex items-center rounded-full px-2.5 py-0.5 text-[13px] font-medium", t)}>{children}</span>;
}

export function Spinner({ className }: { className?: string }) {
  return <span role="status" aria-label={tr("Loading")} className={cx("inline-block animate-spin rounded-full border-2 border-current border-r-transparent", className || "h-5 w-5")} />;
}

/** Quiet loading state: a few soft placeholder blocks rather than a long spinner. */
export function Loading({ label = tr("Loading") }: { label?: string }) {
  return (
    <div className="flex flex-col gap-3 py-6" role="status" aria-live="polite">
      <span className="sr-only">{label}…</span>
      <div className="h-7 w-2/3 animate-pulse rounded-lg bg-beige" />
      <div className="h-28 animate-pulse rounded-[1.25rem] bg-beige" />
      <div className="h-20 animate-pulse rounded-[1.25rem] bg-beige/70" />
    </div>
  );
}

export function Notice({ tone = "neutral", title, children }: { tone?: "neutral" | "sage" | "amber" | "alert"; title?: string; children: React.ReactNode }) {
  const t = { neutral: "bg-beige", sage: "bg-selected", amber: "bg-amber-soft", alert: "bg-alert-soft" }[tone];
  return (
    <div className={cx("rounded-2xl px-4 py-3 text-[15px] leading-relaxed text-ink-soft", t)} role={tone === "alert" ? "alert" : undefined}>
      {title && <p className="mb-0.5 font-medium text-ink">{title}</p>}
      {children}
    </div>
  );
}

export function ErrorText({ error }: { error: string | null | undefined }) {
  if (!error) return null;
  return <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-[15px] text-alert">{error}</p>;
}

/** When something couldn't load: say so plainly and offer one way forward. */
export function ErrorState({ message = tr("We couldn't load this right now."), onRetry }: { message?: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="flex flex-col items-center gap-3 rounded-[1.25rem] bg-beige px-6 py-10 text-center">
      <p className="text-[16px] text-ink">{message}</p>
      <p className="text-[14px] text-muted">{tr("Your information is safe. Please check your connection and try again.")}</p>
      {onRetry && <Button variant="secondary" size="sm" onClick={onRetry}>{tr("Try again")}</Button>}
    </div>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-[1.25rem] border border-dashed border-border-strong/60 px-6 py-10 text-center">
      <p className="font-display text-[20px] text-ink">{title}</p>
      {children && <p className="mt-2 max-w-md text-[15px] text-muted">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

/** Accessible 1-10 scale as a radio group. */
export function Scale({ label, value, onChange, low, high, name }: { label: string; value: number | null; onChange: (v: number) => void; low: string; high: string; name: string }) {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-[15px] font-medium text-ink">{label}</legend>
      <div className="grid grid-cols-10 gap-1" role="radiogroup" aria-label={label}>
        {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
          <label key={n} className={cx("flex h-11 cursor-pointer items-center justify-center rounded-lg border text-[15px] transition-colors",
            value === n ? "border-primary bg-primary text-primary-foreground" : "border-border-strong bg-paper text-ink-soft hover:bg-beige")}>
            <input type="radio" className="sr-only" name={name} value={n} checked={value === n} onChange={() => onChange(n)} aria-label={`${label} ${n} of 10`} />
            {n}
          </label>
        ))}
      </div>
      <div className="flex justify-between text-[13px] text-muted"><span>{low}</span><span>{high}</span></div>
    </fieldset>
  );
}

/** Toggle chip. Selection is shown by a tick and a border as well as colour. */
export function Chip({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" aria-pressed={selected} onClick={onClick}
      className={cx("inline-flex min-h-10 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border px-4 text-[14px] transition-colors",
        selected ? "border-primary bg-selected text-ink" : "border-border-strong/70 bg-paper text-ink-soft hover:bg-beige")}>
      {selected && <span aria-hidden="true">✓</span>}{children}
    </button>
  );
}

export function ProgressBar({ value, max, label, className }: { value: number; max: number; label: string; className?: string }) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return (
    <div className={cx("h-2 w-full overflow-hidden rounded-full bg-beige", className)} role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-full rounded-full bg-primary" style={{ width: `${Math.max(pct, value > 0 ? 3 : 0)}%` }} />
    </div>
  );
}

/** A disclosure for secondary content. Native <details>, so it works with keyboards and screen readers. */
export function Disclosure({ summary, children, className, defaultOpen }: { summary: React.ReactNode; children: React.ReactNode; className?: string; defaultOpen?: boolean }) {
  return (
    <details className={cx("group rounded-2xl bg-surface", className)} open={defaultOpen}>
      <summary className="flex min-h-12 cursor-pointer list-none items-center justify-between gap-3 px-4 text-[15px] text-ink [&::-webkit-details-marker]:hidden">
        <span>{summary}</span><span aria-hidden="true" className="rtl-flip text-muted transition-transform group-open:rotate-90">›</span>
      </summary>
      <div className="px-4 pb-4">{children}</div>
    </details>
  );
}

/** Bottom sheet on phones, centred panel on larger screens. Escape or the backdrop closes it; focus returns to the opener. */
export function Sheet({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: React.ReactNode }) {
  const panel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const opener = document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", key);
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.removeEventListener("keydown", key); document.body.style.overflow = prev; opener?.focus?.(); };
  }, [open, onClose]);
  if (!open) return null;
  // Rendered at the end of <body>: a sheet opened from the (blurred) header would otherwise be clipped to it.
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center">
      <button aria-label={tr("Close")} className="absolute inset-0 bg-[#0d1712]/40" onClick={onClose} tabIndex={-1} />
      <div ref={panel} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}
        className="fade-in relative max-h-[85dvh] w-full max-w-lg overflow-y-auto rounded-t-[1.5rem] bg-background px-5 pb-[max(env(safe-area-inset-bottom),20px)] pt-3 outline-none sm:rounded-[1.5rem]">
        <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-border-strong/50 sm:hidden" aria-hidden="true" />
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-sans text-[17px] font-semibold text-ink">{title}</h2>
          <button onClick={onClose} className="min-h-11 rounded-full px-3 text-[15px] text-sage">{tr("Done")}</button>
        </div>
        {children}
      </div>
    </div>,
    document.body,
  );
}
