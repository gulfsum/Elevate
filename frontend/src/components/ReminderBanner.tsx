"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { t as tr } from "@/lib/i18n";

/** Shows a reminder the way the phone would, so people can see exactly what it says before relying on it. */
export function ReminderBanner() {
  const [n, setN] = useState<{ title: string; body: string; href: string } | null>(null);
  const router = useRouter();
  useEffect(() => {
    const on = (e: Event) => setN((e as CustomEvent).detail);
    window.addEventListener("eunoia:reminder-preview", on);
    return () => window.removeEventListener("eunoia:reminder-preview", on);
  }, []);
  useEffect(() => {
    if (!n) return;
    const id = setTimeout(() => setN(null), 7000);
    return () => clearTimeout(id);
  }, [n]);
  if (!n) return null;
  return (
    <div className="pointer-events-none fixed inset-x-0 top-0 z-[60] flex justify-center px-3 pt-[max(env(safe-area-inset-top),10px)]">
      <button role="status" aria-live="polite" onClick={() => { setN(null); router.push(n.href); }}
        className="fade-in pointer-events-auto flex w-full max-w-md items-start gap-3 rounded-[1.4rem] bg-surface/95 px-4 py-3 text-start shadow-[0_8px_30px_rgba(38,61,52,0.18)] ring-1 ring-line backdrop-blur">
        <span aria-hidden="true" className="latin mt-0.5 grid h-9 w-9 shrink-0 place-items-center rounded-[0.6rem] bg-[#263D34] font-display text-[15px] text-[#FAF8F2]">E</span>
        <span className="min-w-0 flex-1">
          <span className="flex items-baseline justify-between gap-2"><span className="latin text-[14px] font-semibold text-ink">{n.title}</span><span className="text-[12px] text-muted">{tr("now")}</span></span>
          <span className="block text-[15px] leading-snug text-ink-soft">{n.body}</span>
        </span>
      </button>
    </div>
  );
}
