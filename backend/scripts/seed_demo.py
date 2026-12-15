"""DEVELOPMENT ONLY: create a demo account with six weeks of realistic history, for demos and screenshots.

Usage (from backend/, with LLM_PROVIDER=mock PAYMENTS_PROVIDER=mock):  python -m scripts.seed_demo
Login: demo@elevate.dev / Calm-Waters-2026
"""
import random
from datetime import date, datetime, time, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app import models  # noqa: F401
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.main import app

EMAIL, PASSWORD = "demo@elevate.dev", "Calm-Waters-2026"
H = {"x-elevate-csrf": "1"}


def ok(r, code=(200, 201)):
    assert r.status_code in (code if isinstance(code, tuple) else (code,)), f"{r.request.url}: {r.status_code} {r.text}"
    return r.json()


def take(c, key: str, answers: list[int]) -> str:
    s = ok(c.post("/api/assessments/sessions", json={"instrument_key": key, "acknowledged_opt_in": True}, headers=H))
    for v in answers:
        s = ok(c.post(f"/api/assessments/sessions/{s['id']}/answer", json={"item_key": s["question"]["key"], "value": v}, headers=H))
    return ok(c.post(f"/api/assessments/sessions/{s['id']}/complete", headers=H))["result_id"]


def main() -> None:
    s = get_settings()
    assert s.environment != "production" and s.payments_provider == "mock" and s.llm_provider == "mock", "dev mocks only"
    from app.modules.assessments.models import AssessmentResult
    from app.modules.journaling.models import JournalEntry
    from app.modules.mood_tracking.models import MoodEntry
    from app.modules.programmes.models import UserProgramme
    from app.modules.users.models import User

    db = SessionLocal()
    db.execute(delete(User).where(User.email == EMAIL))
    db.commit()

    c = TestClient(app, base_url="http://localhost")
    ok(c.post("/api/auth/register", json={"display_name": "Layla", "email": EMAIL, "password": PASSWORD,
                                          "accept_terms": True, "accept_sensitive_data": True}, headers=H))
    ok(c.post("/api/users/onboarding", headers=H, json={
        "display_name": "Layla", "age_range": "25-34", "country": "AE",
        "wellness_goals": ["self_esteem", "anxiety", "overthinking", "stress"], "current_challenges": ["anxiety", "stress"],
        "development_goals": ["Sleep before midnight", "Speak up in meetings"], "programme_intensity": "standard",
        "daily_minutes": 15, "consent_ai_processing": True, "acknowledged_not_emergency_service": True}))
    r = ok(c.post("/api/subscriptions/checkout", json={"plan": "premium", "interval": "month"}, headers=H))
    ok(c.post("/api/payments/mock/complete", json={"token": r["checkout_url"].split("token=")[1], "outcome": "confirm"}, headers=H))

    user = db.scalar(select(User).where(User.email == EMAIL))
    now = datetime.now(timezone.utc)

    # Assessments: GAD-7 six weeks ago and today (an honest, modest improvement), PHQ-9 today.
    old = take(c, "gad7", [2, 2, 2, 1, 1, 2, 1])
    new = take(c, "gad7", [1, 1, 1, 1, 0, 1, 1])
    take(c, "phq9", [1, 1, 1, 0, 1, 0, 0, 0, 0])
    db.get(AssessmentResult, __import__("uuid").UUID(old)).created_at = now - timedelta(days=42)
    db.commit()
    _ = new

    # Six weeks of mood check-ins with noise and a gentle upward drift; a few missed days.
    random.seed(7)
    db.execute(delete(MoodEntry).where(MoodEntry.user_id == user.id))
    for d in range(42, 0, -1):   # today is left for the visitor to check in
        if d % 9 == 4:
            continue
        t = (42 - d) / 42
        clamp = lambda v: max(1, min(10, round(v)))  # noqa: E731
        db.add(MoodEntry(user_id=user.id, entry_date=date.today() - timedelta(days=d),
                         mood=clamp(4.5 + 2 * t + random.gauss(0, 1)), stress=clamp(7 - 2 * t + random.gauss(0, 1)),
                         energy=clamp(4.5 + 1.5 * t + random.gauss(0, 1)), sleep_quality=clamp(5 + 1.5 * t + random.gauss(0, 1.2)),
                         motivation=clamp(5 + 1.5 * t + random.gauss(0, 1)), anxiety=clamp(6.5 - 2 * t + random.gauss(0, 1)),
                         created_at=datetime.combine(date.today() - timedelta(days=d), time(20, 30), timezone.utc)))
    db.commit()

    # Journal
    entries = [
        (20, "Before the presentation", "My chest felt tight all morning. I kept rehearsing worst cases. When I actually spoke, "
         "it was fine. Two people asked good questions. The fear was much bigger than the event.", 5),
        (9, "A better week", "Walked after work three times. Noticed I was kinder to myself when the report was late. "
         "Still overthinking at night, but I wrote the worries down and that helped a little.", 6),
        (1, "Small win", "Said no to an extra project without apologising five times. Felt guilty for an hour, then relieved.", 7),
    ]
    for days, title, body, mood in entries:
        e = ok(c.post("/api/journal", json={"title": title, "body": body, "mood": mood, "tags": ["work"]}, headers=H))
        db.get(JournalEntry, __import__("uuid").UUID(e["entry"]["id"])).created_at = now - timedelta(days=days)
    db.commit()

    # Pathway A (Finding Yourself Again, 6 weeks, 3 sessions a week) started 9 days ago; week 1 done, now in week 2.
    prog = ok(c.post("/api/programmes", json={"focus": "finding_yourself", "length_weeks": 6,
                                              "personal_goals": "Be a little kinder to myself"}, headers=H))
    p = db.get(UserProgramme, __import__("uuid").UUID(prog["id"]))
    p.start_date = date.today() - timedelta(days=9)
    db.commit()
    view = ok(c.get("/api/programmes/current"))
    for w in view["weeks"][:1]:
        for d in w["days"]:
            ok(c.post(f"/api/programmes/{prog['id']}/sessions/{w['week']}/{d['day']}/complete", headers=H, json={"answers": WEEK1[d["day"]]}))
    from app.modules.programmes.models import ActivityCompletion, ProgrammeSessionProgress
    for row in db.query(ActivityCompletion).filter_by(programme_id=p.id):
        row.completed_at = datetime.combine(p.start_date + timedelta(days=2 * row.day), time(20, 0), tzinfo=timezone.utc)
    for row in db.query(ProgrammeSessionProgress).filter_by(programme_id=p.id):
        row.completed_at = datetime.combine(p.start_date + timedelta(days=2 * row.day), time(20, 0), tzinfo=timezone.utc)
    db.commit()

    # Goals and a companion conversation (mock replies, labelled as such in the UI).
    for g in ["Sleep before midnight on weeknights", "Speak up once in every team meeting"]:
        ok(c.post("/api/programmes/goals/all", json={"title": g}, headers=H))
    conv = ok(c.post("/api/companion/conversations", json={}, headers=H))
    ok(c.post(f"/api/companion/conversations/{conv['id']}/messages", headers=H,
              json={"content": "I keep replaying a conversation with my manager and can't switch off at night."}))

    seed_eunoia(c, db, user)
    seed_healing(c, db, user)
    print(f"Demo account ready: {EMAIL} / {PASSWORD}")


WEEK1 = {
    1: {"recognize": "The one after a friend didn't reply. Mine says 'you're too much'.", "reflect": "It's mostly disappointed, like a strict teacher.",
        "useful": 3, "feel": 7, "_variant": "full"},
    2: {"q0": "Caught it twice at work. Writing it down made it look less true.", "feel": 7},
    3: {"lead": "'You should have done better.' Mostly about work.", "learned": "My inner voice is much harsher than I'd ever be with a friend.",
        "helped": "Writing the exact words down.", "difficult": "Noticing it without arguing back.", "next": "Try weighing up one thought."},
}
INNER_MAP = [
    (8, {"situation": "Manager asked for 'a quick word' tomorrow.", "situation_tags": ["Work or study", "Evening"], "thoughts": "I must have messed something up.",
         "emotions": ["Anxious"], "intensity": 7, "sensations": "Tight chest", "behaviours": "Scrolled until 1am", "coping": "Wrote it down",
         "helped_tags": ["Writing"], "helpful_response": "I don't know what it's about yet. Most chats are ordinary."}),
    (6, {"situation": "Presentation in the team meeting.", "situation_tags": ["Work or study"], "thoughts": "Everyone will see I don't know enough.",
         "emotions": ["Anxious", "Ashamed"], "intensity": 6, "behaviours": "Over-prepared until late", "coping": "A walk at lunch",
         "helped_tags": ["A walk"], "helpful_response": "I know this topic better than I give myself credit for."}),
    (5, {"situation": "Friends' photos from a dinner I missed.", "situation_tags": ["Social media", "Friends"], "thoughts": "They don't really want me there.",
         "emotions": ["Lonely", "Hurt"], "intensity": 5, "behaviours": "Didn't reply to anyone", "coping": "Called my sister",
         "helped_tags": ["Talking to someone"], "helpful_response": "I was travelling. I could suggest the next plan myself."}),
    (3, {"situation": "Sunday evening, thinking about the week.", "situation_tags": ["Evening", "Work or study"], "thoughts": "I'm already behind.",
         "emotions": ["Anxious", "Overwhelmed"], "intensity": 6, "coping": "Wrote tomorrow's three things", "helped_tags": ["Writing"]}),
    (2, {"situation": "Got good feedback on the report.", "situation_tags": ["Work or study"], "thoughts": "They're just being nice.",
         "emotions": ["Relieved"], "intensity": 3, "helpful_response": "Maybe it was simply good work."}),
    (1, {"situation": "Mum asked when I'm visiting.", "situation_tags": ["Family"], "thoughts": "I'm letting everyone down.",
         "emotions": ["Guilty", "Anxious"], "intensity": 5, "coping": "A walk", "helped_tags": ["A walk"]}),
]


def seed_healing(c, db, user) -> None:  # noqa: ANN001
    """4.0 demo data: Inner Map moments, an observation, a Support Circle and a partly written plan."""
    import uuid as _uuid
    from app.modules.inner_map.models import InnerMapEntry
    now = datetime.now(timezone.utc)
    for days, e in INNER_MAP:
        r = ok(c.post("/api/inner-map/entries", json=e, headers=H))
        db.get(InnerMapEntry, _uuid.UUID(r["id"])).created_at = now - timedelta(days=days)
    db.commit()
    ok(c.post("/api/inner-map/observations", json={"text": "Work worries get louder in the evening."}, headers=H))
    ok(c.post("/api/support-circle", json={"name": "Sara", "relationship": "family", "note": "My sister. Best in the evenings", "share": ["plan"]}, headers=H))
    ok(c.post("/api/support-circle", json={"name": "Dana", "relationship": "friend", "note": "Good listener"}, headers=H))
    ok(c.put("/api/plan", json={"data": {"skills": "Catching the exact words of my inner critic.",
                                          "early_signs": "Scrolling late at night. Over-preparing for meetings.",
                                          "goals": "Speak up once in every team meeting."}}, headers=H))


TWINS = [
    ("maya@demo.eunoia", "Maya", "woman", 1999, {"genres": ["R&B", "Indie"], "artists": ["Frank Ocean", "SZA"], "places": ["Coffee shops", "Beach mornings"],
     "hobbies": ["Photography", "Reading"], "activities": ["Scenic drives", "Sunset walks"], "languages": ["English", "Arabic"]}, "Usually at a café with a film camera."),
    ("omar@demo.eunoia", "Omar", "man", 1996, {"genres": ["R&B", "Arabic"], "artists": ["Frank Ocean", "Fairuz"], "places": ["Coffee shops"],
     "hobbies": ["Cooking", "Padel"], "activities": ["Scenic drives"], "movies": ["About Time"], "languages": ["Arabic", "English"]}, "Weekend breakfast spots are my thing."),
    ("noor@demo.eunoia", "Noor", "nonbinary", 1998, {"genres": ["Indie", "Alternative"], "artists": ["Bon Iver", "SZA"], "places": ["Bookshops", "Beach mornings"],
     "hobbies": ["Reading", "Journaling"], "activities": ["Sunset walks"], "languages": ["English"]}, None),
    ("sam@demo.eunoia", "Sam", "undisclosed", 1994, {"genres": ["Alternative"], "artists": ["Coldplay"], "places": ["Parks"],
     "hobbies": ["Photography"], "activities": ["Hiking"], "languages": ["English"]}, None),
]


def seed_eunoia(c, db, user) -> None:  # noqa: ANN001
    """2.0-2.3 demo data: check-in feelings, activities, thoughts, soundtrack, comfort list, letter, Wrapped, cycle, Twin."""
    from app.modules.activities.models import ActivityFeedback
    from app.modules.comfort.models import ComfortRevisit
    from app.modules.daily_thought.models import Thought, ThoughtFavourite
    from app.modules.journaling.models import JournalEntry
    from app.modules.letters.router import last_month
    from app.modules.mood_tracking.models import MoodEntry
    from app.modules.programmes.models import Goal
    from app.modules.soundtrack.models import DailyPlaylist, SavedTrack
    from app.modules.users.models import User
    import uuid as _uuid

    now = datetime.now(timezone.utc)
    user.created_at = now - timedelta(days=90)
    month = last_month()
    y, m = map(int, month.split("-"))
    nov = lambda d: datetime(y, m, d, 18, 0, tzinfo=timezone.utc)  # noqa: E731
    random.seed(11)
    tagpool = [[], [], ["tired"], ["stressed"], ["energetic"], ["tired", "stressed"], []]
    for e in db.query(MoodEntry).filter_by(user_id=user.id):
        e.feeling = "great" if e.mood >= 8 else "good" if e.mood >= 6 else "okay" if e.mood >= 5 else "not_great" if e.mood >= 3 else "struggling"
        e.feeling_tags = random.choice(tagpool)
    db.commit()

    for day, key, rating in ((3, "watch_sunset", 5), (6, "morning_walk", 4), (10, "beach_visit", 5), (15, "new_cafe", 4), (19, "cook_new", 3), (24, "morning_walk", 5)):
        db.add(ActivityFeedback(user_id=user.id, activity_key=key, action="completed", rating=rating, created_at=nov(day)))
    thoughts = db.query(Thought).filter(Thought.language == "en").order_by(Thought.text).limit(40).all()
    for t, d in ((thoughts[3], 8), (thoughts[17], 21)):
        db.add(ThoughtFavourite(user_id=user.id, thought_id=t.id, created_at=nov(d)))
    g = db.query(Goal).filter_by(user_id=user.id).first()
    g.status, g.completed_at = "done", nov(20)
    db.commit()
    for d, body in ((5, "Grateful for the sunset at the Corniche tonight. I actually put my phone away."),
                    (12, "Grateful for karak with Mariam and laughing until our tea went cold."),
                    (26, "Grateful that I said no to something without feeling awful about it.")):
        e = ok(c.post("/api/journal", json={"body": body, "kind": "gratitude", "tags": ["gratitude"]}, headers=H))
        je = db.get(JournalEntry, _uuid.UUID(e["entry"]["id"]))
        je.created_at, je.favourite = nov(d), d == 26
    db.commit()

    ok(c.put("/api/users/me/preferences", headers=H, json={"activities": {"interests": ["outside", "pleasures", "solo_adventure"]}}))
    ok(c.put("/api/soundtrack/preferences", headers=H, json={"preferences": {"genres": ["rnb", "alternative", "indie", "arabic"],
        "artists": ["Frank Ocean", "SZA", "Fairuz"], "mood_goal": "either", "discovery": "mix", "languages": ["en", "ar"]}}))
    for d, k in ((4, "frank-ocean-self-control"), (9, "sza-snooze"), (13, "daniel-caesar-best-part"), (18, "fairuz-kifak-inta"),
                 (22, "weeknd-die-for-you"), (27, "frank-ocean-pink-white")):
        db.add(SavedTrack(user_id=user.id, track_key=k, created_at=nov(d)))
    for d in range(1, 29, 3):
        db.add(DailyPlaylist(user_id=user.id, day=date(y, m, d), track_keys=["frank-ocean-self-control", "sza-snooze", "lana-love", "coldplay-yellow", "khalid-location"],
                             meta={"title": "Quiet hours.", "line": "", "description": "", "mood": random.choice(["quiet_evenings", "quiet_evenings", "nostalgia"]), "feeling": None}))
    db.commit()

    items = [("places", "Saadiyat Beach at sunrise", "The quiet before the city wakes up.", True, True),
             ("pleasures", "Karak on the Corniche", "Especially in the evening breeze.", False, True),
             ("entertainment", "About Time (the film)", "Always makes me want to slow down.", True, False),
             ("music", "Frank Ocean, Blonde", "Late drives.", False, False),
             ("people", "Mariam", "My sister. Always picks up.", True, False),
             ("reminders", "I moved to a new city alone and built a life here.", None, False, False)]
    ids = {}
    for cat, title, desc, fav, easy in items:
        r = ok(c.post("/api/comfort/items", headers=H, json={"category": cat, "title": title, "description": desc, "favourite": fav, "easy_to_reach": easy}))
        ids[title] = r["item"]["id"]
    for d, t in ((7, "Saadiyat Beach at sunrise"), (16, "Karak on the Corniche"), (23, "Saadiyat Beach at sunrise")):
        db.add(ComfortRevisit(user_id=user.id, item_id=_uuid.UUID(ids[t]), category="places" if "Beach" in t else "pleasures", on=date(y, m, d)))
    db.commit()

    ok(c.put("/api/letters/permission", headers=H, json={"consent": True, "style": "gentle",
        "sources": {"journal": True, "mood": True, "activities": True, "goals": True, "milestones": True, "comfort": True}}))
    ok(c.post("/api/letters/generate", headers=H, json={"month": month}))
    ok(c.put("/api/wrapped/preferences", headers=H, json={"consent": True, "sources": {k: True for k in ("mood", "journal", "activities", "music", "thoughts", "comfort", "goals")}}))
    ok(c.post("/api/wrapped/generate", headers=H, json={"month": month}))

    ok(c.post("/api/wellness/cycle/enable", headers=H, json={"consent": True}))
    for back in (50, 22):   # next period estimated about a week after recording
        st = date.today() - timedelta(days=back)
        ok(c.post("/api/wellness/cycle/periods", headers=H, json={"start_date": st.isoformat(), "end_date": (st + timedelta(days=4)).isoformat(), "flow": "medium", "symptoms": ["cramps"]}))

    # Twin: Layla plus illustrative people in Abu Dhabi (labelled as illustrative in the preview).
    db.query(User).filter(User.email.like("%@demo.eunoia")).delete(synchronize_session=False)
    db.commit()
    ok(c.post("/api/twin/activate", headers=H, json={"consent": True, "birth_date": "1996-03-14", "nickname": "Layla", "city": "abu_dhabi",
        "gender": "woman", "discover": ["everyone"], "bio": "Sunrise walks, R&B and a good karak.",
        "interests": {"genres": ["R&B", "Indie", "Arabic"], "artists": ["Frank Ocean", "SZA", "Fairuz"], "places": ["Coffee shops", "Beach mornings"],
                      "hobbies": ["Photography", "Reading"], "activities": ["Scenic drives", "Sunset walks"], "movies": ["About Time"], "languages": ["English", "Arabic"]}}))
    others = {}
    for email, name, gender, yr, interests, bio in TWINS:
        oc = TestClient(app, base_url="http://localhost")
        ok(oc.post("/api/auth/register", json={"display_name": name, "email": email, "password": PASSWORD, "accept_terms": True, "accept_sensitive_data": True}, headers=H))
        ok(oc.post("/api/users/onboarding", headers=H, json={"display_name": name, "age_range": "25-34", "country": "AE", "wellness_goals": ["stress"],
            "programme_intensity": "standard", "daily_minutes": 10, "consent_ai_processing": False, "acknowledged_not_emergency_service": True}))
        ok(oc.post("/api/twin/activate", headers=H, json={"consent": True, "birth_date": f"{yr}-06-01", "nickname": name, "city": "abu_dhabi", "gender": gender,
            "discover": ["everyone"], "interests": interests, "bio": bio, "visibility": {"gender": gender in ("woman", "man", "nonbinary")}}))
        others[name] = oc
    lay_id = str(user.id)
    # Omar and Layla are connected, with a short chat; Noor has sent Layla a request.
    rq = ok(others["Omar"].post("/api/twin/requests", headers=H, json={"to_id": lay_id}))
    ok(c.post(f"/api/twin/requests/{rq['id']}/accept", headers=H))
    conn = ok(c.get("/api/twin/connections"))[0]["id"]
    ok(others["Omar"].post(f"/api/twin/connections/{conn}/messages", headers=H, json={"body": "Hi Layla! Fellow Frank Ocean fan. Blonde or Channel Orange?"}))
    ok(c.post(f"/api/twin/connections/{conn}/messages", headers=H, json={"body": "Blonde, always. Self Control on a late drive is unbeatable."}))
    ok(others["Omar"].post(f"/api/twin/connections/{conn}/messages", headers=H, json={"body": "Agreed. Also, karak on the Corniche is underrated."}))
    ok(others["Noor"].post("/api/twin/requests", headers=H, json={"to_id": lay_id}))
    db.commit()


if __name__ == "__main__":
    main()
