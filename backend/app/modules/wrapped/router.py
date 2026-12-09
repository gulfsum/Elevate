"""EUNOIA WRAPPED — "Another month of being you."

Ready from the 1st of the following month. Built from permitted sources only. Private by default; share
cards are created only for slides the person explicitly selects, and sensitive slides can never be shared.
"""
import calendar
from collections import Counter
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.letters.generator import month_label
from app.modules.letters.router import last_month
from app.modules.users.models import User
from app.modules.wrapped import builder
from app.modules.wrapped.models import MonthlyWrapped, WrappedPreferences, WrappedShareSettings

router = APIRouter(prefix="/wrapped", tags=["wrapped"])
SOURCES = {"mood": "Check-ins", "journal": "Journal (counts only, never what you wrote)", "activities": "Activities",
           "music": "Soundtrack", "thoughts": "Favourite Daily Thoughts", "comfort": "Comfort list", "goals": "Goals and milestones"}
MONTH_RE = r"^\d{4}-(0[1-9]|1[0-2])$"


def _prefs(db: Session, user: User) -> WrappedPreferences | None:
    return db.get(WrappedPreferences, user.id)


def _bounds(month: str) -> tuple[date, date]:
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def gather(db: Session, user: User, month: str, sources: dict) -> builder.WrappedInput:
    from app.modules.activities.catalogue import BY_KEY as ACTS, CATEGORIES as ACAT
    from app.modules.activities.models import ActivityFeedback
    from app.modules.comfort.models import ComfortRevisit
    from app.modules.daily_thought.models import Thought, ThoughtFavourite
    from app.modules.journaling.models import JournalEntry
    from app.modules.mood_tracking.models import MoodEntry
    from app.modules.programmes.models import Goal, UserProgramme
    from app.modules.soundtrack.catalogue import BY_KEY as TRACKS, GENRES
    from app.modules.soundtrack.models import DailyPlaylist, MusicPreferences, SavedTrack
    from app.modules.users import preferences

    start, end = _bounds(month)
    inm = lambda dt: dt is not None and start <= (dt.date() if isinstance(dt, datetime) else dt) <= end  # noqa: E731
    d = builder.WrappedInput(month=month, month_label=month_label(month), sources=sources)
    if sources.get("mood"):
        for m in db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= start, MoodEntry.entry_date <= end):
            f = m.feeling or ("great" if m.mood >= 9 else "good" if m.mood >= 7 else "okay" if m.mood >= 5 else "not_great" if m.mood >= 3 else "struggling")
            d.mood.append({"date": m.entry_date.isoformat(), "feeling": f, "tags": m.feeling_tags or []})
    if sources.get("journal"):
        d.journal_count = sum(1 for j in db.query(JournalEntry.created_at).filter(JournalEntry.user_id == user.id) if inm(j.created_at))
    if sources.get("activities"):
        for a in db.query(ActivityFeedback).filter_by(user_id=user.id, action="completed"):
            if inm(a.created_at) and a.activity_key in ACTS:
                act = ACTS[a.activity_key]
                d.activities.append({"title": act.title, "category": act.category, "category_label": ACAT[act.category], "rating": a.rating})
    if sources.get("music"):
        def tout(k: str) -> dict:
            t = TRACKS[k]
            return {"title": t.title, "artist": t.artist, "genre_key": t.genre, "genre": GENRES[t.genre], "mood_keys": list(t.moods)}
        saved = [s for s in db.query(SavedTrack).filter_by(user_id=user.id) if s.track_key in TRACKS]
        d.saved_tracks = [tout(s.track_key) for s in saved if inm(s.created_at)]
        d.all_saved_tracks = [tout(s.track_key) for s in saved if s.created_at.date() <= end]
        pls = db.query(DailyPlaylist).filter(DailyPlaylist.user_id == user.id, DailyPlaylist.day >= start, DailyPlaylist.day <= end).all()
        d.recommended_moods = [p.meta.get("mood") for p in pls if p.meta.get("mood")]
        d.recommended_count = len({k for p in pls for k in p.track_keys})
        mp = db.get(MusicPreferences, user.id)
        d.music_prefs = mp.prefs if mp else None
    if sources.get("thoughts"):
        fav = [f for f in db.query(ThoughtFavourite).filter_by(user_id=user.id) if inm(f.created_at)]
        if fav:
            t = db.get(Thought, fav[-1].thought_id)
            d.favourite_thought = t.text if t else None
    if sources.get("comfort"):
        d.comfort_revisits = [{"category": r.category} for r in db.query(ComfortRevisit).filter(
            ComfortRevisit.user_id == user.id, ComfortRevisit.on >= start, ComfortRevisit.on <= end)]
    if sources.get("goals"):
        for g in db.query(Goal).filter_by(user_id=user.id):
            if g.status == "done" and inm(g.completed_at):
                d.goals_done.append(g.title)
            elif g.status == "active":
                d.goals_active.append(g.title)
        for p in db.query(UserProgramme).filter_by(user_id=user.id, status="completed"):
            if inm(p.ended_at):
                d.milestones.append(f"You finished your {p.length_weeks}-week programme.")
    d.activity_interests = preferences.load(user.profile).activities.interests
    return d


def _out(w: MonthlyWrapped, share: WrappedShareSettings | None) -> dict:
    return {"month": w.month, "month_label": w.metrics.get("month_label"), "metrics": w.metrics, "slides": w.slides,
            "saved": w.saved, "shared_slides": share.slide_keys if share else [], "created_at": w.created_at.isoformat(),
            "privacy": "Private to you. Nothing is shared unless you choose specific slides."}


def ready_for(db: Session, user: User) -> dict | None:
    p = _prefs(db, user)
    month = last_month()
    if not p or not p.enabled or user.created_at.date() > _bounds(month)[1]:
        return None
    w = db.query(MonthlyWrapped).filter_by(user_id=user.id, month=month).first()
    if w and w.saved:
        return None
    return {"month": month, "message": f"Your {month_label(month).split()[0]} Wrapped is here."}


@router.get("")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _prefs(db, user)
    arch = db.query(MonthlyWrapped).filter_by(user_id=user.id).order_by(MonthlyWrapped.month.desc()).all()
    return {"enabled": bool(p and p.enabled), "sources": SOURCES, "selected": (p.sources if p else {k: True for k in SOURCES}),
            "ready": ready_for(db, user), "suggested_month": last_month(),
            "archive": [{"month": w.month, "month_label": w.metrics.get("month_label"), "saved": w.saved} for w in arch]}


class PrefsIn(BaseModel):
    consent: bool
    sources: dict[str, bool]


@router.put("/preferences")
def set_prefs(body: PrefsIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.consent or any(k not in SOURCES for k in body.sources):
        raise HTTPException(422, "Wrapped needs your permission and known sources.")
    p = _prefs(db, user) or WrappedPreferences(user_id=user.id)
    p.enabled, p.sources = True, {k: bool(body.sources.get(k)) for k in SOURCES}
    db.add(p)
    db.commit()
    return {"ok": True}


@router.post("/preferences/off")
def turn_off(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _prefs(db, user)
    if p:
        p.enabled = False
        db.commit()
    return {"ok": True}


def _build(db: Session, user: User, month: str) -> MonthlyWrapped:
    p = _prefs(db, user)
    if not p or not p.enabled:
        raise HTTPException(403, "Turn on Wrapped first.")
    if month >= date.today().strftime("%Y-%m"):
        raise HTTPException(422, "Wrapped is ready once the month is over.")
    metrics, slides = builder.build(gather(db, user, month, p.sources))
    w = db.query(MonthlyWrapped).filter_by(user_id=user.id, month=month).first()
    if w:
        w.metrics, w.slides = metrics, slides
    else:
        w = MonthlyWrapped(user_id=user.id, month=month, metrics=metrics, slides=slides)
        db.add(w)
    db.commit()
    return w


class GenIn(BaseModel):
    month: str | None = Field(None, pattern=MONTH_RE)


@router.post("/generate")
def generate(body: GenIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = _build(db, user, body.month or last_month())
    return _out(w, db.get(WrappedShareSettings, w.id))


def _get(db: Session, user: User, month: str) -> MonthlyWrapped:
    w = db.query(MonthlyWrapped).filter_by(user_id=user.id, month=month).first()
    if not w:
        raise HTTPException(404, "No Wrapped for that month yet.")
    return w


@router.get("/{month}")
def get_wrapped(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = _get(db, user, month)
    return _out(w, db.get(WrappedShareSettings, w.id))


@router.post("/{month}/save")
def save(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = _get(db, user, month)
    w.saved = True
    db.commit()
    return {"ok": True}


class ShareIn(BaseModel):
    slides: list[str] = Field(max_length=12)


@router.put("/{month}/share")
def set_share(month: str, body: ShareIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    w = _get(db, user, month)
    allowed = {s["key"] for s in w.slides if s.get("shareable")}
    bad = [k for k in body.slides if k not in allowed]
    if bad:
        raise HTTPException(422, "Those slides are private and can't be shared: " + ", ".join(bad))
    s = db.get(WrappedShareSettings, w.id) or WrappedShareSettings(wrapped_id=w.id, user_id=user.id)
    s.slide_keys = list(dict.fromkeys(body.slides))
    db.add(s)
    db.commit()
    return {"shared_slides": s.slide_keys}


@router.get("/{month}/card/{key}")
def share_card(month: str, key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Minimal data for a share card, only for a slide the person selected. No journal text, moods or health data."""
    w = _get(db, user, month)
    s = db.get(WrappedShareSettings, w.id)
    if not s or key not in s.slide_keys:
        raise HTTPException(403, "Choose this slide to share first.")
    sl = next((x for x in w.slides if x["key"] == key and x.get("shareable")), None)
    if not sl:
        raise HTTPException(404, "Not found.")
    return {"brand": "EUNOIA", "month_label": w.metrics.get("month_label"), "eyebrow": sl.get("eyebrow"), "headline": sl.get("headline"),
            "sub": sl.get("sub") if key != "wins" else None, "list": sl.get("list") if key in ("wins", "next") else None,
            "visual": sl.get("visual")}


@router.delete("/{month}")
def delete(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_get(db, user, month))
    db.commit()
    return {"ok": True}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    p = db.get(WrappedPreferences, user_id)
    return {"preferences": {"enabled": p.enabled, "sources": p.sources} if p else None,
            "editions": [{"month": w.metrics.get("month"), "metrics": w.metrics, "saved": w.saved}
                         for w in db.query(MonthlyWrapped).filter_by(user_id=user_id)]}
