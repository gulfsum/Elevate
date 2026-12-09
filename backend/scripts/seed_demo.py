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
        "wellness_goals": ["anxiety", "overthinking", "stress"], "current_challenges": ["anxiety", "stress"],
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
    for d in range(42, -1, -1):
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

    # Programme: 8-week anxiety programme started 16 days ago, first two weeks done.
    prog = ok(c.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 8, "intensity": "standard",
                                              "personal_goals": "Worry less at night; speak up in meetings"}, headers=H))
    p = db.get(UserProgramme, __import__("uuid").UUID(prog["id"]))
    p.start_date = date.today() - timedelta(days=16)
    db.commit()
    view = ok(c.get("/api/programmes/current"))
    for w in view["weeks"][:2]:
        for d in w["days"]:
            for i, _a in enumerate(d["activities"]):
                ok(c.post(f"/api/programmes/{prog['id']}/complete", headers=H,
                          json={"week": w["week"], "day": d["day"], "activity_index": i}))

    # Goals and a companion conversation (mock replies, labelled as such in the UI).
    for g in ["Sleep before midnight on weeknights", "Speak up once in every team meeting"]:
        ok(c.post("/api/programmes/goals/all", json={"title": g}, headers=H))
    conv = ok(c.post("/api/companion/conversations", json={}, headers=H))
    ok(c.post(f"/api/companion/conversations/{conv['id']}/messages", headers=H,
              json={"content": "I keep replaying a conversation with my manager and can't switch off at night."}))

    print(f"Demo account ready: {EMAIL} / {PASSWORD}")


if __name__ == "__main__":
    main()
