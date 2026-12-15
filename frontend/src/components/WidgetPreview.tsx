"use client";
import { isRtl, t as tr, useLocale, quote } from "@/lib/i18n";

/** A faithful-enough picture of the widget on a Home Screen, in the current language and direction. */
export function HomeScreenPreview({ thought }: { thought: any }) {
  const l = useLocale();
  const text = thought?.text ?? tr("Rest is not something you have to earn.");
  const src = thought?.author ?? tr(thought?.source ?? "An original EUNOIA reflection");
  return (
    <figure aria-label={tr("Preview of the widget on a Home Screen")} className="overflow-hidden rounded-[1.75rem] bg-[linear-gradient(160deg,#789B91_0%,#A9C5D5_55%,#E6DCCB_100%)] p-4" dir={isRtl(l) ? "rtl" : "ltr"}>
      <div className="grid grid-cols-4 gap-3">
        <div className="col-span-2 row-span-2 flex aspect-square flex-col justify-between rounded-[1.3rem] bg-[#FAF8F2] p-3 text-[#263D34] shadow-sm" data-widget="small">
          <p className="text-[10px] font-semibold text-[#46675E]">{tr("A thought for today")}</p>
          <p className="font-display text-[13px] leading-snug line-clamp-5">{quote(text)}</p>
          <p className="latin text-[9px] tracking-[0.2em] text-[#52645B]">EUNOIA</p>
        </div>
        {["#E9E5DA", "#DCE5D5", "#DCE7EC", "#E6DCCB"].map((c, i) => (
          <div key={i} className="flex flex-col items-center gap-1" aria-hidden="true">
            <span className="block aspect-square w-full rounded-[0.9rem]" style={{ background: c, opacity: 0.85 }} />
            <span className="h-1.5 w-8 rounded-full bg-white/50" />
          </div>
        ))}
        <div className="col-span-4 flex min-h-[104px] flex-col justify-between rounded-[1.3rem] bg-[#263D34] p-4 text-[#FAF8F2] shadow-sm" data-widget="medium">
          <p className="text-[11px] font-semibold text-[#A9C5D5]">{tr("A thought for today")}</p>
          <p className="font-display text-[16px] leading-snug line-clamp-3">{quote(text)}</p>
          <p className="text-[10px] text-[#DCE7EC]">{src}</p>
        </div>
      </div>
      <figcaption className="mt-3 text-center text-[12px] font-medium text-[#263D34]">{tr("Small and medium sizes")}</figcaption>
    </figure>
  );
}
