/**
 * API client.
 * - Web: same-origin `/api` (proxied to the backend), httpOnly cookie session + CSRF header.
 * - Native (Capacitor/static export): set NEXT_PUBLIC_API_URL and NEXT_PUBLIC_CLIENT=mobile; tokens are kept by
 *   `tokenStore`. Replace the default store with a Keychain/Keystore-backed plugin in the native shell.
 */
import { getLocale, t } from "./i18n";

export class ApiError extends Error {
  constructor(public status: number, message: string, public data?: unknown) {
    super(message);
  }
}

const BASE = (process.env.NEXT_PUBLIC_API_URL || "") + "/api";
const MOBILE = process.env.NEXT_PUBLIC_CLIENT === "mobile";

export interface TokenStore {
  get(): { access?: string; refresh?: string };
  set(t: { access?: string; refresh?: string }): void;
  clear(): void;
}

const memoryStore: TokenStore = (() => {
  let t: { access?: string; refresh?: string } = {};
  return { get: () => t, set: (n) => (t = { ...t, ...n }), clear: () => (t = {}) };
})();
export let tokenStore: TokenStore = memoryStore;
export function setTokenStore(s: TokenStore) {
  tokenStore = s;
}

let refreshing: Promise<boolean> | null = null;

async function refreshSession(): Promise<boolean> {
  if (!refreshing) {
    refreshing = (async () => {
      try {
        const res = await fetch(`${BASE}/auth/refresh`, {
          method: "POST",
          credentials: "include",
          headers: headers(true),
          body: MOBILE ? JSON.stringify({ refresh_token: tokenStore.get().refresh }) : undefined,
        });
        if (!res.ok) return false;
        if (MOBILE) {
          const d = await res.json();
          tokenStore.set({ access: d.access_token, refresh: d.refresh_token });
        }
        return true;
      } catch {
        return false;
      } finally {
        setTimeout(() => (refreshing = null), 0);
      }
    })();
  }
  return refreshing;
}

function headers(json: boolean): Record<string, string> {
  // The server writes some content (Daily Thoughts, check-in replies, sessions), so it needs the language.
  const h: Record<string, string> = { "x-elevate-csrf": "1", "accept-language": getLocale() };
  if (json) h["content-type"] = "application/json";
  if (MOBILE) {
    h["x-elevate-client"] = "mobile";
    const a = tokenStore.get().access;
    if (a) h["authorization"] = `Bearer ${a}`;
  }
  return h;
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; retry?: boolean } = {}): Promise<T> {
  const { method = "GET", body, retry = true } = opts;
  const res = await fetch(`${BASE}${path}`, {
    method,
    credentials: "include",
    headers: headers(body !== undefined),
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (res.status === 401 && retry && !path.startsWith("/auth/")) {
    if (await refreshSession()) return api<T>(path, { ...opts, retry: false });
  }
  const text = await res.text();
  const isJson = (res.headers.get("content-type") || "application/json").includes("json");
  let data: any = null;
  if (text) data = isJson ? JSON.parse(text) : text;
  if (!res.ok) {
    const detail = data?.detail;
    const msg = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((d: any) => d.msg).join(" ") : "Something went wrong.";
    // Server messages are English; show the Arabic when the app has one.
    throw new ApiError(res.status, t(msg), data);
  }
  if (MOBILE && data && typeof data === "object" && "access_token" in data) {
    tokenStore.set({ access: (data as any).access_token, refresh: (data as any).refresh_token });
  }
  return data as T;
}

export const get = <T = any>(p: string) => api<T>(p);
export const post = <T = any>(p: string, body: unknown = {}) => api<T>(p, { method: "POST", body });
export const put = <T = any>(p: string, body: unknown) => api<T>(p, { method: "PUT", body });
export const patch = <T = any>(p: string, body: unknown) => api<T>(p, { method: "PATCH", body });
export const del = <T = any>(p: string) => api<T>(p, { method: "DELETE" });
