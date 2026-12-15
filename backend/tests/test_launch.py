"""Launch: invite-only beta, beta Premium, purchases switched off, App Store / Google Play via RevenueCat,
the feedback button, privacy-first usage analytics and the waitlist."""
import time

from app.core.config import get_settings
from app.modules.beta.models import UsageEvent
from app.modules.users.models import User
from tests.conftest import PASSWORD, make_client, register

RC = "Bearer rc-test-secret"


def _admin(db, email="owner@example.com"):
    c = make_client()
    register(c, email)
    db.query(User).filter_by(email=email).one().role = "admin"
    db.commit()
    return c


def test_invite_code_required_when_set(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "beta_invite_codes", "Calm2027, sage")
    body = {"email": "x@example.com", "password": PASSWORD, "display_name": "X", "accept_terms": True, "accept_sensitive_data": True}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 403 and "invite" in r.json()["detail"]
    assert client.post("/api/auth/register", json=body | {"invite_code": "wrong"}).status_code == 403
    assert client.post("/api/auth/register", json=body | {"invite_code": " calm2027 "}).status_code == 201
    assert client.get("/api/beta/status").json()["invite_only"] is True


def test_beta_premium_unlocks_premium_without_payment(user_client, monkeypatch):
    assert user_client.get("/api/subscriptions/me").json()["effective_plan"] == "free"
    monkeypatch.setattr(get_settings(), "beta_premium", True)
    me = user_client.get("/api/subscriptions/me").json()
    assert me["effective_plan"] == "premium" and me["beta"] is True
    r = user_client.post("/api/programmes", json={"focus": "finding_calm", "length_weeks": 6})
    assert r.status_code in (200, 201), r.text


def test_no_purchases_mode_says_so(user_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "payments_provider", "none")
    r = user_client.post("/api/subscriptions/checkout", json={"plan": "premium"})
    assert r.status_code == 503 and "beta" in r.json()["detail"]


def _rc(client, etype, uid, eid=None, product="eunoia_premium_monthly", exp_days=30, **extra):
    now = int(time.time() * 1000)
    body = {"event": {"type": etype, "id": eid or f"{etype}-{now}", "app_user_id": uid, "product_id": product,
                      "original_transaction_id": "1000000999", "transaction_id": f"t{now}", "store": "APP_STORE",
                      "expiration_at_ms": now + exp_days * 86400000, "price_in_purchased_currency": 49.0,
                      "currency": "AED", **extra}}
    return client.post("/api/payments/webhooks/revenuecat", json=body, headers={"authorization": RC})


def test_app_store_purchase_lifecycle_via_revenuecat(user_client, monkeypatch):
    monkeypatch.setattr(get_settings(), "revenuecat_webhook_auth", RC)
    uid = user_client.get("/api/users/me").json()["id"]
    assert user_client.post("/api/payments/webhooks/revenuecat", json={"event": {}}, headers={"authorization": "nope"}).status_code == 401
    assert _rc(user_client, "INITIAL_PURCHASE", uid, eid="e1").json()["status"] == "applied"
    assert _rc(user_client, "INITIAL_PURCHASE", uid, eid="e1").json()["status"] == "duplicate"
    me = user_client.get("/api/subscriptions/me").json()
    assert me["effective_plan"] == "premium" and me["subscription"]["provider"] == "app_store"
    _rc(user_client, "PRODUCT_CHANGE", uid, new_product_id="eunoia_elite_annual")
    assert user_client.get("/api/subscriptions/me").json()["effective_plan"] == "elite"
    _rc(user_client, "CANCELLATION", uid, product="eunoia_elite_annual")
    me = user_client.get("/api/subscriptions/me").json()
    assert me["subscription"]["cancel_at_period_end"] is True and me["effective_plan"] == "elite"
    _rc(user_client, "BILLING_ISSUE", uid, product="eunoia_elite_annual")
    assert user_client.get("/api/subscriptions/me").json()["subscription"]["status"] == "past_due"
    _rc(user_client, "EXPIRATION", uid, exp_days=-1)
    assert user_client.get("/api/subscriptions/me").json()["effective_plan"] == "free"
    assert _rc(user_client, "TEST", uid).json()["status"] == "ignored"


def test_feedback_is_received_and_visible_to_admin_only(user_client, db):
    r = user_client.post("/api/beta/feedback", json={"kind": "idea", "mood": "love", "message": "Add a dark widget",
                                                     "screen": "/dashboard?x=1", "platform": "ios", "app_version": "1.0 (3)"})
    assert r.status_code == 201
    assert user_client.get("/api/admin/beta/overview").status_code == 403
    admin = _admin(db)
    o = admin.get("/api/admin/beta/overview").json()
    f = o["feedback"][0]
    assert f["message"] == "Add a dark widget" and f["screen"] == "/dashboard" and f["platform"] == "ios"
    assert admin.post(f"/api/admin/beta/feedback/{f['id']}", json={"status": "done"}).json()["status"] == "done"


def test_analytics_keep_only_known_names_and_respect_opt_out(user_client, db):
    r = user_client.post("/api/beta/events", json={"platform": "android", "events": [
        {"name": "screen_view", "screen": "/programmes?week=2"}, {"name": "session_completed"},
        {"name": "I feel awful today"}, {"name": "screen_view", "screen": "/journal/My secret title"}]})
    assert r.json()["recorded"] == 3
    rows = db.query(UsageEvent).all()
    assert {e.name for e in rows} == {"screen_view", "session_completed"}
    assert {e.screen for e in rows} == {"/programmes", None}       # query strings and odd paths are dropped
    o = _admin(db).get("/api/admin/beta/overview").json()
    assert o["active"]["today"] == 1 and any(x["name"] == "session_completed" for x in o["features"])
    prefs = user_client.get("/api/users/me/preferences").json()
    assert prefs["analytics"] is True
    assert user_client.put("/api/users/me/preferences", json={**prefs, "analytics": False}).status_code == 200
    assert user_client.post("/api/beta/events", json={"events": [{"name": "app_open"}]}).json()["recorded"] == 0


def test_waitlist_never_reveals_duplicates(client, db):
    for _ in range(2):
        assert client.post("/api/beta/waitlist", json={"email": "Hi@Example.com", "platform": "iphone"}).json() == {"status": "added"}
    assert [w["email"] for w in _admin(db).get("/api/admin/beta/waitlist").json()] == ["hi@example.com"]


def test_deleting_account_removes_feedback_and_events(user_client, db):
    from app.modules.beta.models import Feedback

    user_client.post("/api/beta/feedback", json={"message": "hello"})
    user_client.post("/api/beta/events", json={"events": [{"name": "app_open"}]})
    user_client.post("/api/users/me/delete", json={"password": PASSWORD, "confirm": "DELETE"})
    db.expire_all()
    assert db.query(Feedback).count() == 0 and db.query(UsageEvent).count() == 0
