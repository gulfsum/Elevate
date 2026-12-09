"""Helpers to put real records into last month for letter and Wrapped tests."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text

from app.modules.activities.models import ActivityFeedback
from app.modules.letters.router import last_month
from app.modules.mood_tracking.models import MoodEntry
from app.modules.users.models import User


def month_days() -> list[date]:
    y, m = map(int, last_month().split("-"))
    return [date(y, m, d) for d in (3, 5, 9, 12, 16, 20, 24)]


def seed_last_month(client, db, email="user@example.com") -> dict:  # noqa: ANN001
    user = db.query(User).filter_by(email=email).one()
    # backdate the account so last month counts
    db.execute(text("UPDATE users SET created_at = :t WHERE id = :u"), {"t": datetime.now(timezone.utc) - timedelta(days=90), "u": user.id})
    days = month_days()
    feelings = ["good", "okay", "not_great", "good", "great", "struggling", "good"]
    tags = [["tired"], [], ["tired", "work"], [], ["energetic"], ["tired"], []]
    for d, f, t in zip(days, feelings, tags):
        db.add(MoodEntry(user_id=user.id, entry_date=d, mood=5, feeling=f, feeling_tags=t))
    for k, r in (("watch_sunset", 5), ("morning_walk", 4), ("beach_visit", None)):
        db.add(ActivityFeedback(user_id=user.id, activity_key=k, action="completed", rating=r,
                                created_at=datetime.combine(days[1], datetime.min.time(), tzinfo=timezone.utc)))
    db.commit()
    ids = []
    for body, kind in (("The sunset tonight was unreal, I felt calm for the first time in days.", "gratitude"),
                       ("Grateful for my morning coffee with Leila.", "gratitude"),
                       ("Work was heavy this week but I handled the meeting.", "free"),
                       ("A private thing I don't want in my letter.", "free")):
        ids.append(client.post("/api/journal", json={"body": body, "kind": kind, "tags": ["work"] if "Work" in body else []}).json()["entry"]["id"])
    for i, jid in enumerate(ids):
        db.execute(text("UPDATE journal_entries SET created_at = :t WHERE id = :i"),
                   {"t": datetime.combine(days[i], datetime.min.time(), tzinfo=timezone.utc), "i": jid})
    db.commit()
    return {"user": user, "journal_ids": ids, "month": last_month()}
