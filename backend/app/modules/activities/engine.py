"""Transparent, rule-based activity suggestions. Pure functions, unit-tested (tests/test_activities.py).

Each rule adds or removes points and records a plain-language reason, so the app can always say why
something was suggested. Suggestions are supportive ideas, never treatment.
"""
import hashlib
from dataclasses import dataclass, field
from datetime import date

from app.modules.activities.catalogue import CATALOGUE, CATEGORIES, Activity

FEELINGS = ("great", "good", "okay", "not_great", "struggling")
TAGS = ("tired", "anxious", "lonely", "unmotivated", "overwhelmed", "stressed", "energetic")

INTROS = {
    "tired": "Today, keep things simple. Small and gentle is more than enough.",
    "overwhelmed": "No packed plans today. Here's one simple idea, and doing nothing at all is okay too.",
    "anxious": "Something low-pressure might help. No destination, no rush.",
    "lonely": "A little connection can go a long way. Only if it feels right.",
    "unmotivated": "Let's start very small. You don't need to do anything more than this.",
    "energetic": "Today feels like a good day to try something new.",
    "default": "Here's one idea for today, if you'd like it.",
}


@dataclass
class Scored:
    activity: Activity
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)

    def add(self, pts: float, reason: str | None = None) -> None:
        self.score += pts
        if reason and pts > 0 and reason not in self.reasons:
            self.reasons.append(reason)


def derive_state(feeling: str | None, tags: list[str] | None) -> set[str]:
    s = set(tags or [])
    if feeling in ("not_great", "struggling") and not s:
        s.add("tired")
    if feeling == "struggling":
        s.add("overwhelmed")
    if feeling == "great" and not s:
        s.add("energetic")
    return s & set(TAGS)


def recommend(feeling: str | None, tags: list[str] | None, prefs: dict, history: list[dict], day: date,
              exclude: set[str] | None = None, user_seed: str = "") -> dict:
    """history: [{"key", "action", "rating", "days_ago"}]. Returns intro, primary, alternative."""
    state = derive_state(feeling, tags)
    exclude = set(exclude or [])
    interests = set(prefs.get("interests") or [])
    budget = prefs.get("budget", "any")            # free | low | any
    social_pref = prefs.get("social", "either")    # solo | either | together
    mobility_limited = bool(prefs.get("mobility_limited"))
    max_minutes = prefs.get("max_minutes")

    out: list[Scored] = []
    for a in CATALOGUE:
        if a.key in exclude:
            continue
        # Hard filters: things the person told us don't work for them.
        if budget == "free" and a.cost != "free" or budget == "low" and a.cost == "paid":
            continue
        if mobility_limited and a.mobility:
            continue
        if max_minutes and a.minutes > max_minutes:
            continue
        s = Scored(a, 1.0)
        low = "tired" in state or "overwhelmed" in state
        if low:
            s.add(3 if a.effort == 1 else -6, "Low effort, for a day with less energy")
            if a.minutes > 45:
                s.add(-3)
        if "overwhelmed" in state:
            if a.social == "together" or a.novel:
                s.add(-5)
            if a.minutes <= 20:
                s.add(2, "Short and simple")
        if "anxious" in state or "stressed" in state:
            if a.category in ("relax", "outside") and a.effort == 1:
                s.add(3, "Calm and familiar, with no pressure")
            if a.novel:
                s.add(-3)
        if "lonely" in state:
            if a.category == "connection" or a.social in ("together", "either"):
                s.add(3, "A gentle way to feel connected")
        if "unmotivated" in state:
            s.add(3 if a.minutes <= 15 else -2, "Small enough to start right now")
        if "energetic" in state:
            if a.novel:
                s.add(3, "Something new for a day with energy")
            if a.effort >= 2:
                s.add(1)
        if a.category in interests:
            s.add(2, f"You said you enjoy {CATEGORIES[a.category].lower()}")
        if social_pref == "solo" and a.social == "together":
            s.add(-3)
        if social_pref == "together" and a.social != "solo":
            s.add(1, "You like doing things with others")
        for h in history:
            same, cat = h["key"] == a.key, h.get("category") == a.category
            if h["action"] == "completed" and (h.get("rating") or 0) >= 4:
                if same:
                    s.add(2, "You enjoyed this before")
                elif cat:
                    s.add(0.5)
            if h["action"] == "completed" and h.get("rating") is not None and h["rating"] <= 2 and same:
                s.add(-4)
            if h["action"] == "skipped" and same and h["days_ago"] <= 7:
                s.add(-4 if h["days_ago"] > 0 else -50)
            if h["action"] == "completed" and same and h["days_ago"] == 0:
                s.add(-50)
        # Small deterministic variety so the same person doesn't see an identical list every day.
        jitter = int(hashlib.sha256(f"{user_seed}:{day}:{a.key}".encode()).hexdigest()[:4], 16) / 65535
        s.score += jitter
        out.append(s)

    out.sort(key=lambda x: x.score, reverse=True)
    primary = out[0] if out else None
    alternative = next((x for x in out[1:] if primary and x.activity.category != primary.activity.category), None)
    key = next((t for t in ("overwhelmed", "tired", "anxious", "lonely", "unmotivated", "energetic") if t in state), "default")
    return {"intro": INTROS[key], "state": sorted(state), "primary": _out(primary), "alternative": _out(alternative),
            "note": "Suggestions are everyday ideas to support your wellbeing. They aren't treatment, and skipping them is always fine."}


def _out(s: Scored | None) -> dict | None:
    if not s:
        return None
    a = s.activity
    return {"key": a.key, "title": a.title, "text": a.text, "category": a.category, "category_name": CATEGORIES[a.category],
            "minutes": a.minutes, "effort": a.effort, "social": a.social, "cost": a.cost, "outdoor": a.outdoor,
            "why": s.reasons[:2]}
