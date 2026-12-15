/** The beta's switches as the server reports them: invite-only sign-up, free Premium, and whether Twin is on. */
import { useEffect, useState } from "react";
import { get } from "./api";

export type BetaStatus = { invite_only: boolean; premium_free: boolean; twin: boolean };
let cached: Promise<BetaStatus> | null = null;

export function betaStatus(): Promise<BetaStatus> {
  cached ??= get<BetaStatus>("/beta/status").catch(() => ({ invite_only: false, premium_free: false, twin: false }));
  return cached;
}

export function useBeta(): BetaStatus | null {
  const [s, set] = useState<BetaStatus | null>(null);
  useEffect(() => { betaStatus().then(set); }, []);
  return s;
}
