"use client";
import { t as tr } from "@/lib/i18n";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button, Card, ErrorText, Loading } from "@/components/ui";
import { ApiError, post } from "@/lib/api";

/** DEVELOPMENT ONLY: stands in for the payment provider's hosted checkout. No money is taken. */
function MockCheckout() {
  const token = useSearchParams().get("token") || "";
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  let summary: any = null;
  try { summary = JSON.parse(atob(token.split(".")[0].replace(/-/g, "+").replace(/_/g, "/"))); } catch { /* invalid */ }
  async function go(outcome: "confirm" | "decline") {
    setBusy(true);
    try {
      await post("/payments/mock/complete", { token, outcome });
      router.replace(outcome === "confirm" ? "/billing?checkout=success" : "/billing?checkout=cancelled");
    } catch (e) { setError(e instanceof ApiError ? e.message : tr("Mock checkout failed.")); setBusy(false); }
  }
  return (
    <Card className="mx-auto max-w-md border-amber">
      <p className="mb-2 inline-block rounded-full bg-amber-soft px-3 py-1 text-xs font-medium text-amber">{tr("Test checkout · development only")}</p>
      <h1 className="mb-2 text-2xl">{tr("Simulated payment")}</h1>
      <p className="mb-4 text-sm text-ink-soft">{tr("This page replaces the real payment provider while no payment credentials are configured. Confirming does not charge anything.")}</p>
      {summary && <p className="mb-6 text-ink">{tr("Plan:")}{" "}<strong className="capitalize">{summary.plan}</strong>{tr(", billed")}{" "}{summary.interval === "year" ? "yearly" : "monthly"}</p>}
      <div className="flex gap-2"><Button onClick={() => go("confirm")} loading={busy}>{tr("Confirm test subscription")}</Button><Button variant="ghost" onClick={() => go("decline")} disabled={busy}>{tr("Cancel")}</Button></div>
      <div className="mt-3"><ErrorText error={error} /></div>
    </Card>
  );
}

export default function Page() {
  return <AppShell><Suspense fallback={<Loading />}><MockCheckout /></Suspense></AppShell>;
}
