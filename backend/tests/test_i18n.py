"""EUNOIA 4.1: Arabic on the server, first-run personalisation, gentle reminder preferences."""
import re

import pytest

from app.core import i18n
from app.modules.safety.detector import assess_text as assess
from tests.conftest import register, upgrade

AR = {"accept-language": "ar"}
ARABIC = re.compile(r"[؀-ۿ]")
SKIP = i18n.USER_KEYS | {"id", "key", "kind", "status", "focus", "href", "variant", "action", "part", "method", "icon",
                         "evidence", "technique", "techniques", "slug", "created_at", "updated_at", "language", "category"}


def _pairs(en, ar, key=None):
    """Yield (english, arabic) for every server-written sentence in two copies of the same response."""
    if key in SKIP:
        return
    if isinstance(en, str):
        if " " in en and re.search(r"[A-Za-z]{3}", en) and not en.startswith("http"):
            yield en, ar
    elif isinstance(en, list):
        for a, b in zip(en, ar):
            yield from _pairs(a, b, key)
    elif isinstance(en, dict):
        for k in en:
            yield from _pairs(en[k], ar[k], k)


def test_parse_accept_language():
    assert i18n.parse("ar") == "ar" and i18n.parse("ar-AE,en;q=0.8") == "ar"
    assert i18n.parse("en-GB") == "en" and i18n.parse(None) == "en" and i18n.parse("fr") == "en"


@pytest.mark.parametrize("focus", ["finding_yourself", "finding_calm", "finding_way_back", "understanding_past", "letting_go",
                                   "better_connections"])
def test_every_pathway_session_is_fully_arabic(premium_client, focus):
    c = premium_client
    pid = c.post("/api/programmes", json={"focus": focus, "length_weeks": 6}).json()["id"]
    j = c.get("/api/programmes/current/journey").json()
    untranslated, compared = [], 0
    for w in j["weeks"]:
        for s in w["sessions"]:
            for q in ("", "?variant=short") if s["day"] == 1 else ("",):
                url = f"/api/programmes/{pid}/sessions/{w['week']}/{s['day']}{q}"
                en, ar = c.get(url).json(), c.get(url, headers=AR).json()
                pairs = list(_pairs(en, ar))
                compared += len(pairs)
                untranslated += [e for e, a in pairs if a == e]
    assert compared > 250 and untranslated == []


def test_every_audio_script_is_arabic(user_client):
    for a in user_client.get("/api/audio").json():
        key = a["key"]
        en, ar = user_client.get(f"/api/audio/{key}").json(), user_client.get(f"/api/audio/{key}", headers=AR).json()
        assert [e for e, x in _pairs(en, ar) if e == x] == [], key


def test_localised_response_is_marked_and_keeps_people_words(user_client):
    r = user_client.post("/api/mood/quick", json={"feeling": "not_great", "note": "Long day at work"}, headers=AR)
    assert r.headers["content-language"] == "ar"
    b = r.json()
    assert ARABIC.search(b["label"]) and ARABIC.search(b["response"])
    assert b["entry"]["note"] == "Long day at work"          # what the person wrote is never translated
    assert b["entry"]["feeling"] == "not_great"               # values the app compares stay as they are
    assert "content-language" not in user_client.get("/api/journal").headers   # only allowlisted endpoints


def test_crisis_resources_in_arabic(user_client):
    r = user_client.get("/api/safety/resources?country=AE", headers=AR).json()
    text = str(r)
    assert ARABIC.search(text) and "999" in text


def test_daily_thought_follows_the_language_and_stays_stable(user_client):
    en = user_client.get("/api/thoughts/today").json()
    ar = user_client.get("/api/thoughts/today", headers=AR).json()
    assert not ARABIC.search(en["text"]) and ARABIC.search(ar["text"]) and ar["language"] == "ar"
    assert user_client.get("/api/thoughts/today", headers=AR).json()["id"] == ar["id"]
    assert user_client.get("/api/thoughts/today").json()["id"] == en["id"]
    other = user_client.get(f"/api/thoughts/another?exclude={ar['id']}", headers=AR).json()
    assert ARABIC.search(other["text"]) and other["id"] != ar["id"]


@pytest.mark.parametrize("text,level", [
    ("أفكر في الانتحار", "urgent"),
    ("ما أبي أعيش", "urgent"),
    ("أُفكِّر في الانتحار", "urgent"),        # with diacritics
    ("لن أنتحر، لا تقلق", "check_in"),        # negated
    ("زوجي يضربني", "elevated"),
    ("كان يومي طويلًا في العمل", "none"),
    ("أحب البحر عند الغروب", "none"),
])
def test_arabic_safety_detection(text, level):
    assert assess(text).level == level


def test_companion_is_told_the_language(user_client, monkeypatch):
    from app.modules.ai_companion import prompts
    assert "language" in prompts.SYSTEM_PROMPT.lower()


def test_onboarding_shapes_today_and_offers_the_short_version(client):
    register(client, onboard=False)
    r = client.post("/api/users/onboarding", json={
        "display_name": "Layla", "age_range": "25-34", "language": "ar", "country": "AE", "current_challenges": ["anxiety", "stress"],
        "wellness_goals": ["anxiety", "stress"], "programme_intensity": "light", "daily_minutes": 5,
        "consent_ai_processing": False, "acknowledged_not_emergency_service": True})
    assert r.status_code == 200, r.text
    prefs = client.get("/api/users/me/preferences").json()
    assert prefs["notifications"]["checkin_time"] == "20:30"
    prefs["notifications"].update(enabled=True, checkin_reminder=True, checkin_time="21:15")
    assert client.put("/api/users/me/preferences", json=prefs).status_code == 200
    assert client.post("/api/programmes", json={"focus": "finding_yourself", "length_weeks": 6}).status_code == 201
    t = client.get("/api/today").json()
    assert t["personal"] == {"focus_areas": ["anxiety", "stress"], "daily_minutes": 5, "checkin_time": "21:15"}
    assert t["programme"]["adaptive"]["action"] == "offer_short" and t["programme"]["adaptive"]["variant"] == "short"
    assert ARABIC.search(client.get("/api/today", headers=AR).json()["programme"]["adaptive"]["message"])


def test_bad_checkin_time_is_refused(user_client):
    prefs = user_client.get("/api/users/me/preferences").json()
    prefs["notifications"]["checkin_time"] = "25:99"
    assert user_client.put("/api/users/me/preferences", json=prefs).status_code == 422


def test_gentle_reminder_copy_never_mentions_feelings_or_streaks(user_client):
    msgs = user_client.get("/api/users/me/notification-messages").json()
    text = str(msgs).lower()
    assert "streak" not in text and "missed" not in text
    ar = user_client.get("/api/users/me/notification-messages", headers=AR).json()
    assert ARABIC.search(str(ar))


def test_reflective_checkups_are_arabic(premium_client):
    c = premium_client
    cat = c.get("/api/assessments/catalog", headers=AR).json()
    reflective = [x for x in cat if not x["validated"]]
    assert reflective and all(ARABIC.search(x["name"]) and ARABIC.search(x["description"]) for x in reflective)
    s = c.post("/api/assessments/sessions", json={"instrument_key": reflective[0]["key"]}, headers=AR).json()
    assert ARABIC.search(str(s))
