"use client";
import { t as tr } from "@/lib/i18n";
import { useEffect, useState } from "react";
import { getThemePref, setThemePref, type ThemePref } from "@/lib/theme";
import { cx } from "./ui";

const OPTIONS: [ThemePref, string][] = [["light", "Light"], ["dark", "Dark"], ["system", "Match my device"]];

/** Appearance: a three-way choice. Light is the default. */
export function ThemePicker() {
  const [pref, setPref] = useState<ThemePref>("light");
  useEffect(() => setPref(getThemePref()), []);
  return (
    <div role="radiogroup" aria-label={tr("Appearance")} className="grid grid-cols-3 gap-1 rounded-full bg-beige p-1">
      {OPTIONS.map(([k, l]) => (
        <button key={k} role="radio" aria-checked={pref === k} onClick={() => { setThemePref(k); setPref(k); }}
          className={cx("min-h-11 rounded-full px-2 text-[14px] leading-tight", pref === k ? "bg-surface font-semibold text-ink shadow-sm" : "text-ink-soft")}>{tr(l)}</button>
      ))}
    </div>
  );
}
