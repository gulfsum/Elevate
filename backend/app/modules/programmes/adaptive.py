"""Adaptive programme engine. Pure, rule-based and explainable.

Clinician-approved boundaries (pending clinical review), enforced by tests:
- The engine can only keep the plan, offer a SHORTER version, welcome someone back, offer an alternative technique of
  the same or LOWER intensity, or suggest pausing with professional support. It never adds sessions, never makes
  content more intense, and never uses AI.
- Inputs are the person's own choices and ratings inside the programme. Nothing is used for advertising or matching.
"""
from datetime import date

from app.modules.evidence.registry import TECHNIQUES

ACTIONS = ("continue", "offer_short", "welcome_back", "offer_alternative", "suggest_pause")
LOW_FEEL = 3            # session "how do you feel" scores: 9 great, 7 good, 5 okay, 3 not great, 1 struggling
LOW_MOODS = {"not_great", "struggling"}
AWAY_DAYS = 7


def adapt(*, prefs: dict, history: list[dict], last_active: date | None, recent_moods: list[str], urgent_recent: bool,
          next_technique: str | None, today: date | None = None) -> dict:
    """history: completed core/outside sessions, most recent first, each {feel, useful, technique}."""
    today = today or date.today()
    out = {"action": "continue", "variant": "short" if prefs.get("session_length") == "short" else "full",
           "message": None, "alternative": None, "offer_professional": False, "welcome_back": False, "reasons": []}

    feels = [h.get("feel") for h in history[:2] if isinstance(h.get("feel"), int)]
    if urgent_recent or (len(feels) == 2 and all(f <= LOW_FEEL for f in feels)):
        out.update(action="suggest_pause", variant="short", offer_professional=True,
                   message="The last little while sounds hard. It's okay to pause your programme, and talking to a doctor, "
                           "therapist or someone you trust could help more than an app right now.")
        out["reasons"].append("recent_safety_concern" if urgent_recent else "felt_worse_twice")
        return out

    if last_active and (today - last_active).days >= AWAY_DAYS:
        out.update(action="welcome_back", welcome_back=True, variant="short",
                   message="Welcome back. There's nothing to catch up on. You can start with a shorter version today.")
        out["reasons"].append("away")
        return out

    if prefs.get("slow_down") or (recent_moods and recent_moods[0] in LOW_MOODS):
        out.update(action="offer_short", variant="short",
                   message="A shorter version of today's session is ready if you'd like it. About 5 minutes.")
        out["reasons"].append("slow_down" if prefs.get("slow_down") else "low_mood_today")
        return out

    last = history[0] if history else None
    if last and last.get("useful") == 1 and last.get("technique") in TECHNIQUES:
        t = TECHNIQUES[last["technique"]]
        alt = next((a for a in t.alternatives if a in TECHNIQUES and TECHNIQUES[a].intensity <= t.intensity), None)
        if alt:
            out.update(action="offer_alternative", alternative=alt,
                       message=f"You said '{t.name}' didn't help much. That's useful to know. You could try "
                               f"'{TECHNIQUES[alt].name}' instead.")
            out["reasons"].append("not_useful")
            return out

    if out["variant"] == "short":
        out["reasons"].append("prefers_short")
    return out
