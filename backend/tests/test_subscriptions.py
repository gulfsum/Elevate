from datetime import timedelta

from app.core.db import utcnow
from app.modules.payments.processor import apply_event
from app.modules.payments.providers import NormalisedEvent
from app.modules.subscriptions.entitlements import effective_plan
from app.modules.subscriptions.models import Subscription
from tests.conftest import upgrade


def plan(client):
    return client.get("/api/subscriptions/me").json()["effective_plan"]


def test_catalog_is_public_and_mentions_safety(client):
    r = client.get("/api/subscriptions/plans").json()
    assert [p["key"] for p in r["plans"]] == ["free", "premium", "elite"]
    assert {p["monthly_aed"] for p in r["plans"]} == {0, 49, 99}
    assert "never behind a paywall" in r["safety_note"]


def test_mock_checkout_requires_explicit_confirmation(user_client):
    r = user_client.post("/api/subscriptions/checkout", json={"plan": "premium", "interval": "month"}).json()
    token = r["checkout_url"].split("token=")[1]
    assert user_client.post("/api/payments/mock/complete", json={"token": token, "outcome": "decline"}).json()["status"] == "declined"
    assert plan(user_client) == "free"
    user_client.post("/api/payments/mock/complete", json={"token": token, "outcome": "confirm"})
    assert plan(user_client) == "premium"
    hist = user_client.get("/api/subscriptions/billing-history").json()
    assert {h["kind"] for h in hist} >= {"subscribed", "invoice_paid"}
    assert any(h["amount"] == 49 and h["currency"] == "AED" for h in hist)


def test_tampered_mock_token_rejected(user_client):
    r = user_client.post("/api/subscriptions/checkout", json={"plan": "elite"}).json()
    token = r["checkout_url"].split("token=")[1]
    assert user_client.post("/api/payments/mock/complete", json={"token": token[:-2] + "00"}).status_code == 400


def test_upgrade_downgrade(premium_client):
    assert premium_client.post("/api/subscriptions/change", json={"plan": "elite"}).json()["effective_plan"] == "elite"
    assert premium_client.post("/api/subscriptions/change", json={"plan": "premium"}).json()["effective_plan"] == "premium"


def test_cancel_keeps_access_until_period_end_then_loses_it(premium_client, db):
    r = premium_client.post("/api/subscriptions/cancel").json()
    assert r["subscription"]["cancel_at_period_end"] is True and r["effective_plan"] == "premium"
    premium_client.post("/api/subscriptions/resume")
    premium_client.post("/api/subscriptions/cancel")
    premium_client.post("/api/payments/mock/simulate", json={"type": "subscription_deleted"})
    sub = db.query(Subscription).one()
    assert sub.status == "canceled" and effective_plan(sub) == "premium"  # paid period still running
    sub.current_period_end = utcnow() - timedelta(minutes=1)
    db.commit()
    assert plan(premium_client) == "free"
    # Paid features gone, safety still available
    cid = premium_client.post("/api/companion/conversations").json()["id"]
    assert premium_client.post(f"/api/companion/conversations/{cid}/messages", json={"content": "hello"}).status_code == 402
    r = premium_client.post(f"/api/companion/conversations/{cid}/messages", json={"content": "I want to kill myself"})
    assert r.status_code == 200 and r.json()["safety"]["level"] == "urgent"


def test_payment_failure_grace_period(premium_client, db):
    premium_client.post("/api/payments/mock/simulate", json={"type": "invoice_failed"})
    sub = db.query(Subscription).one()
    db.refresh(sub)
    assert sub.status == "past_due" and plan(premium_client) == "premium"  # within grace period
    sub.past_due_since = utcnow() - timedelta(days=8)
    db.commit()
    assert plan(premium_client) == "free"
    premium_client.post("/api/payments/mock/simulate", json={"type": "invoice_paid"})
    assert plan(premium_client) == "premium"


def test_webhook_idempotency(premium_client, db):
    sub = db.query(Subscription).one()
    ev = NormalisedEvent("evt_same", "invoice_failed", "mock", subscription_id=sub.provider_subscription_id)
    assert apply_event(db, ev) == "applied"
    assert apply_event(db, ev) == "duplicate"


def test_stripe_webhook_rejects_bad_signature(client, monkeypatch):
    from app.core.config import get_settings

    s = get_settings()
    monkeypatch.setattr(s, "stripe_secret_key", "sk_test_dummy")
    monkeypatch.setattr(s, "stripe_webhook_secret", "whsec_dummy")
    r = client.post("/api/payments/webhooks/stripe", content=b'{"id":"evt_1"}', headers={"stripe-signature": "t=1,v1=bad"})
    assert r.status_code == 400


def test_stripe_webhook_without_credentials_is_unavailable_not_faked(client):
    r = client.post("/api/payments/webhooks/stripe", content=b"{}")
    assert r.status_code == 503


def test_stripe_event_mapping(monkeypatch):
    """Map a Stripe subscription object (new API shape: period end on the item) to plan/interval."""
    from app.core.config import get_settings
    from app.modules.payments.providers import StripeProvider

    s = get_settings()
    monkeypatch.setattr(s, "stripe_secret_key", "sk_test_dummy")
    monkeypatch.setattr(s, "stripe_price_elite_annual", "price_elite_y")
    p = StripeProvider()
    ev = p._sub_event({"id": "sub_1", "customer": "cus_1", "status": "active", "cancel_at_period_end": False,
                       "metadata": {"user_id": "u1"},
                       "items": {"data": [{"price": {"id": "price_elite_y"}, "current_period_end": 1893456000}]}},
                      "evt_1", "subscription_updated")
    assert (ev.plan, ev.interval, ev.status) == ("elite", "year", "active") and ev.period_end.year == 2030
