"""Invite-only beta: the in-app feedback button, privacy-first usage analytics, the invite waitlist, and an admin
overview of all three.

Analytics record which screens and features are used (a fixed list of names), never what anyone wrote, picked or
scored. People can switch analytics off in Settings (profile.preferences.analytics = false).
"""
import re
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import distinct, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import i18n
from app.core.config import get_settings
from app.core.db import get_db, utcnow
from app.core.deps import get_current_user, get_optional_user, require_admin
from app.core.ratelimit import limit
from app.modules.beta.models import Feedback, UsageEvent, WaitlistEntry
from app.modules.users.models import User

router = APIRouter(prefix="/beta", tags=["beta"])
admin_router = APIRouter(prefix="/admin/beta", tags=["admin"])

# Every event name the app may send. Anything else is dropped, so free text can never end up here.
EVENTS = frozenset({
    "app_open", "screen_view", "signed_up", "onboarding_started", "onboarding_completed", "checkin_done", "session_started",
    "session_completed", "session_short_version", "outside_done", "weekly_review_done", "journal_entry", "companion_message",
    "moment_opened", "moment_completed", "audio_played", "thought_saved", "thought_shared", "activity_tried",
    "inner_map_entry", "plan_saved", "support_circle_added", "soundtrack_opened", "wrapped_opened", "letter_opened",
    "reminder_on", "reminder_off", "widget_added", "language_changed", "theme_changed", "help_opened", "feedback_opened",
    "checkup_started", "checkup_completed", "paywall_seen", "purchase_started", "purchase_completed",
})
SCREEN = re.compile(r"^/[a-z0-9\-/]{0,62}$")
FUNNEL = ("signed_up", "onboarding_started", "onboarding_completed", "checkin_done", "session_started", "session_completed")


def _analytics_on(user: User | None) -> bool:
    if not get_settings().usage_analytics:
        return False
    prefs = (user.profile.preferences or {}) if user and user.profile else {}
    return prefs.get("analytics", True) is not False


class EventIn(BaseModel):
    name: str = Field(max_length=48)
    screen: str | None = Field(default=None, max_length=64)


class EventsIn(BaseModel):
    events: list[EventIn] = Field(max_length=50)
    platform: Literal["ios", "android", "web"] = "web"


@router.post("/events", status_code=202)
def record_events(body: EventsIn, request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    limit(request, "beta_events", 120, 60, ident=str(user.id) if user else None)
    if not _analytics_on(user):
        return {"recorded": 0}
    n = 0
    for e in body.events:
        if e.name not in EVENTS:
            continue
        screen = e.screen.split("?")[0].lower() if e.screen else None
        db.add(UsageEvent(user_id=user.id if user else None, name=e.name, screen=screen if screen and SCREEN.match(screen) else None,
                          platform=body.platform, language=i18n.current()))
        n += 1
    db.commit()
    return {"recorded": n}


class FeedbackIn(BaseModel):
    kind: Literal["idea", "problem", "praise", "other"] = "other"
    mood: Literal["love", "okay", "confused", "frustrated"] | None = None
    message: str = Field(min_length=1, max_length=4000)
    screen: str | None = Field(default=None, max_length=64)
    platform: Literal["ios", "android", "web"] = "web"
    app_version: str | None = Field(default=None, max_length=24)


@router.post("/feedback", status_code=201)
def send_feedback(body: FeedbackIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    limit(request, "beta_feedback", 20, 3600, ident=str(user.id))
    screen = body.screen.split("?")[0] if body.screen else None
    db.add(Feedback(user_id=user.id, kind=body.kind, mood=body.mood, message=body.message.strip(), screen=screen,
                    platform=body.platform, app_version=body.app_version, language=i18n.current()))
    db.commit()
    return {"status": "received"}


class WaitlistIn(BaseModel):
    email: EmailStr
    platform: Literal["iphone", "android", "web"] | None = None


@router.post("/waitlist", status_code=201)
def join_waitlist(body: WaitlistIn, request: Request, db: Session = Depends(get_db)):
    limit(request, "beta_waitlist", 5, 3600)
    db.add(WaitlistEntry(email=body.email.lower(), platform=body.platform, language=i18n.current()))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()   # already on the list: same answer, so the form never reveals who signed up
    return {"status": "added"}


@router.get("/status")
def beta_status():
    s = get_settings()
    return {"invite_only": bool(s.invite_codes), "premium_free": s.beta_premium, "twin": s.twin_enabled}


# --- Admin ----------------------------------------------------------------------------------------------------

@admin_router.get("/overview")
def overview(days: int = 30, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    days = max(1, min(days, 180))
    now = utcnow()
    since = now - timedelta(days=days)
    q = db.query(UsageEvent).filter(UsageEvent.created_at >= since)
    active = lambda d: db.query(func.count(distinct(UsageEvent.user_id))).filter(  # noqa: E731
        UsageEvent.created_at >= now - timedelta(days=d), UsageEvent.user_id.isnot(None)).scalar() or 0
    by_name = dict(q.with_entities(UsageEvent.name, func.count()).group_by(UsageEvent.name).all())
    users_by_name = dict(q.with_entities(UsageEvent.name, func.count(distinct(UsageEvent.user_id))).group_by(UsageEvent.name).all())
    screens = q.filter(UsageEvent.name == "screen_view").with_entities(UsageEvent.screen, func.count()).group_by(
        UsageEvent.screen).order_by(func.count().desc()).limit(20).all()
    platforms = dict(q.with_entities(UsageEvent.platform, func.count(distinct(UsageEvent.user_id))).group_by(UsageEvent.platform).all())
    languages = dict(q.with_entities(UsageEvent.language, func.count(distinct(UsageEvent.user_id))).group_by(UsageEvent.language).all())
    # Returning testers: signed up at least 7 days ago and active again in the last 7 days.
    old = db.query(User.id).filter(User.created_at <= now - timedelta(days=7), User.role == "user").subquery()
    old_n = db.query(func.count()).select_from(old).scalar() or 0
    back = db.query(func.count(distinct(UsageEvent.user_id))).filter(
        UsageEvent.user_id.in_(db.query(old.c.id)), UsageEvent.created_at >= now - timedelta(days=7)).scalar() or 0
    fb = db.query(Feedback).order_by(Feedback.created_at.desc()).limit(100).all()
    return {
        "days": days,
        "testers": db.query(func.count(User.id)).filter(User.role == "user").scalar() or 0,
        "active": {"today": active(1), "last_7_days": active(7), "last_30_days": active(30)},
        "returning_after_a_week": {"eligible": old_n, "returned": back},
        "funnel": [{"step": n, "people": users_by_name.get(n, 0)} for n in FUNNEL],
        "features": sorted(({"name": k, "uses": v, "people": users_by_name.get(k, 0)} for k, v in by_name.items()),
                           key=lambda x: -x["people"]),
        "top_screens": [{"screen": s or "?", "views": n} for s, n in screens],
        "platforms": platforms, "languages": languages,
        "waitlist": db.query(func.count(WaitlistEntry.id)).scalar() or 0,
        "feedback": [{"id": str(f.id), "kind": f.kind, "mood": f.mood, "message": f.message, "screen": f.screen,
                      "platform": f.platform, "language": f.language, "status": f.status,
                      "created_at": f.created_at.isoformat()} for f in fb],
    }


@admin_router.get("/waitlist")
def waitlist(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [{"email": w.email, "platform": w.platform, "language": w.language, "created_at": w.created_at.isoformat(),
             "invited_at": w.invited_at.isoformat() if w.invited_at else None}
            for w in db.query(WaitlistEntry).order_by(WaitlistEntry.created_at)]


class FeedbackStatusIn(BaseModel):
    status: Literal["new", "read", "done"]


@admin_router.post("/feedback/{fid}")
def set_feedback_status(fid: str, body: FeedbackStatusIn, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    import uuid

    f = db.get(Feedback, uuid.UUID(fid))
    if not f:
        raise HTTPException(404, "Not found")
    f.status = body.status
    db.commit()
    return {"status": f.status}
