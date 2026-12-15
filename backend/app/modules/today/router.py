"""The Today screen in one request: check-in state, Daily Thought, one activity idea and one exercise.

What appears follows the first-week reveal (users/preferences.py), so a new person isn't shown everything at once.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.activities.router import suggest_for
from app.modules.daily_thought import service as thoughts
from app.modules.mood_tracking.router import FEELINGS, _out, latest_feeling
from app.modules.programmes.content import EX
from app.modules.users import preferences
from app.modules.users.models import User

router = APIRouter(prefix="/today", tags=["today"])

# A short exercise for people without an active programme, matched to how they feel.
EXERCISE_FOR = {"struggling": "grounding_54321", "not_great": "paced_breathing", "okay": "mindful_minutes",
                "good": "self_compassion_break", "great": "values_action", None: "paced_breathing"}


def programme_card(db: Session, user: User) -> dict:
    """The main Home action: the person's real programme and next session, or how to find one."""
    from app.modules.programmes.models import UserProgramme
    from app.modules.programmes.router import journey_for

    j = journey_for(db, user)
    if j:
        n = j["next_session"]
        upgrade = j.get("plan_limited") and not n and any(s["status"] == "upgrade" for w in j["weeks"] for s in w["sessions"])
        state = ("paused" if j["status"] == "paused" else "done_today" if j["done_today"] else "next" if n else
                 "upgrade" if upgrade else "week_done")
        a = dict(j.get("adaptive") or {})
        # Someone who said they have about 5 minutes on most days gets the shorter version offered by default.
        p = user.profile
        if state == "next" and n and n.get("type") == "Core session" and p and (p.daily_minutes or 15) <= 5 \
                and a.get("action") in (None, "continue"):
            a.update(action="offer_short", variant="short",
                     message="You said you have about 5 minutes on most days, so here's the shorter version.")
        return {"pathway": j.get("pathway", False),
                "adaptive": {k: a.get(k) for k in ("action", "variant", "message", "offer_professional")} if a else None,"state": state, "programme_id": j["id"], "title": j["title"], "week": j["current_week"], "length_weeks": j["length_weeks"],
                "percent": j["percent"], "completed_sessions": j["completed_sessions"], "total_sessions": j["total_sessions"],
                "session": {k: n[k] for k in ("week", "day", "title", "type", "minutes_label", "status")} if n else None}
    last = (db.query(UserProgramme).filter_by(user_id=user.id, status="completed").order_by(UserProgramme.ended_at.desc()).first())
    if last:
        return {"state": "finished", "title": last.plan["focus_name"]}
    return {"state": "none"}


def exercise_for(db: Session, user: User, feeling: str | None) -> dict:
    from app.modules.programmes.router import today as programme_today

    t = programme_today(db=db, user=user)
    if t and t.get("activities"):
        a = next((x for x in t["activities"] if not x.get("completed")), t["activities"][0])
        return {"source": "programme", "title": a["title"], "minutes": a.get("minutes"), "subtitle": f"{t['focus_name']} · week {t['week']}",
                "href": "/programmes/today"}
    ex = EX[EXERCISE_FOR.get(feeling, "paced_breathing")]
    return {"source": "exercise", "key": ex.key, "title": ex.title, "minutes": ex.minutes, "instructions": ex.instructions,
            "subtitle": "A short exercise"}


@router.get("")
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prefs = preferences.load(user.profile)
    j = preferences.journey(user.created_at, prefs)
    e = latest_feeling(db, user.id)
    checkin = None
    if e:
        _, label, response = FEELINGS[e.feeling]
        checkin = {**_out(e), "label": label, "response": response, "offer_support": e.feeling == "struggling"}
    thought = None
    if "daily_thought" in j["unlocked"]:
        t = thoughts.today_for(db, user)
        thought = thoughts.out(db, user, t) if t else None
    activity = suggest_for(db, user) if "activities" in j["unlocked"] else None
    from app.modules.comfort.router import suggestion as comfort_suggestion
    from app.modules.letters.router import ready_for as letter_ready
    from app.modules.soundtrack.router import preview_for as soundtrack_preview
    from app.modules.wrapped.router import ready_for as wrapped_ready
    extras_on = "activities" in j["unlocked"]     # after the first few days, so week one stays simple
    return {"soundtrack": soundtrack_preview(db, user) if extras_on else None,
            "comfort": comfort_suggestion(db, user) if extras_on else None,
            "letter": letter_ready(db, user), "wrapped": wrapped_ready(db, user),"name": user.profile.display_name if user.profile else None,
            # What the first run set up, so Home can show it (and how to change it) in the first days.
            "personal": {"focus_areas": user.profile.current_challenges or [], "daily_minutes": user.profile.daily_minutes,
                         "checkin_time": prefs.notifications.checkin_time
                         if prefs.notifications.enabled and prefs.notifications.checkin_reminder else None} if user.profile else None,
            "programme": programme_card(db, user), "journey": j, "checkin": checkin,
            "thought": thought, "activity": activity, "exercise": exercise_for(db, user, e.feeling if e else None) if e else None}
