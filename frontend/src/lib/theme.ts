/** Appearance preference. Light is the default; dark and "match my device" are opt-in. Stored on this device only. */
export type ThemePref = "light" | "dark" | "system";
const KEY = "eunoia-theme";
const COLORS = { light: "#F1EEE4", dark: "#192A21" };

export function getThemePref(): ThemePref {
  try { const v = localStorage.getItem(KEY); return v === "dark" || v === "system" ? v : "light"; } catch { return "light"; }
}

export function resolveTheme(pref: ThemePref): "light" | "dark" {
  if (pref === "system") return typeof matchMedia !== "undefined" && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  return pref;
}

export function applyTheme(pref: ThemePref = getThemePref()) {
  if (typeof document === "undefined") return;
  const t = resolveTheme(pref);
  document.documentElement.dataset.theme = t;
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute("content", COLORS[t]));
}

export function setThemePref(pref: ThemePref) {
  try { localStorage.setItem(KEY, pref); } catch { /* private mode: applies for this visit */ }
  applyTheme(pref);
}

/** Runs before first paint (inlined in <head>) so the page never flashes the wrong theme. */
export const THEME_BOOT = `(function(){try{var p=localStorage.getItem("${KEY}");var d=p==="dark"||(p==="system"&&matchMedia("(prefers-color-scheme: dark)").matches);document.documentElement.dataset.theme=d?"dark":"light";}catch(e){document.documentElement.dataset.theme="light";}})();`;

export function watchSystemTheme() {
  if (typeof matchMedia === "undefined") return () => {};
  const mq = matchMedia("(prefers-color-scheme: dark)");
  const on = () => { if (getThemePref() === "system") applyTheme("system"); };
  mq.addEventListener?.("change", on);
  return () => mq.removeEventListener?.("change", on);
}
