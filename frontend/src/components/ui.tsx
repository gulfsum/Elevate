"use client";
import Link from "next/link";
import { forwardRef } from "react";

export function cx(...c: (string | false | null | undefined)[]) {
  return c.filter(Boolean).join(" ");
}

type BtnProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "ghost" | "danger"; size?: "sm" | "md" | "lg"; loading?: boolean };

const variants = {
  primary: "bg-ink text-ivory hover:bg-ink-soft",
  secondary: "bg-paper text-ink border border-line hover:border-sage",
  ghost: "text-ink hover:bg-beige",
  danger: "bg-alert text-[#2a0f0b] hover:opacity-90",
};
const sizes = { sm: "h-9 px-3 text-sm", md: "h-11 px-5 text-[15px]", lg: "h-13 px-7 text-base" };

export const Button = forwardRef<HTMLButtonElement, BtnProps>(function Button(
  { variant = "primary", size = "md", loading, className, children, disabled, ...rest }, ref) {
  return (
    <button ref={ref} disabled={disabled || loading} aria-busy={loading || undefined}
      className={cx("inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed",
        variants[variant], sizes[size], className)} {...rest}>
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
});

export function ButtonLink({ href, variant = "primary", size = "md", className, children }:
  { href: string; variant?: keyof typeof variants; size?: keyof typeof sizes; className?: string; children: React.ReactNode }) {
  return (
    <Link href={href} className={cx("inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-medium transition-colors", variants[variant], sizes[size], className)}>
      {children}
    </Link>
  );
}

export function Card({ className, children, as: As = "section", ...rest }: React.HTMLAttributes<HTMLElement> & { as?: any }) {
  return <As className={cx("rounded-[1.25rem] border border-line bg-paper p-5 sm:p-6", className)} {...rest}>{children}</As>;
}

export function PageHeader({ eyebrow, title, subtitle, action }: { eyebrow?: string; title: string; subtitle?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <header className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        {eyebrow && <p className="mb-2 text-xs font-medium uppercase tracking-[0.14em] text-sage">{eyebrow}</p>}
        <h1 className="text-3xl text-ink sm:text-4xl">{title}</h1>
        {subtitle && <p className="mt-2 max-w-2xl text-muted">{subtitle}</p>}
      </div>
      {action}
    </header>
  );
}

export function Field({ label, hint, error, children, htmlFor }: { label: string; hint?: string; error?: string; children: React.ReactNode; htmlFor?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={htmlFor} className="text-sm font-medium text-ink">{label}</label>
      {children}
      {hint && !error && <p className="text-xs text-muted">{hint}</p>}
      {error && <p role="alert" className="text-xs text-alert">{error}</p>}
    </div>
  );
}

const inputCls = "w-full rounded-xl border border-line bg-paper px-4 py-3 text-[15px] text-ink placeholder:text-muted/70 focus:border-sage focus:outline-none";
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
  const t = { neutral: "bg-beige text-ink-soft", sage: "bg-sage-soft text-sage-deep", amber: "bg-amber-soft text-amber", alert: "bg-alert-soft text-alert" }[tone];
  return <span className={cx("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", t)}>{children}</span>;
}

export function Spinner({ className }: { className?: string }) {
  return <span role="status" aria-label="Loading" className={cx("inline-block animate-spin rounded-full border-2 border-current border-r-transparent", className || "h-5 w-5")} />;
}

export function Loading({ label = "Loading" }: { label?: string }) {
  return <div className="flex items-center gap-3 py-16 text-muted justify-center"><Spinner /> <span>{label}…</span></div>;
}

export function Notice({ tone = "neutral", title, children }: { tone?: "neutral" | "sage" | "amber" | "alert"; title?: string; children: React.ReactNode }) {
  const t = { neutral: "bg-beige/60 border-sand", sage: "bg-sage-soft/60 border-sage-soft", amber: "bg-amber-soft border-amber-soft", alert: "bg-alert-soft border-alert-soft" }[tone];
  return (
    <div className={cx("rounded-2xl border px-4 py-3 text-sm leading-relaxed text-ink-soft", t)} role={tone === "alert" ? "alert" : undefined}>
      {title && <p className="mb-0.5 font-medium text-ink">{title}</p>}
      {children}
    </div>
  );
}

export function ErrorText({ error }: { error: string | null | undefined }) {
  if (!error) return null;
  return <p role="alert" className="rounded-xl bg-alert-soft px-4 py-3 text-sm text-alert">{error}</p>;
}

export function EmptyState({ title, children, action }: { title: string; children?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-[1.25rem] border border-dashed border-line px-6 py-12 text-center">
      <p className="font-display text-xl text-ink">{title}</p>
      {children && <p className="mt-2 max-w-md text-sm text-muted">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

/** Accessible 1-10 scale as a radio group. */
export function Scale({ label, value, onChange, low, high, name }: { label: string; value: number | null; onChange: (v: number) => void; low: string; high: string; name: string }) {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-1 text-sm font-medium text-ink">{label}</legend>
      <div className="grid grid-cols-10 gap-1" role="radiogroup" aria-label={label}>
        {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
          <label key={n} className={cx("flex h-10 cursor-pointer items-center justify-center rounded-lg border text-sm transition-colors",
            value === n ? "border-ink bg-ink text-ivory" : "border-line bg-paper text-ink-soft hover:border-sage")}>
            <input type="radio" className="sr-only" name={name} value={n} checked={value === n} onChange={() => onChange(n)} aria-label={`${label} ${n} of 10`} />
            {n}
          </label>
        ))}
      </div>
      <div className="flex justify-between text-xs text-muted"><span>{low}</span><span>{high}</span></div>
    </fieldset>
  );
}

export function Chip({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button type="button" aria-pressed={selected} onClick={onClick}
      className={cx("rounded-full border px-4 py-2 text-sm transition-colors", selected ? "border-ink bg-ink text-ivory" : "border-line bg-paper text-ink-soft hover:border-sage")}>
      {children}
    </button>
  );
}

export function ProgressBar({ value, max, label }: { value: number; max: number; label: string }) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return (
    <div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-beige" role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
        <div className="h-full rounded-full bg-sage transition-all" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
