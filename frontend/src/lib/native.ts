/**
 * The iPhone and Android apps (Capacitor). Everything here is a no-op in a browser.
 *
 * - Sign-in tokens are kept in the Keychain (iOS) and Keystore-backed storage (Android), so people stay signed in
 *   between launches. `nativeReady` resolves once they are loaded, before the first API call.
 * - The status bar follows the app's light or dark appearance.
 */
import { Capacitor } from "@capacitor/core";
import { setTokenStore, type TokenStore } from "./api";

export const isNative = () => Capacitor.isNativePlatform();
export const platform = (): "ios" | "android" | "web" => {
  const p = Capacitor.getPlatform();
  return p === "ios" || p === "android" ? p : "web";
};
export const APP_VERSION = process.env.NEXT_PUBLIC_APP_VERSION || "1.0.0";

const KEY = "eunoia.session";

async function loadSecureTokens(): Promise<void> {
  const { SecureStoragePlugin } = await import("capacitor-secure-storage-plugin");
  let t: { access?: string; refresh?: string } = {};
  try { t = JSON.parse((await SecureStoragePlugin.get({ key: KEY })).value || "{}"); } catch { /* first launch */ }
  const store: TokenStore = {
    get: () => t,
    set: (n) => { t = { ...t, ...n }; SecureStoragePlugin.set({ key: KEY, value: JSON.stringify(t) }).catch(() => null); },
    clear: () => { t = {}; SecureStoragePlugin.remove({ key: KEY }).catch(() => null); },
  };
  setTokenStore(store);
}

async function setup(): Promise<void> {
  if (!isNative()) return;
  await loadSecureTokens().catch(() => null);
  import("@capacitor/splash-screen").then(({ SplashScreen }) => SplashScreen.hide()).catch(() => null);
}

export const nativeReady: Promise<void> = typeof window === "undefined" ? Promise.resolve() : setup();

/** Match the status bar to the app's appearance (dark text on ivory, light text on forest). */
export function syncStatusBar(dark: boolean) {
  if (!isNative()) return;
  import("@capacitor/status-bar").then(({ StatusBar, Style }) => StatusBar.setStyle({ style: dark ? Style.Dark : Style.Light })).catch(() => null);
}

/** A soft tap on meaningful moments (finishing a session, saving). Never for errors or alarms. */
export function softTap() {
  if (!isNative()) return;
  import("@capacitor/haptics").then(({ Haptics, ImpactStyle }) => Haptics.impact({ style: ImpactStyle.Light })).catch(() => null);
}
