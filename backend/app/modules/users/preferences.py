"""Personal preferences (notifications, companion, activities) and the gentle first-week feature reveal."""
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.activities.catalogue import CATEGORIES


class NotificationPrefs(BaseModel):
    enabled: bool = False                      # off until the person turns them on
    daily_thought: bool = True
    checkin_reminder: bool = False
    activity_idea: bool = False
    time: str = Field("09:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")              # Daily Thought, mornings
    checkin_time: str = Field("20:30", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")      # gentle check-in, evenings
    quiet_weekends: bool = False


class CompanionPrefs(BaseModel):
    style: Literal["gentle", "direct", "listening"] = "gentle"
    avoid_topics: list[str] = Field(default_factory=list, max_length=10)


class ActivityPrefs(BaseModel):
    interests: list[str] = Field(default_factory=list, max_length=len(CATEGORIES))
    budget: Literal["free", "low", "any"] = "any"
    social: Literal["solo", "either", "together"] = "either"
    mobility_limited: bool = False
    max_minutes: int | None = Field(None, ge=5, le=240)


class Preferences(BaseModel):
    notifications: NotificationPrefs = Field(default_factory=NotificationPrefs)
    companion: CompanionPrefs = Field(default_factory=CompanionPrefs)
    activities: ActivityPrefs = Field(default_factory=ActivityPrefs)
    show_all_features: bool = False
    analytics: bool = True                   # anonymous-style usage counts (never content); off in Settings


def load(profile) -> Preferences:  # noqa: ANN001
    try:
        return Preferences.model_validate((profile.preferences if profile else None) or {})
    except Exception:  # noqa: BLE001 - never break the app over a malformed stored blob
        return Preferences()


# Gentle notification copy. Never streaks, guilt or "falling behind".
NOTIFICATION_MESSAGES = {
    "daily_thought": ["Your daily thought is waiting whenever you're ready.", "A little reminder: you deserve the same kindness you give others."],
    "checkin_reminder": ["How was today, really? One tap is enough.", "A quiet moment for you, whenever you're ready.",
                         "Before the day ends: how are you feeling?", "No need to do anything big. Just a gentle check-in.",
                         "However today went, you're welcome here.", "Take a breath. How are you, right now?",
                         "A soft end to the day: one tap to check in."],
    "activity_idea": ["Maybe today is a good day for a little fresh air.", "There's a small idea for you today, only if you'd like it."],
}

# First-week reveal: one new thing a day, so nobody meets every feature on day one.
REVEAL = [
    (1, "checkin", "Check in with one tap"),
    (2, "daily_thought", "A Daily Thought, every morning"),
    (3, "companion", "Your companion, whenever you want to talk"),
    (4, "journal", "A private space to write"),
    (5, "activities", "One small idea for your day"),
    (6, "goals", "Personal goals, if you'd like them"),
    (7, "weekly_reflection", "A gentle look back at your week"),
]


def journey(created_at: datetime, prefs: Preferences, today: date | None = None) -> dict:
    today = today or date.today()
    day = max(1, (today - created_at.date()).days + 1)
    show_all = prefs.show_all_features or day > 7
    unlocked = [k for d, k, _ in REVEAL if show_all or d <= day]
    new_today = next(({"key": k, "title": t} for d, k, t in REVEAL if d == day and not prefs.show_all_features), None)
    upcoming = next(({"key": k, "title": t, "day": d} for d, k, t in REVEAL if d > day and not show_all), None)
    return {"day": day, "unlocked": unlocked, "new_today": new_today, "next": upcoming, "show_all_features": show_all,
            "weekly_reflection_due": day >= 7 and day % 7 == 0}


def to_time(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))
