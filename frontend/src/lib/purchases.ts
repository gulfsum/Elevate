/**
 * Buying Premium or Elite inside the iPhone and Android apps.
 *
 * Apple and Google require their own in-app purchase for digital subscriptions sold in an app, so the phone apps use
 * StoreKit / Play Billing through RevenueCat. The app logs in to RevenueCat with the EUNOIA user id; RevenueCat checks
 * every receipt with Apple or Google and tells our server (POST /api/payments/webhooks/revenuecat), which unlocks the
 * plan on every device. Prices come from the store, in the person's own currency.
 *
 * Keys: NEXT_PUBLIC_REVENUECAT_IOS_KEY and NEXT_PUBLIC_REVENUECAT_ANDROID_KEY (public SDK keys, safe in the app).
 * Product ids (create them in App Store Connect and Google Play, then add them to one RevenueCat offering):
 *   eunoia_premium_monthly, eunoia_premium_annual, eunoia_elite_monthly, eunoia_elite_annual
 */
import { isNative, platform } from "./native";

export type StorePlan = { id: string; plan: "premium" | "elite"; interval: "month" | "year"; price: string; pkg: unknown };

const KEYS = { ios: process.env.NEXT_PUBLIC_REVENUECAT_IOS_KEY, android: process.env.NEXT_PUBLIC_REVENUECAT_ANDROID_KEY };
let configured: Promise<boolean> | null = null;

const sdk = () => import("@revenuecat/purchases-capacitor").then((m) => m.Purchases);

/** True in the phone apps when the store keys are set. */
export const storePurchasesAvailable = () => isNative() && !!KEYS[platform() as "ios" | "android"];

export function configureStore(userId: string): Promise<boolean> {
  if (!storePurchasesAvailable()) return Promise.resolve(false);
  configured ??= sdk().then(async (P) => {
    await P.configure({ apiKey: KEYS[platform() as "ios" | "android"]!, appUserID: userId });
    return true;
  }).catch(() => false);
  return configured;
}

export async function storePlans(userId: string): Promise<StorePlan[]> {
  if (!(await configureStore(userId))) return [];
  const P = await sdk();
  const offerings = await P.getOfferings();
  const pkgs = offerings.current?.availablePackages ?? [];
  return pkgs.flatMap((p: any) => {
    const m = /^eunoia_(premium|elite)_(monthly|annual)/.exec(p.product.identifier);
    return m ? [{ id: p.product.identifier, plan: m[1] as "premium" | "elite", interval: m[2] === "annual" ? "year" as const : "month" as const,
      price: p.product.priceString, pkg: p }] : [];
  });
}

/** Opens Apple's or Google's purchase sheet. Resolves false if the person cancels. */
export async function buy(plan: StorePlan): Promise<boolean> {
  const P = await sdk();
  try {
    await P.purchasePackage({ aPackage: plan.pkg as any });
    return true;
  } catch (e: any) {
    if (e?.userCancelled || e?.code === "1" || e?.code === 1) return false;
    throw e;
  }
}

export async function restore(): Promise<void> {
  const P = await sdk();
  await P.restorePurchases();
}

/** Where to manage or cancel a store subscription (Apple and Google handle this, not EUNOIA). */
export const manageUrl = () => platform() === "ios" ? "https://apps.apple.com/account/subscriptions"
  : "https://play.google.com/store/account/subscriptions?package=com.elevateproject.eunoia";

export async function storeLogout(): Promise<void> {
  if (!configured || !(await configured)) return;
  const P = await sdk();
  await P.logOut().catch(() => null);
  configured = null;
}
