from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.activities import engine
from app.modules.activities.catalogue import BY_KEY
from app.modules.activities.models import ActivityFeedback
from app.modules.mood_tracking.router import latest_feeling
from app.modules.users import preferences
from app.modules.users.models import User

router = APIRouter(prefix="/activities", tags=["activities"])


def _history(db: Session, user_id) -> list[dict]:  # noqa: ANN001
    since = datetime.now(timezone.utc) - timedelta(days=60)
    rows = db.query(ActivityFeedback).filter(ActivityFeedback.user_id == user_id, ActivityFeedback.created_at >= since).all()
    today = date.today()
    return [{"key": r.activity_key, "category": BY_KEY[r.activity_key].category if r.activity_key in BY_KEY else None,
             "action": r.action, "rating": r.rating, "days_ago": (today - r.created_at.date()).days} for r in rows]


def suggest_for(db: Session, user: User, exclude: set[str] | None = None) -> dict:
    e = latest_feeling(db, user.id)
    prefs = preferences.load(user.profile).activities.model_dump()
    return engine.recommend(e.feeling if e else None, e.feeling_tags if e else None, prefs, _history(db, user.id),
                            date.today(), exclude, str(user.id))


@router.get("/suggestion")
def suggestion(exclude: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return suggest_for(db, user, {k for k in exclude.split(",")[:40] if k})


class FeedbackIn(BaseModel):
    action: Literal["accepted", "skipped", "saved", "completed", "unsaved"]
    rating: int | None = Field(None, ge=1, le=5)


@router.post("/{key}/feedback")
def feedback(key: str, body: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if key not in BY_KEY:
        raise HTTPException(404, "Unknown activity")
    if body.action == "unsaved":
        db.query(ActivityFeedback).filter_by(user_id=user.id, activity_key=key, action="saved").delete()
    else:
        db.add(ActivityFeedback(user_id=user.id, activity_key=key, action=body.action,
                                rating=body.rating if body.action == "completed" else None))
    db.commit()
    return {"ok": True, "message": {"skipped": "No problem. Skipping is always fine.", "saved": "Saved for another day.",
                                    "completed": "That's lovely. Thank you for taking a moment for yourself.",
                                    "accepted": "Enjoy it. There's no right way to do it."}.get(body.action)}


@router.get("/saved")
def saved(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    keys = []
    for r in db.query(ActivityFeedback).filter_by(user_id=user.id, action="saved").order_by(ActivityFeedback.created_at.desc()):
        if r.activity_key in BY_KEY and r.activity_key not in keys:
            keys.append(r.activity_key)
    return [engine._out(engine.Scored(BY_KEY[k])) for k in keys]


@router.get("/completed")
def completed(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(ActivityFeedback).filter_by(user_id=user.id, action="completed").order_by(ActivityFeedback.created_at.desc()).limit(100).all()
    return [{"key": r.activity_key, "title": BY_KEY[r.activity_key].title, "rating": r.rating, "completed_at": r.created_at.isoformat()}
            for r in rows if r.activity_key in BY_KEY]
