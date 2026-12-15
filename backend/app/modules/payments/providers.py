"""Payment providers.

StripeProvider is the production integration (web). Requires STRIPE_SECRET_KEY,
STRIPE_WEBHOOK_SECRET and the four STRIPE_PRICE_* ids.

MockProvider is for DEVELOPMENT AND TESTS ONLY. It never takes money and never reports a
payment as real: checkout sends the user to a page labelled as a development mock, where they
must explicitly confirm. Confirmation produces signed events that flow through exactly the same
event processor as Stripe webhooks, so subscription logic is exercised end to end.

Mobile (planned): Apple App Store / Google Play in-app purchases must be used for digital
subscriptions sold inside the iOS/Android apps. Add AppleProvider/GoogleProvider that verify
App Store Server Notifications v2 / Google RTDN and emit the same normalised events below.
"""
import hashlib
import hmac
import json
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings


@dataclass
class NormalisedEvent:
    id: str
    type: str  # checkout_completed | subscription_updated | subscription_deleted | invoice_paid | invoice_failed
    provider: str
    user_id: str | None = None
    customer_id: str | None = None
    subscription_id: str | None = None
    plan: str | None = None
    interval: str | None = None
    status: str | None = None
    period_end: datetime | None = None
    cancel_at_period_end: bool | None = None
    amount_minor: int | None = None
    currency: str | None = None
    reference: str | None = None
    raw_type: str = ""
    extra: dict = field(default_factory=dict)


class PaymentsUnavailable(Exception):
    pass


def _ts(v) -> datetime | None:  # noqa: ANN001
    return datetime.fromtimestamp(int(v), tz=timezone.utc) if v else None


class StripeProvider:
    name = "stripe"

    def __init__(self) -> None:
        import stripe

        s = get_settings()
        if not s.stripe_secret_key:
            raise PaymentsUnavailable("STRIPE_SECRET_KEY is not configured")
        self.stripe = stripe
        self.client = stripe.StripeClient(s.stripe_secret_key)
        self.settings = s
        self.prices = {
            ("premium", "month"): s.stripe_price_premium_monthly, ("premium", "year"): s.stripe_price_premium_annual,
            ("elite", "month"): s.stripe_price_elite_monthly, ("elite", "year"): s.stripe_price_elite_annual,
        }

    def price_for(self, plan: str, interval: str) -> str:
        price = self.prices.get((plan, interval))
        if not price:
            raise PaymentsUnavailable(f"Stripe price for {plan}/{interval} is not configured")
        return price

    def plan_for_price(self, price_id: str | None) -> tuple[str | None, str | None]:
        for (plan, interval), pid in self.prices.items():
            if pid and pid == price_id:
                return plan, interval
        return None, None

    def create_checkout(self, user_id: str, email: str, plan: str, interval: str, customer_id: str | None) -> str:
        base = self.settings.app_base_url
        params = {
            "mode": "subscription",
            "line_items": [{"price": self.price_for(plan, interval), "quantity": 1}],
            "client_reference_id": user_id,
            "success_url": f"{base}/billing?checkout=success",
            "cancel_url": f"{base}/billing?checkout=cancelled",
            "subscription_data": {"metadata": {"user_id": user_id}},
            "metadata": {"user_id": user_id},
            "allow_promotion_codes": True,
        }
        if customer_id:
            params["customer"] = customer_id
        else:
            params["customer_email"] = email
        session = self.client.checkout.sessions.create(params=params)
        return session.url

    def _sub_event(self, sub, event_id: str, etype: str) -> NormalisedEvent:  # noqa: ANN001
        item = sub["items"]["data"][0] if sub.get("items") and sub["items"]["data"] else None
        price_id = item["price"]["id"] if item else None
        plan, interval = self.plan_for_price(price_id)
        period_end = sub.get("current_period_end") or (item.get("current_period_end") if item else None)
        return NormalisedEvent(id=event_id, type=etype, provider=self.name, user_id=(sub.get("metadata") or {}).get("user_id"),
                               customer_id=sub.get("customer"), subscription_id=sub["id"], plan=plan, interval=interval,
                               status=sub.get("status"), period_end=_ts(period_end),
                               cancel_at_period_end=bool(sub.get("cancel_at_period_end")))

    def change_plan(self, subscription_id: str, plan: str, interval: str) -> NormalisedEvent:
        sub = self.client.subscriptions.retrieve(subscription_id)
        item_id = sub["items"]["data"][0]["id"]
        updated = self.client.subscriptions.update(subscription_id, params={
            "items": [{"id": item_id, "price": self.price_for(plan, interval)}],
            "proration_behavior": "create_prorations", "cancel_at_period_end": False})
        return self._sub_event(updated, f"local-{uuid.uuid4()}", "subscription_updated")

    def set_cancel_at_period_end(self, subscription_id: str, cancel: bool) -> NormalisedEvent:
        updated = self.client.subscriptions.update(subscription_id, params={"cancel_at_period_end": cancel})
        return self._sub_event(updated, f"local-{uuid.uuid4()}", "subscription_updated")

    def cancel_immediately(self, subscription_id: str) -> None:
        self.client.subscriptions.cancel(subscription_id)

    def parse_webhook(self, payload: bytes, signature: str | None) -> NormalisedEvent | None:
        if not self.settings.stripe_webhook_secret:
            raise PaymentsUnavailable("STRIPE_WEBHOOK_SECRET is not configured")
        event = self.client.construct_event(payload, signature or "", self.settings.stripe_webhook_secret)
        obj = event.data.object
        t = event.type
        if t == "checkout.session.completed":
            sub_id = obj.get("subscription")
            sub = self.client.subscriptions.retrieve(sub_id) if sub_id else None
            ev = self._sub_event(sub, event.id, "checkout_completed") if sub else NormalisedEvent(event.id, "checkout_completed", self.name)
            ev.user_id = obj.get("client_reference_id") or ev.user_id
            ev.customer_id = obj.get("customer")
            ev.raw_type = t
            return ev
        if t in ("customer.subscription.created", "customer.subscription.updated"):
            ev = self._sub_event(obj, event.id, "subscription_updated")
            ev.raw_type = t
            return ev
        if t == "customer.subscription.deleted":
            ev = self._sub_event(obj, event.id, "subscription_deleted")
            ev.raw_type = t
            return ev
        if t in ("invoice.paid", "invoice.payment_failed"):
            sub_id = obj.get("subscription") or ((obj.get("parent") or {}).get("subscription_details") or {}).get("subscription")
            return NormalisedEvent(id=event.id, type="invoice_paid" if t == "invoice.paid" else "invoice_failed", provider=self.name,
                                   customer_id=obj.get("customer"), subscription_id=sub_id,
                                   amount_minor=obj.get("amount_paid") if t == "invoice.paid" else obj.get("amount_due"),
                                   currency=(obj.get("currency") or "").upper() or None, reference=obj.get("id"), raw_type=t)
        return None  # ignored event type


class MockProvider:
    name = "mock"

    def __init__(self) -> None:
        s = get_settings()
        if s.is_production:
            raise PaymentsUnavailable("Mock payments are disabled in production")
        self.secret = s.mock_webhook_secret.encode()
        self.base = s.app_base_url

    def sign(self, payload: dict) -> str:
        body = json.dumps(payload, sort_keys=True, default=str)
        return hmac.new(self.secret, body.encode(), hashlib.sha256).hexdigest()

    def checkout_token(self, user_id: str, plan: str, interval: str) -> str:
        payload = {"user_id": user_id, "plan": plan, "interval": interval, "exp": int(time.time()) + 1800}
        import base64

        raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
        return f"{raw}.{self.sign(payload)}"

    def verify_token(self, token: str) -> dict:
        import base64

        try:
            raw, sig = token.rsplit(".", 1)
            payload = json.loads(base64.urlsafe_b64decode(raw.encode()))
        except Exception as e:  # noqa: BLE001
            raise ValueError("Invalid checkout token") from e
        if not hmac.compare_digest(sig, self.sign(payload)) or payload["exp"] < time.time():
            raise ValueError("Invalid or expired checkout token")
        return payload

    def create_checkout(self, user_id: str, email: str, plan: str, interval: str, customer_id: str | None) -> str:
        return f"{self.base}/billing/mock-checkout?token={self.checkout_token(user_id, plan, interval)}"

    def complete_checkout_events(self, payload: dict) -> list[NormalisedEvent]:
        now = datetime.now(timezone.utc)
        period_end = now + (timedelta(days=365) if payload["interval"] == "year" else timedelta(days=30))
        sub_id = f"mock_sub_{uuid.uuid4().hex[:12]}"
        cust = f"mock_cus_{payload['user_id'][:8]}"
        from app.modules.subscriptions.plans import PLANS

        p = PLANS[payload["plan"]]
        amount = (p.annual_aed if payload["interval"] == "year" else p.monthly_aed) * 100
        return [
            NormalisedEvent(id=f"mock_evt_{uuid.uuid4().hex}", type="checkout_completed", provider=self.name, user_id=payload["user_id"],
                            customer_id=cust, subscription_id=sub_id, plan=payload["plan"], interval=payload["interval"],
                            status="active", period_end=period_end, cancel_at_period_end=False),
            NormalisedEvent(id=f"mock_evt_{uuid.uuid4().hex}", type="invoice_paid", provider=self.name, customer_id=cust,
                            subscription_id=sub_id, amount_minor=amount, currency="AED", reference=f"mock_in_{uuid.uuid4().hex[:10]}"),
        ]

    def change_plan(self, subscription_id: str, plan: str, interval: str) -> NormalisedEvent:
        return NormalisedEvent(id=f"mock_evt_{uuid.uuid4().hex}", type="subscription_updated", provider=self.name,
                               subscription_id=subscription_id, plan=plan, interval=interval, status="active",
                               cancel_at_period_end=False)

    def set_cancel_at_period_end(self, subscription_id: str, cancel: bool) -> NormalisedEvent:
        return NormalisedEvent(id=f"mock_evt_{uuid.uuid4().hex}", type="subscription_updated", provider=self.name,
                               subscription_id=subscription_id, cancel_at_period_end=cancel)

    def cancel_immediately(self, subscription_id: str) -> None:
        return None


class NoPurchases:
    """Purchases are switched off (invite-only beta). Every purchase action says so plainly."""
    name = "none"

    def _no(self, *a, **k):  # noqa: ANN002, ANN003
        raise PaymentsUnavailable("Purchases aren't open yet. During the beta, Premium is free.")

    create_checkout = change_plan = set_cancel_at_period_end = cancel_immediately = _no


def get_provider():
    s = get_settings()
    if s.payments_provider == "stripe":
        return StripeProvider()
    if s.payments_provider == "none":
        return NoPurchases()
    return MockProvider()


# --- Apple App Store and Google Play, through RevenueCat ------------------------------------------------------
# The phone apps buy with StoreKit / Play Billing through the RevenueCat SDK, logged in with our user id. RevenueCat
# verifies receipts with Apple and Google and sends one webhook format for both stores. Docs:
# https://www.revenuecat.com/docs/integrations/webhooks/event-types-and-fields

_RC_ACTIVE = {"INITIAL_PURCHASE", "RENEWAL", "PRODUCT_CHANGE", "UNCANCELLATION", "NON_RENEWING_PURCHASE"}


def _ms(v) -> datetime | None:  # noqa: ANN001
    return datetime.fromtimestamp(int(v) / 1000, tz=timezone.utc) if v else None


def parse_revenuecat(body: dict) -> NormalisedEvent | None:
    """RevenueCat webhook body -> the same normalised event the Stripe webhook produces."""
    ev = body.get("event") or {}
    etype, eid = ev.get("type"), ev.get("id")
    if not etype or not eid or etype == "TEST":
        return None
    user_id = ev.get("app_user_id")
    product = ev.get("new_product_id") if etype == "PRODUCT_CHANGE" and ev.get("new_product_id") else ev.get("product_id")
    plan, interval = (get_settings().store_products.get(product or "", ":").split(":") + [None])[:2]
    plan, interval = plan or None, interval or None
    store = (ev.get("store") or "").lower()
    common = dict(id=f"rc_{eid}", provider="app_store" if store == "app_store" else "play_store" if store == "play_store" else "revenuecat",
                  user_id=user_id, subscription_id=ev.get("original_transaction_id") or ev.get("transaction_id"),
                  plan=plan, interval=interval, period_end=_ms(ev.get("expiration_at_ms")), raw_type=etype,
                  amount_minor=round(float(ev["price_in_purchased_currency"]) * 100) if ev.get("price_in_purchased_currency") else None,
                  currency=ev.get("currency"), reference=ev.get("transaction_id"))
    if etype == "INITIAL_PURCHASE":
        return NormalisedEvent(type="checkout_completed", status="active", cancel_at_period_end=False, **common)
    if etype in _RC_ACTIVE:
        return NormalisedEvent(type="subscription_updated", status="active", cancel_at_period_end=False, **common)
    if etype == "CANCELLATION":   # auto-renew turned off: access continues until the period ends
        return NormalisedEvent(type="subscription_updated", cancel_at_period_end=True, **common)
    if etype == "BILLING_ISSUE":
        return NormalisedEvent(type="invoice_failed", **common)
    if etype == "EXPIRATION":
        return NormalisedEvent(type="subscription_deleted", **common)
    return None
