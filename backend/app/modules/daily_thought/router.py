import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.daily_thought import service
from app.modules.daily_thought.models import DailyThoughtShown, Thought, ThoughtFavourite
from app.modules.users.models import User

router = APIRouter(prefix="/thoughts", tags=["daily_thought"])


@router.get("/today")
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = service.today_for(db, user)
    if not t:
        raise HTTPException(404, "No thought available.")
    return service.out(db, user, t, date.today())


@router.get("/history")
def history(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(DailyThoughtShown).filter_by(user_id=user.id).order_by(DailyThoughtShown.shown_on.desc()).limit(60).all()
    return [service.out(db, user, db.get(Thought, r.thought_id), r.shown_on) for r in rows]


@router.get("/favourites")
def favourites(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(ThoughtFavourite).filter_by(user_id=user.id).order_by(ThoughtFavourite.created_at.desc()).all()
    return [service.out(db, user, db.get(Thought, r.thought_id)) for r in rows]


def _thought(db: Session, tid: uuid.UUID) -> Thought:
    t = db.get(Thought, tid)
    if not t or not t.active:
        raise HTTPException(404, "Not found")
    return t


@router.put("/{tid}/favourite")
def favourite(tid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = _thought(db, tid)
    if not db.query(ThoughtFavourite).filter_by(user_id=user.id, thought_id=t.id).first():
        db.add(ThoughtFavourite(user_id=user.id, thought_id=t.id))
        db.commit()
    return service.out(db, user, t)


@router.delete("/{tid}/favourite")
def unfavourite(tid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = _thought(db, tid)
    db.query(ThoughtFavourite).filter_by(user_id=user.id, thought_id=t.id).delete()
    db.commit()
    return service.out(db, user, t)
