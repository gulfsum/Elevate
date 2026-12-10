import random
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.journaling.models import JournalEntry
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/journal", tags=["journaling"])

# Guided prompts (Premium+). Written for Elevate; reflective, non-diagnostic.
# Everyday prompts, free on every plan. Always optional.
EVERYDAY = ["What has been on your mind lately?", "What is something you wish people understood about you?",
            "What made you smile today?", "What are you finding difficult to let go of?",
            "What do you need more of this week?", "What are three small things you're grateful for today?"]
PROMPTS = {
    "gratitude": ["What is one small thing that went okay today?", "Who or what are you grateful for this week, and why?"],
    "self_compassion": ["What would you say to a close friend going through what you're going through?",
                        "Where were you hard on yourself today? What would a kinder response sound like?"],
    "patterns": ["What situation affected your mood today? What thoughts came up?", "Is there a feeling that keeps returning lately? When does it show up?"],
    "values": ["What mattered to you today? Did you act in line with it?", "What would a meaningful week look like for you?"],
    "worry": ["What's on your mind right now? Which parts can you act on, and which can you set down?"],
    "strengths": ["What did you handle better than you expected recently?", "What strengths helped you get through a hard moment?"],
    "relationships": ["When did you feel connected to someone recently?", "Is there something you need from someone that you haven't said?"],
}
TAGS = ("gratitude", "self_compassion", "patterns", "values", "worry", "strengths", "relationships", "sleep", "work", "family")


class EntryIn(BaseModel):
    title: str | None = Field(None, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    prompt: str | None = Field(None, max_length=300)
    tags: list[str] = Field(default_factory=list, max_length=10)
    mood: int | None = Field(None, ge=1, le=10)
    kind: Literal["free", "gratitude", "reflection"] = "free"


def _out(e: JournalEntry, full: bool = True) -> dict:
    d = {"id": str(e.id), "title": e.title, "prompt": e.prompt, "tags": e.tags, "mood": e.mood, "kind": e.kind or "free",
         "favourite": bool(e.favourite), "created_at": e.created_at.isoformat(), "updated_at": e.updated_at.isoformat()}
    d["body"] = e.body if full else (e.body[:180] + ("…" if len(e.body) > 180 else ""))
    return d


@router.get("/prompts")
def prompts(category: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user_limits(db, user.id)["guided_journaling"]:
        return {"locked": True, "prompts": EVERYDAY, "everyday": EVERYDAY, "categories": []}
    if category and category in PROMPTS:
        return {"locked": False, "prompts": PROMPTS[category], "everyday": EVERYDAY, "categories": list(PROMPTS)}
    return {"locked": False, "prompts": [random.choice(v) for v in PROMPTS.values()], "everyday": EVERYDAY, "categories": list(PROMPTS)}


@router.get("")
def list_entries(tag: str | None = None, q: str | None = None, kind: str | None = None, favourite: bool = False,
                 day: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"), db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    """Entries are encrypted, so search runs here, over this person's own decrypted entries only."""
    query = db.query(JournalEntry).filter_by(user_id=user.id).order_by(JournalEntry.created_at.desc())
    needle = (q or "").strip().lower()[:100]
    rows = [e for e in query.limit(1000) if (not tag or tag in (e.tags or [])) and (not kind or (e.kind or "free") == kind)
            and (not favourite or e.favourite) and (not day or e.created_at.date().isoformat() == day)
            and (not needle or needle in f"{e.title or ''} {e.body} {e.prompt or ''}".lower())]
    return [_out(e, full=False) for e in rows]


def _clean_tags(tags: list[str]) -> list[str]:
    return [t for t in dict.fromkeys(tags) if t in TAGS]


@router.post("", status_code=201)
def create(body: EntryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    risk = detector.assess_text(f"{body.title or ''} {body.body}")
    safety.record(db, user.id, "journal", risk)
    e = JournalEntry(user_id=user.id, title=body.title, body=body.body, prompt=body.prompt, tags=_clean_tags(body.tags), mood=body.mood, kind=body.kind)
    db.add(e)
    db.commit()
    return {"entry": _out(e), "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


def _own(db: Session, user: User, eid: uuid.UUID) -> JournalEntry:
    e = db.get(JournalEntry, eid)
    if not e or e.user_id != user.id:
        raise HTTPException(404, "Entry not found")
    return e


@router.get("/calendar")
def calendar(month: str = Query(pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Which days of a month have entries (counts only, no content)."""
    days: dict[str, int] = {}
    for e in db.query(JournalEntry).filter_by(user_id=user.id).limit(5000):
        d = e.created_at.date().isoformat()
        if d.startswith(month):
            days[d] = days.get(d, 0) + 1
    return {"month": month, "days": days}


class FavIn(BaseModel):
    favourite: bool


@router.patch("/{entry_id}/favourite")
def set_favourite(entry_id: uuid.UUID, body: FavIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    e = _own(db, user, entry_id)
    e.favourite = body.favourite
    db.commit()
    return {"ok": True, "favourite": e.favourite}


@router.get("/{entry_id}")
def get_entry(entry_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _out(_own(db, user, entry_id))


@router.put("/{entry_id}")
def update(entry_id: uuid.UUID, body: EntryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    e = _own(db, user, entry_id)
    risk = detector.assess_text(f"{body.title or ''} {body.body}")
    safety.record(db, user.id, "journal", risk)
    e.title, e.body, e.prompt, e.tags, e.mood, e.kind = body.title, body.body, body.prompt, _clean_tags(body.tags), body.mood, body.kind
    db.commit()
    return {"entry": _out(e), "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


@router.delete("/{entry_id}")
def delete(entry_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_own(db, user, entry_id))
    db.commit()
    return {"ok": True}
