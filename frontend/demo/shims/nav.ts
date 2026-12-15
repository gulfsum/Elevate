// Minimal in-memory router standing in for next/navigation in the browser-only demo.
import { useSyncExternalStore } from "react";

type Loc = { path: string; search: string };
let loc: Loc = { path: "/", search: "" };
const history: Loc[] = [];
const subs = new Set<() => void>();

function parse(href: string): Loc {
  const [p, q = ""] = href.split("?");
  return { path: p || "/", search: q };
}
export function navigate(href: string, replace = false) {
  if (!replace) history.push(loc);
  loc = parse(href);
  window.scrollTo(0, 0);
  subs.forEach((f) => f());
}
function subscribe(f: () => void) {
  subs.add(f);
  return () => subs.delete(f);
}
export function useLoc(): Loc {
  return useSyncExternalStore(subscribe, () => loc);
}
export function useRouter() {
  return {
    push: (h: string) => navigate(h),
    replace: (h: string) => navigate(h, true),
    back: () => { const prev = history.pop(); if (prev) { loc = prev; subs.forEach((f) => f()); } },
    refresh: () => subs.forEach((f) => f()),
    prefetch: () => {},
  };
}
export function usePathname() {
  return useLoc().path;
}
export function useSearchParams() {
  return new URLSearchParams(useLoc().search);
}
export function redirect(h: string) {
  navigate(h, true);
}
