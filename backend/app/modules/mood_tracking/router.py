import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.mood_tracking.models import MoodEntry
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/mood", tags=["mood_tracking"])
METRICS = ("mood", "stress", "energy", "sleep_quality", "motivation", "anxiety")


class MoodIn(BaseModel):
    mood: int = Field(ge=1, le=10)
    stress: int = Field(ge=1, le=10)
    energy: int = Field(ge=1, le=10)
    sleep_quality: int = Field(ge=1, le=10)
    motivation: int = Field(ge=1, le=10)
    anxiety: int = Field(ge=1, le=10)
    note: str | None = Field(None, max_length=2000)
    entry_date: date | None = None


def _out(e: MoodEntry) -> dict:
    return {"id": str(e.id), "entry_date": e.entry_date.isoformat(), "created_at": e.created_at.isoformat(),
            **{m: getattr(e, m) for m in METRICS}, "note": e.note, "feeling": e.feeling, "feeling_tags": e.feeling_tags or []}


FEELINGS: dict[str, tuple[int, str, str]] = {
    # feeling: (mood score 1-10 for trends, label, supportive response)
    "great": (9, "Great", "Lovely. Enjoy it, and notice what's helping today."),
    "good": (7, "Good", "Glad to hear it. Thank you for checking in."),
    "okay": (5, "Okay", "Thank you for checking in. Okay is a perfectly fine place to be."),
    "not_great": (3, "Not great", "Thank you for being honest. You don't need to have everything figured out today."),
    "struggling": (2, "Struggling", "Thank you for telling me. That sounds hard, and you don't have to carry it alone. "
                                    "If things feel like too much, support is here any time."),
}
FEELING_TAGS = ("tired", "anxious", "lonely", "unmotivated", "overwhelmed", "stressed", "energetic")


class QuickIn(BaseModel):
    feeling: Literal["great", "good", "okay", "not_great", "struggling"]
    tags: list[Literal["tired", "anxious", "lonely", "unmotivated", "overwhelmed", "stressed", "energetic"]] = Field(default_factory=list, max_length=7)
    note: str | None = Field(None, max_length=2000)


def latest_feeling(db: Session, user_id, day: date | None = None) -> MoodEntry | None:  # noqa: ANN001
    return db.query(MoodEntry).filter(MoodEntry.user_id == user_id, MoodEntry.entry_date == (day or date.today()),
                                      MoodEntry.feeling.isnot(None)).order_by(MoodEntry.created_at.desc()).first()


@router.post("/quick")
def quick(body: QuickIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """One-tap check-in. Re-tapping later the same day updates it rather than adding another entry."""
    score, label, response = FEELINGS[body.feeling]
    risk = detector.assess_text(body.note)
    safety.record(db, user.id, "mood_note", risk)
    e = latest_feeling(db, user.id)
    if e:
        e.feeling, e.feeling_tags, e.mood = body.feeling, sorted(set(body.tags)), score
        if body.note is not None:
            e.note = body.note
    else:
        e = MoodEntry(user_id=user.id, entry_date=date.today(), mood=score, feeling=body.feeling,
                      feeling_tags=sorted(set(body.tags)), note=body.note)
        db.add(e)
    db.commit()
    return {"entry": _out(e), "label": label, "response": response, "offer_support": body.feeling == "struggling",
            "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


@router.post("", status_code=201)
def check_in(body: MoodIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = body.entry_date or date.today()
    if d > date.today() or d < date.today() - timedelta(days=7):
        raise HTTPException(422, "Check-ins can be recorded for today or the past week.")
    per_day = user_limits(db, user.id)["checkins_per_day"]
    if db.query(MoodEntry).filter_by(user_id=user.id, entry_date=d).count() >= per_day:
        raise HTTPException(402, "You've reached today's check-in limit on your plan." if per_day == 1
                            else "You've reached today's check-in limit.")
    risk = detector.assess_text(body.note)
    safety.record(db, user.id, "mood_note", risk)
    e = MoodEntry(user_id=user.id, entry_date=d, note=body.note, **{m: getattr(body, m) for m in METRICS})
    db.add(e)
    db.commit()
    return {"entry": _out(e), "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


@router.get("")
def history(days: int = 30, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    days = max(1, min(days, 366))
    since = date.today() - timedelta(days=days - 1)
    rows = db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= since) \
        .order_by(MoodEntry.entry_date, MoodEntry.created_at).all()
    return [_out(e) for e in rows]


@router.get("/today")
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(MoodEntry).filter_by(user_id=user.id, entry_date=date.today()).order_by(MoodEntry.created_at).all()
    return {"entries": [_out(e) for e in rows], "limit": user_limits(db, user.id)["checkins_per_day"]}


@router.delete("/{entry_id}")
def delete(entry_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    e = db.get(MoodEntry, entry_id)
    if not e or e.user_id != user.id:
        raise HTTPException(404, "Entry not found")
    db.delete(e)
    db.commit()
    return {"ok": True}
