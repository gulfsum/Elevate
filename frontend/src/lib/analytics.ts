/**
 * Privacy-first product analytics for the beta: which screens and features get used, so we learn what helps.
 * Only names from a fixed list (the server drops anything else) and the screen path without its query string.
 * Never what someone wrote, chose, felt or scored. People can turn it off in Settings.
 */
import { post } from "./api";
import { platform } from "./native";

let queue: { name: string; screen?: string }[] = [];
let timer: ReturnType<typeof setTimeout> | null = null;
let enabled = true;

export function setAnalyticsEnabled(on: boolean) {
  enabled = on;
  if (!on) queue = [];
}

export function flush() {
  if (!queue.length) return;
  const events = queue.slice(0, 50);
  queue = queue.slice(50);
  post("/beta/events", { platform: platform(), events }).catch(() => null);
}

export function track(name: string, screen?: string) {
  if (!enabled || typeof window === "undefined") return;
  queue.push({ name, screen: screen ?? window.location.pathname });
  if (timer) clearTimeout(timer);
  timer = setTimeout(flush, queue.length >= 20 ? 0 : 4000);
}

if (typeof document !== "undefined") {
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") flush(); });
}
