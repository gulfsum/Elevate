"""EUNOIA 2.0: Today, one-tap check-in, Daily Thought, activities, first-week reveal, preferences, journal search,
companion context."""
from datetime import date, datetime, timedelta, timezone

from app.modules.activities import engine
from app.modules.daily_thought import service as thoughts
from app.modules.daily_thought.models import Thought
from app.modules.users import preferences
from app.modules.users.models import User
from tests.conftest import make_client, register, upgrade


# ---------- one-tap check-in ----------
def test_quick_checkin_gives_supportive_response_and_updates_same_day(user_client):
    r = user_client.post("/api/mood/quick", json={"feeling": "not_great", "tags": ["tired"]})
    assert r.status_code == 200, r.text
    b = r.json()
    assert b["label"] == "Not great" and "figured out" in b["response"] and b["offer_support"] is False
    assert b["entry"]["mood"] == 3 and b["entry"]["stress"] is None
    r2 = user_client.post("/api/mood/quick", json={"feeling": "struggling"})
    assert r2.json()["offer_support"] is True
    today = user_client.get("/api/mood/today").json()["entries"]
    assert len(today) == 1 and today[0]["feeling"] == "struggling"
    # quick check-ins don't break progress averages
    assert user_client.get("/api/progress/overview").status_code == 200


def test_quick_checkin_note_runs_safety(user_client):
    r = user_client.post("/api/mood/quick", json={"feeling": "struggling", "note": "I want to kill myself"})
    assert r.json()["safety"]["level"] == "urgent"


# ---------- Daily Thought ----------
def test_daily_thought_is_stable_labelled_and_favouritable(user_client):
    t1 = user_client.get("/api/thoughts/today").json()
    t2 = user_client.get("/api/thoughts/today").json()
    assert t1["id"] == t2["id"]
    assert t1["attribution"] == "original" and t1["author"] is None and t1["source"] == "An original EUNOIA reflection"
    assert user_client.put(f"/api/thoughts/{t1['id']}/favourite").json()["favourite"] is True
    assert [f["id"] for f in user_client.get("/api/thoughts/favourites").json()] == [t1["id"]]
    assert user_client.delete(f"/api/thoughts/{t1['id']}/favourite").json()["favourite"] is False
    assert user_client.get("/api/thoughts/history").json()[0]["id"] == t1["id"]


def test_thoughts_do_not_repeat_within_window(db):
    c = make_client()
    register(c)
    user = db.query(User).one()
    seen = [thoughts.today_for(db, user, date(2026, 1, 1) + timedelta(days=i)).id for i in range(30)]
    assert len(set(seen)) == 30


def test_unverified_attributed_quotes_are_never_shown(db):
    db.add(Thought(text="A quote with an unchecked author.", category="hope", tone="reflective", attribution="attributed",
                   author="Someone", verified=False))
    db.commit()
    assert all(t.text != "A quote with an unchecked author." for t in thoughts.usable(db))


# ---------- activity engine ----------
def rec(feeling=None, tags=None, prefs=None, history=None, exclude=None):
    return engine.recommend(feeling, tags, prefs or {}, history or [], date(2026, 12, 9), exclude, "u1")


def test_tired_gets_low_effort_and_overwhelmed_avoids_social_or_novel():
    r = rec("not_great", ["tired"])
    assert r["primary"]["effort"] == 1 and r["intro"].startswith("Today, keep things simple")
    o = rec("struggling", ["overwhelmed"])
    assert o["primary"]["effort"] == 1 and o["primary"]["social"] != "together" and "doing nothing" in o["intro"]


def test_lonely_suggests_connection_and_energetic_suggests_something_new():
    assert rec("okay", ["lonely"])["primary"]["social"] in ("together", "either")
    e = rec("great", ["energetic"])
    assert e["primary"]["key"] in {a.key for a in engine.CATALOGUE if a.novel}


def test_preferences_are_hard_filters():
    for _ in range(3):
        r = rec("great", ["energetic"], {"budget": "free", "mobility_limited": True, "max_minutes": 30})
        for a in (r["primary"], r["alternative"]):
            act = next(x for x in engine.CATALOGUE if x.key == a["key"])
            assert act.cost == "free" and not act.mobility and act.minutes <= 30


def test_feedback_changes_suggestions():
    base = rec("okay")
    first = base["primary"]["key"]
    skipped = rec("okay", history=[{"key": first, "category": base["primary"]["category"], "action": "skipped", "rating": None, "days_ago": 0}])
    assert skipped["primary"]["key"] != first
    liked_key = "call_someone"
    liked = rec("okay", history=[{"key": liked_key, "category": "connection", "action": "completed", "rating": 5, "days_ago": 3}] * 3)
    assert liked["primary"]["key"] == liked_key and "You enjoyed this before" in liked["primary"]["why"]


def test_alternative_is_a_different_category_and_exclude_works():
    r = rec("good")
    assert r["alternative"]["category"] != r["primary"]["category"]
    r2 = rec("good", exclude={r["primary"]["key"]})
    assert r2["primary"]["key"] != r["primary"]["key"]


def test_activity_endpoints(user_client):
    user_client.post("/api/mood/quick", json={"feeling": "okay"})
    s = user_client.get("/api/activities/suggestion").json()
    key = s["primary"]["key"]
    assert "aren't treatment" in s["note"]
    assert user_client.post(f"/api/activities/{key}/feedback", json={"action": "saved"}).status_code == 200
    assert [a["key"] for a in user_client.get("/api/activities/saved").json()] == [key]
    user_client.post(f"/api/activities/{key}/feedback", json={"action": "completed", "rating": 5})
    assert user_client.get("/api/activities/completed").json()[0]["rating"] == 5
    assert user_client.get(f"/api/activities/suggestion?exclude={key}").json()["primary"]["key"] != key
    assert user_client.post("/api/activities/nope/feedback", json={"action": "skipped"}).status_code == 404


# ---------- first-week reveal and Today ----------
def test_journey_reveals_one_feature_a_day():
    p = preferences.Preferences()
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    assert preferences.journey(start, p, date(2026, 12, 1))["unlocked"] == ["checkin"]
    d3 = preferences.journey(start, p, date(2026, 12, 3))
    assert d3["unlocked"] == ["checkin", "daily_thought", "companion"] and d3["new_today"]["key"] == "companion"
    assert len(preferences.journey(start, p, date(2026, 12, 20))["unlocked"]) == 7
    p.show_all_features = True
    assert len(preferences.journey(start, p, date(2026, 12, 1))["unlocked"]) == 7


def test_today_on_day_one_is_minimal_then_grows(user_client):
    t = user_client.get("/api/today").json()
    assert t["journey"]["day"] == 1 and t["checkin"] is None and t["thought"] is None and t["activity"] is None
    user_client.post("/api/mood/quick", json={"feeling": "good"})
    t = user_client.get("/api/today").json()
    assert t["checkin"]["label"] == "Good" and t["exercise"]["title"] and t["thought"] is None
    prefs = user_client.get("/api/users/me/preferences").json()
    prefs["show_all_features"] = True
    assert user_client.put("/api/users/me/preferences", json=prefs).status_code == 200
    t = user_client.get("/api/today").json()
    assert t["thought"]["text"] and t["activity"]["primary"]["title"]


def test_preferences_validate_and_persist(user_client):
    p = user_client.get("/api/users/me/preferences").json()
    assert p["notifications"]["enabled"] is False
    p["notifications"].update(enabled=True, time="07:30")
    p["companion"].update(style="listening", avoid_topics=["work"])
    assert user_client.put("/api/users/me/preferences", json=p).status_code == 200
    assert user_client.get("/api/users/me/preferences").json()["companion"]["avoid_topics"] == ["work"]
    p["notifications"]["time"] = "25:00"
    assert user_client.put("/api/users/me/preferences", json=p).status_code == 422


def test_notification_copy_has_no_guilt(user_client):
    msgs = " ".join(sum(user_client.get("/api/users/me/notification-messages").json().values(), [])).lower()
    for bad in ("streak", "behind", "missed", "losing", "haven't completed"):
        assert bad not in msgs


# ---------- journal ----------
def test_journal_search_and_gratitude_kind(user_client):
    user_client.post("/api/journal", json={"body": "Walked by the sea and felt calmer", "kind": "free"})
    user_client.post("/api/journal", json={"body": "Grateful for my sister", "kind": "gratitude"})
    assert len(user_client.get("/api/journal?q=SEA").json()) == 1
    g = user_client.get("/api/journal?kind=gratitude").json()
    assert len(g) == 1 and g[0]["kind"] == "gratitude"
    assert "What made you smile today?" in user_client.get("/api/journal/prompts").json()["everyday"]


# ---------- companion context ----------
def test_companion_context_uses_preferences_and_memory_only_with_consent(db):
    from app.modules.ai_companion.router import _user_context

    c = make_client()
    register(c)
    upgrade(c)
    p = c.get("/api/users/me/preferences").json()
    p["companion"].update(style="listening", avoid_topics=["family"])
    c.put("/api/users/me/preferences", json=p)
    cid = c.post("/api/companion/conversations").json()["id"]
    c.post(f"/api/companion/conversations/{cid}/messages", json={"content": "My new job starts on Monday"})
    user = db.query(User).one()
    ctx = _user_context(db, user)
    assert ctx["Topics they'd rather not discuss"] == "family" and "listening" in ctx["Preferred style"]
    assert not any(k.startswith("Things they mentioned") for k in ctx)
    c.post("/api/users/consents", json={"consent_type": "companion_memory", "granted": True})
    db.expire_all()
    ctx = _user_context(db, user)
    assert "new job" in ctx["Things they mentioned recently (earlier conversations)"]


def test_export_includes_new_data(user_client):
    user_client.post("/api/mood/quick", json={"feeling": "good"})
    user_client.get("/api/thoughts/today")
    data = user_client.get("/api/users/me/export").json()
    assert data["daily_thoughts_shown"] and "womens_wellness" in data and "activity_feedback" in data


def test_another_thought_is_from_the_vetted_pool(user_client):
    first = user_client.get("/api/thoughts/today").json()
    nxt = user_client.get(f"/api/thoughts/another?exclude={first['id']}").json()
    assert nxt["id"] != first["id"] and nxt["text"]
    assert nxt["attribution"] == "original" or nxt["author"]
