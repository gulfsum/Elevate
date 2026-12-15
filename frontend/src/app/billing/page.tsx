"use client";
import { t as tr } from "@/lib/i18n";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Badge, Button, Card, ErrorText, Loading, Notice, PageHeader, cx } from "@/components/ui";
import { ApiError, post } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { Subscription } from "@/lib/types";

const KIND: Record<string, string> = { subscribed: "Subscribed", invoice_paid: "Payment received", payment_failed: "Payment failed", plan_changed: "Plan changed",
  cancellation_scheduled: "Cancellation scheduled", resumed: "Subscription resumed", canceled: "Subscription ended" };

function BillingInner() {
  const params = useSearchParams();
  const me = useApi<Subscription>("/subscriptions/me");
  const catalog = useApi<any>("/subscriptions/plans");
  const history = useApi<any[]>("/subscriptions/billing-history");
  const [interval, setInterval] = useState<"month" | "year">("month");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  if (me.loading || catalog.loading) return <Loading />;
  const sub = me.data!;
  const active = sub.subscription && ["active", "trialing", "past_due"].includes(sub.subscription.status);

  async function run(key: string, fn: () => Promise<any>) {
    setBusy(key);
    setError(null);
    try { await fn(); await me.reload(); history.reload(); } catch (e) { setError(e instanceof ApiError ? e.message : tr("Something went wrong.")); } finally { setBusy(null); }
  }
  async function choose(plan: string) {
    if (active) return run(plan, () => post("/subscriptions/change", { plan, interval }));
    setBusy(plan);
    try {
      const r = await post("/subscriptions/checkout", { plan, interval });
      window.location.href = r.checkout_url;
    } catch (e) { setError(e instanceof ApiError ? e.message : tr("Couldn't start checkout.")); setBusy(null); }
  }

  return (
    <div>
      <PageHeader eyebrow={tr("Plan & billing")} title={tr("Your plan")} subtitle={catalog.data?.safety_note} />
      {params.get("checkout") === "success" && <div className="mb-4"><Notice tone="sage">{tr("Thank you. Your subscription will appear here once the payment provider confirms it.")}</Notice></div>}
      {params.get("checkout") === "cancelled" && <div className="mb-4"><Notice>{tr("Checkout was cancelled. You haven't been charged.")}</Notice></div>}
      {sub.payments_mode === "mock" && <div className="mb-4"><Notice tone="amber" title={tr("Development payments")}>{tr("Payments are in mock mode. No real money moves, and checkout is clearly labelled as a test.")}</Notice></div>}

      <Card className="mb-6">
        <p className="text-sm text-muted">{tr("Current plan")}</p>
        <p className="font-display text-3xl capitalize">{sub.effective_plan}</p>
        {sub.subscription && sub.subscription.plan !== "free" && (
          <div className="mt-2 space-y-1 text-sm text-ink-soft">
            <p>{tr("Status:")}{" "}<Badge tone={sub.subscription.status === "past_due" ? "alert" : "sage"}>{sub.subscription.status.replace("_", " ")}</Badge>{" "}{tr("· billed")}{" "}{sub.subscription.interval === "year" ? "yearly" : "monthly"}</p>
            {sub.subscription.current_period_end && <p>{sub.subscription.cancel_at_period_end || sub.subscription.status === "canceled" ? tr("Access until") : tr("Renews on")} {new Date(sub.subscription.current_period_end).toLocaleDateString()}</p>}
            {sub.subscription.status === "past_due" && <p className="text-alert">{tr("Your last payment failed. Please update your payment method; access continues for a short grace period.")}</p>}
          </div>
        )}
        {active && (
          <div className="mt-4 flex gap-2">
            {sub.subscription!.cancel_at_period_end
              ? <Button size="sm" variant="secondary" loading={busy === "resume"} onClick={() => run("resume", () => post("/subscriptions/resume"))}>{tr("Keep my subscription")}</Button>
              : <Button size="sm" variant="ghost" loading={busy === "cancel"} onClick={() => confirm(tr("Cancel your subscription? You'll keep access until the end of the current period.")) && run("cancel", () => post("/subscriptions/cancel"))}>{tr("Cancel subscription")}</Button>}
          </div>
        )}
      </Card>

      <div className="mb-4 inline-flex rounded-full border border-line bg-paper p-1" role="group" aria-label={tr("Billing interval")}>
        {(["month", "year"] as const).map((i) => (
          <button key={i} onClick={() => setInterval(i)} aria-pressed={interval === i} className={cx("rounded-full px-4 py-1.5 text-sm", interval === i ? "bg-ink text-ivory" : "text-ink-soft")}>{i === "month" ? tr("Monthly") : tr("Yearly (2 months free)")}</button>
        ))}
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        {catalog.data.plans.map((p: any) => {
          const current = sub.effective_plan === p.key && (p.key === "free" || sub.subscription?.interval === interval);
          return (
            <Card key={p.key} className={p.key === "premium" ? "border-sage" : ""}>
              <h2 className="text-xl">{p.name}</h2>
              <p className="mt-2 text-3xl">AED {interval === "month" ? p.monthly_aed : p.annual_aed}<span className="text-base text-muted">/{interval === "month" ? "month" : "year"}</span></p>
              <ul className="my-5 space-y-1.5 text-sm text-ink-soft">{p.features.map((f: string) => <li key={f}>— {f}</li>)}</ul>
              {p.key !== "free" && (current ? <Badge tone="sage">{tr("Current plan")}</Badge>
                : <Button className="w-full" loading={busy === p.key} onClick={() => choose(p.key)}>{active ? tr("Switch to {name}", { name: p.name }) : tr("Choose {name}", { name: p.name })}</Button>)}
              {p.pricing_note && <p className="mt-3 text-xs text-muted">{p.pricing_note}</p>}
            </Card>
          );
        })}
      </div>
      <div className="mt-4"><ErrorText error={error} /></div>

      <h2 className="mb-4 mt-10 text-2xl">{tr("Billing history")}</h2>
      {history.data?.length ? (
        <Card className="p-0 sm:p-0">
          <table className="w-full text-sm">
            <thead><tr className="text-start text-muted"><th className="px-5 py-3 font-normal">{tr("Date")}</th><th className="font-normal">{tr("Event")}</th><th className="font-normal">{tr("Plan")}</th><th className="px-5 font-normal text-end">{tr("Amount")}</th></tr></thead>
            <tbody>{history.data.map((h) => (
              <tr key={h.id} className="border-t border-line"><td className="px-5 py-3">{new Date(h.created_at).toLocaleDateString()}</td><td>{KIND[h.kind] ? tr(KIND[h.kind]) : h.kind}</td><td className="capitalize">{h.plan}</td><td className="px-5 text-end">{h.amount !== null ? `${h.currency} ${h.amount.toFixed(2)}` : "—"}</td></tr>
            ))}</tbody>
          </table>
        </Card>
      ) : <p className="text-sm text-muted">{tr("No billing activity yet.")}</p>}
    </div>
  );
}

export default function Billing() {
  return <AppShell><Suspense fallback={<Loading />}><BillingInner /></Suspense></AppShell>;
}
