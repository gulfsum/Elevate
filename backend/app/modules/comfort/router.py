"""MY COMFORT LIST — "Little things that make life feel a little lighter."

The person builds it. EUNOIA never invents items, never stores contact details for people, and never contacts
anyone. Suggestions are optional, come only from the person's own non-private items, and only suggest a place
if they marked it as easy and safe to reach.
"""
import hashlib
import uuid
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.comfort.models import ComfortCategory, ComfortItem, ComfortRevisit
from app.modules.mood_tracking.router import latest_feeling
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.users.models import User

router = APIRouter(prefix="/comfort", tags=["comfort_list"])

CATEGORIES = {
    "places": {"title": "Places", "hint": "A coffee shop, a beach, a driving route, a park…", "icon": "📍"},
    "people": {"title": "People", "hint": "Someone you enjoy talking to. Just a name or a nickname is enough.", "icon": "🤍"},
    "music": {"title": "Music", "hint": "Songs, artists or playlists that mean something.", "icon": "🎵"},
    "entertainment": {"title": "Movies & Entertainment", "hint": "Comfort films, series, books…", "icon": "🎬"},
    "pleasures": {"title": "Simple Pleasures", "hint": "Morning coffee, sunsets, cooking, a drive…", "icon": "☕"},
    "reminders": {"title": "Personal Reminders", "hint": "Things you're proud of, reasons to keep going…", "icon": "✉️"},
}
MAX_PHOTO = 400_000  # characters of data URI (~300 KB image)

TEMPLATES = {
    "places": "You saved {t} as a place that feels good. If it's easy to get to today, it could be a lovely way to spend a little time.",
    "music": "You saved {t} on your comfort list. Maybe today is a good day to listen to it again.",
    "entertainment": "You saved {t} as one of your comfort favourites. Perhaps tonight is a good time to enjoy it again.",
    "pleasures": "{t} is on your comfort list. Could there be room for a little of it today?",
    "reminders": "Something you wrote for yourself: {t}",
    "custom": "Something from your comfort list: {t}.",
}


def _cat_key_ok(db: Session, user: User, key: str) -> bool:
    if key in CATEGORIES:
        return True
    if key.startswith("custom:"):
        try:
            cid = uuid.UUID(key.split(":", 1)[1])
        except ValueError:
            return False
        c = db.get(ComfortCategory, cid)
        return bool(c and c.user_id == user.id)
    return False


def _custom(db: Session, user_id) -> list[ComfortCategory]:  # noqa: ANN001
    return db.query(ComfortCategory).filter_by(user_id=user_id).order_by(ComfortCategory.created_at).all()


def _out(i: ComfortItem) -> dict:
    return {"id": str(i.id), "category": i.category, "title": i.title, "description": i.description, "notes": i.notes,
            "photo": i.photo, "favourite": i.favourite, "private": i.private, "easy_to_reach": i.easy_to_reach,
            "created_at": i.created_at.isoformat()}


def _item(db: Session, user: User, iid: uuid.UUID) -> ComfortItem:
    i = db.get(ComfortItem, iid)
    if not i or i.user_id != user.id:
        raise HTTPException(404, "Not found.")
    return i


@router.get("")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    items = db.query(ComfortItem).filter_by(user_id=user.id).order_by(ComfortItem.favourite.desc(), ComfortItem.created_at.desc()).all()
    cats = [{"key": k, **v, "custom": False} for k, v in CATEGORIES.items()]
    cats += [{"key": f"custom:{c.id}", "title": c.name, "hint": "", "icon": "✦", "custom": True} for c in _custom(db, user.id)]
    return {"categories": cats, "items": [_out(i) for i in items],
            "privacy_note": "Only you can see your list. Private items are never suggested or used anywhere else. "
                            "EUNOIA never contacts anyone on it."}


class ItemIn(BaseModel):
    category: str = Field(max_length=48)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(None, max_length=2000)
    notes: str | None = Field(None, max_length=4000)
    photo: str | None = Field(None, max_length=MAX_PHOTO)
    favourite: bool = False
    private: bool = False
    easy_to_reach: bool = False

    @field_validator("photo")
    @classmethod
    def _img(cls, v: str | None) -> str | None:
        if v and not v.startswith(("data:image/jpeg;base64,", "data:image/png;base64,", "data:image/webp;base64,")):
            raise ValueError("Photos must be a JPEG, PNG or WebP image.")
        return v or None


def _check(db: Session, user: User, body: ItemIn) -> dict | None:
    if not _cat_key_ok(db, user, body.category):
        raise HTTPException(422, "Unknown category.")
    risk = detector.assess_text(" ".join(filter(None, [body.title, body.description, body.notes])))
    safety.record(db, user.id, "comfort_list", risk)
    return safety.build_response(risk, user.profile.country if user.profile else None)


@router.post("/items", status_code=201)
def create(body: ItemIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _check(db, user, body)
    i = ComfortItem(user_id=user.id, **body.model_dump())
    if i.category != "places":
        i.easy_to_reach = False
    db.add(i)
    db.commit()
    return {"item": _out(i), "safety": s}


@router.put("/items/{iid}")
def update(iid: uuid.UUID, body: ItemIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = _item(db, user, iid)
    s = _check(db, user, body)
    for k, v in body.model_dump().items():
        setattr(i, k, v)
    if i.category != "places":
        i.easy_to_reach = False
    db.commit()
    return {"item": _out(i), "safety": s}


class FavIn(BaseModel):
    favourite: bool


@router.patch("/items/{iid}/favourite")
def favourite(iid: uuid.UUID, body: FavIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = _item(db, user, iid)
    i.favourite = body.favourite
    db.commit()
    return _out(i)


@router.post("/items/{iid}/revisited")
def revisited(iid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The person did the thing. Once per item per day."""
    i = _item(db, user, iid)
    if not db.query(ComfortRevisit).filter_by(user_id=user.id, item_id=i.id, on=date.today()).first():
        db.add(ComfortRevisit(user_id=user.id, item_id=i.id, category=i.category, on=date.today()))
        db.commit()
    return {"ok": True}


@router.delete("/items/{iid}")
def delete(iid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_item(db, user, iid))
    db.commit()
    return {"ok": True}


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)


@router.post("/categories", status_code=201)
def add_category(body: CategoryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if len(_custom(db, user.id)) >= 12:
        raise HTTPException(422, "You can have up to 12 custom categories.")
    c = ComfortCategory(user_id=user.id, name=body.name.strip())
    db.add(c)
    db.commit()
    return {"key": f"custom:{c.id}", "title": c.name, "custom": True}


@router.put("/categories/{cid}")
def rename_category(cid: uuid.UUID, body: CategoryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(ComfortCategory, cid)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Not found.")
    c.name = body.name.strip()
    db.commit()
    return {"key": f"custom:{c.id}", "title": c.name, "custom": True}


@router.delete("/categories/{cid}")
def delete_category(cid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Deleting a custom category keeps its items: they move to Simple Pleasures so nothing is lost by accident."""
    c = db.get(ComfortCategory, cid)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Not found.")
    db.query(ComfortItem).filter_by(user_id=user.id, category=f"custom:{c.id}").update({"category": "pleasures"})
    db.delete(c)
    db.commit()
    return {"ok": True}


def suggestion(db: Session, user: User, mark: bool = True, exclude: set[str] | None = None) -> dict | None:
    """One gentle, optional suggestion from the person's own list, or None.

    Never a private item, never a person (we don't nudge anyone to contact someone), places only when marked easy
    to reach, and on a hard day we lean on reminders and familiar comforts rather than going somewhere.
    """
    today = date.today()
    e = latest_feeling(db, user.id)
    hard = bool(e and e.feeling in ("not_great", "struggling"))
    items = [i for i in db.query(ComfortItem).filter_by(user_id=user.id, private=False)
             if i.category != "people" and (i.category != "places" or (i.easy_to_reach and not hard))
             and str(i.id) not in (exclude or set())]
    if not items:
        return None
    todays = next((i for i in items if i.last_suggested_on == today), None)
    if todays:
        chosen = todays
    else:
        fresh = [i for i in items if not i.last_suggested_on or i.last_suggested_on < today - timedelta(days=5)] or items
        def rank(i: ComfortItem) -> float:
            base = 2.0 if i.favourite else 0.0
            if hard and i.category in ("reminders", "music", "entertainment"):
                base += 1.5
            return base + int(hashlib.sha256(f"{user.id}:{today}:{i.id}".encode()).hexdigest()[:6], 16) / 0xFFFFFF
        chosen = max(fresh, key=rank)
        if mark:
            chosen.last_suggested_on = today
            db.commit()
    tpl = TEMPLATES.get(chosen.category, TEMPLATES["custom"])
    title = chosen.title if chosen.category == "reminders" else f"“{chosen.title}”"
    return {"item": _out(chosen), "message": tpl.format(t=title), "question": "Would you like to revisit something from your comfort list today?"}


@router.get("/suggestion")
def get_suggestion(another: str = "", db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    excl = {x for x in another.split(",")[:20] if x}
    if excl:
        return {"suggestion": suggestion(db, user, mark=False, exclude=excl)}
    return {"suggestion": suggestion(db, user)}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    return {"categories": [{"id": str(c.id), "name": c.name} for c in _custom(db, user_id)],
            "items": [_out(i) for i in db.query(ComfortItem).filter_by(user_id=user_id)],
            "revisits": [{"item_id": str(r.item_id), "on": r.on.isoformat()} for r in db.query(ComfortRevisit).filter_by(user_id=user_id)]}


def items_for_letter(db: Session, user_id) -> list[ComfortItem]:  # noqa: ANN001
    return db.query(ComfortItem).filter_by(user_id=user_id, private=False).all()
