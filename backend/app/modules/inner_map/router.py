"""My Inner Map: link situations, thoughts, emotions, body sensations, actions and helpful responses.

Private to the person. Every field is optional, editable and deletable. Free text passes through the safety detector.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.inner_map.models import InnerMapEntry, InnerMapObservation
from app.modules.inner_map.patterns import patterns
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.users.models import User

router = APIRouter(prefix="/inner-map", tags=["inner_map"])

EMOTIONS = ["Anxious", "Sad", "Angry", "Ashamed", "Lonely", "Overwhelmed", "Numb", "Frustrated", "Guilty", "Hurt",
            "Calm", "Hopeful", "Relieved", "Content"]
SITUATIONS = ["Work or study", "Family", "Partner", "Friends", "Alone", "Social media", "Health", "Money", "Morning",
              "Evening", "Night"]
HELPED = ["Grounding", "A walk", "Talking to someone", "Writing", "Breathing", "Rest", "Prayer", "Music", "A kinder thought",
          "Doing something small"]
EXAMPLES = [
    {"situation": "My manager asked to 'have a quick chat' tomorrow.", "situation_tags": ["Work or study", "Evening"],
     "thoughts": "I'm in trouble. I must have done something wrong.", "emotions": ["Anxious"], "intensity": 7,
     "sensations": "Tight chest, couldn't settle.", "behaviours": "Scrolled for two hours and slept badly.",
     "coping": "Talked to my sister.", "helped_tags": ["Talking to someone"],
     "helpful_response": "I don't know what it's about yet. Most chats are ordinary. I can ask in the morning."},
    {"situation": "Saw friends' photos from a dinner I wasn't invited to.", "situation_tags": ["Social media", "Friends"],
     "thoughts": "Nobody really wants me around.", "emotions": ["Lonely", "Hurt"], "intensity": 6,
     "sensations": "Heavy, tired.", "behaviours": "Didn't reply to anyone that evening.", "coping": "Went for a walk.",
     "helped_tags": ["A walk"], "helpful_response": "One dinner doesn't mean nobody cares. I could suggest a plan myself."},
]


class EntryIn(BaseModel):
    situation: str | None = Field(None, max_length=2000)
    situation_tags: list[str] = Field(default_factory=list, max_length=6)
    thoughts: str | None = Field(None, max_length=2000)
    emotions: list[str] = Field(default_factory=list, max_length=6)
    intensity: int | None = Field(None, ge=0, le=10)
    sensations: str | None = Field(None, max_length=1000)
    behaviours: str | None = Field(None, max_length=1000)
    coping: str | None = Field(None, max_length=1000)
    helped_tags: list[str] = Field(default_factory=list, max_length=6)
    helpful_response: str | None = Field(None, max_length=2000)


TEXT = ("situation", "thoughts", "sensations", "behaviours", "coping", "helpful_response")


def _out(e: InnerMapEntry) -> dict:
    return {"id": str(e.id), "created_at": e.created_at.isoformat(), "situation": e.situation,
            "situation_tags": e.situation_tags or [], "thoughts": e.thoughts, "emotions": e.emotions or [],
            "intensity": e.intensity, "sensations": e.sensations, "behaviours": e.behaviours, "coping": e.coping,
            "helped_tags": e.helped_tags or [], "helpful_response": e.helpful_response}


def _owned(db: Session, user: User, entry_id: uuid.UUID) -> InnerMapEntry:
    e = db.get(InnerMapEntry, entry_id)
    if not e or e.user_id != user.id:
        raise HTTPException(404, "Not found")
    return e


def _apply(e: InnerMapEntry, body: EntryIn) -> None:
    for k, v in body.model_dump().items():
        if isinstance(v, list):
            v = [str(x)[:40] for x in v]
        elif isinstance(v, str):
            v = v.strip() or None
        setattr(e, k, v)


def _risk(db: Session, user: User, body: EntryIn) -> dict | None:
    risk = detector.assess_text(" ".join(getattr(body, k) or "" for k in TEXT) or None)
    safety.record(db, user.id, "inner_map", risk)
    return safety.build_response(risk, user.profile.country if user.profile else None)


@router.get("/guide")
def guide(user: User = Depends(get_current_user)):
    return {"emotions": EMOTIONS, "situations": SITUATIONS, "helped": HELPED, "examples": EXAMPLES,
            "privacy": "Your Inner Map is private. It is never used by EUNOIA Twin, matching or advertising, and you can "
                       "edit or delete anything at any time."}


@router.get("/entries")
def entries(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(InnerMapEntry).filter_by(user_id=user.id).order_by(InnerMapEntry.created_at.desc()).all()
    return [_out(e) for e in rows]


@router.post("/entries", status_code=201)
def create(body: EntryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not any([body.situation, body.thoughts, body.emotions, body.sensations, body.behaviours, body.coping,
                body.helpful_response]):
        raise HTTPException(422, "Add at least one part of the map.")
    e = InnerMapEntry(user_id=user.id)
    _apply(e, body)
    db.add(e)
    s = _risk(db, user, body)
    db.commit()
    return {**_out(e), "safety": s}


@router.put("/entries/{entry_id}")
def update(entry_id: uuid.UUID, body: EntryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    e = _owned(db, user, entry_id)
    _apply(e, body)
    s = _risk(db, user, body)
    db.commit()
    return {**_out(e), "safety": s}


@router.delete("/entries/{entry_id}")
def delete(entry_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_owned(db, user, entry_id))
    db.commit()
    return {"ok": True}


@router.get("/patterns")
def get_patterns(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(InnerMapEntry).filter_by(user_id=user.id).all()
    out = patterns([_out(e) for e in rows])
    obs = db.query(InnerMapObservation).filter_by(user_id=user.id).order_by(InnerMapObservation.created_at.desc()).all()
    out["observations"] = [{"id": str(o.id), "text": o.text, "source": "user", "created_at": o.created_at.isoformat()} for o in obs]
    return out


class ObservationIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


@router.post("/observations", status_code=201)
def add_observation(body: ObservationIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    o = InnerMapObservation(user_id=user.id, text=body.text.strip(), source="user")
    db.add(o)
    risk = detector.assess_text(body.text)
    safety.record(db, user.id, "inner_map", risk)
    db.commit()
    return {"id": str(o.id), "text": o.text, "source": "user",
            "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


@router.put("/observations/{obs_id}")
def edit_observation(obs_id: uuid.UUID, body: ObservationIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    o = db.get(InnerMapObservation, obs_id)
    if not o or o.user_id != user.id:
        raise HTTPException(404, "Not found")
    o.text = body.text.strip()
    db.commit()
    return {"id": str(o.id), "text": o.text, "source": "user"}


@router.delete("/observations/{obs_id}")
def delete_observation(obs_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    o = db.get(InnerMapObservation, obs_id)
    if not o or o.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(o)
    db.commit()
    return {"ok": True}


@router.delete("")
def delete_all(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(InnerMapEntry).filter_by(user_id=user.id).delete()
    db.query(InnerMapObservation).filter_by(user_id=user.id).delete()
    db.commit()
    return {"ok": True}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    return {"entries": [_out(e) for e in db.query(InnerMapEntry).filter_by(user_id=user_id)],
            "observations": [{"text": o.text, "created_at": o.created_at.isoformat()}
                             for o in db.query(InnerMapObservation).filter_by(user_id=user_id)]}
