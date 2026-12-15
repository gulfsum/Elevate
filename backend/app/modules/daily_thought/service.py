import hashlib
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import i18n
from app.modules.daily_thought.content import ARABIC, ORIGINAL
from app.modules.daily_thought.models import DailyThoughtShown, Thought, ThoughtFavourite

NO_REPEAT_DAYS = 45
ORIGINAL_LABEL = "An original EUNOIA reflection"


def seed(db: Session) -> int:
    existing = set(db.scalars(select(Thought.text)))
    n = 0
    for lang, rows in (("en", ORIGINAL), ("ar", ARABIC)):
        for text, category, tone in rows:
            if text not in existing:
                db.add(Thought(text=text, category=category, tone=tone, attribution="original", source=ORIGINAL_LABEL,
                               language=lang))
                n += 1
    db.commit()
    return n


def usable(db: Session, language: str = "en") -> list[Thought]:
    """Original reflections, plus attributed quotes only once verified."""
    rows = db.query(Thought).filter(Thought.active.is_(True), Thought.language == language).order_by(Thought.text).all()
    return [t for t in rows if t.attribution == "original" or t.verified]


def pick(candidates: list[Thought], recent_ids: set, user_id, day: date) -> Thought | None:
    """Deterministic per user and day; avoids anything shown in the last NO_REPEAT_DAYS days when possible."""
    pool = [t for t in candidates if t.id not in recent_ids] or candidates
    if not pool:
        return None
    h = int(hashlib.sha256(f"{user_id}:{day.isoformat()}".encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def today_for(db: Session, user, day: date | None = None) -> Thought | None:  # noqa: ANN001
    day = day or date.today()
    lang = i18n.current()   # the language the app asked for (Accept-Language)
    shown = db.query(DailyThoughtShown).filter_by(user_id=user.id, shown_on=day).first()
    candidates = usable(db, lang) or usable(db, "en")
    if shown:
        t = db.get(Thought, shown.thought_id)
        if t is None or t.language == lang or not candidates:
            return t
        # Switched language today: the same deterministic pick in the other language, so it stays stable all day.
        return pick(candidates, set(), user.id, day)
    recent = {r.thought_id for r in db.query(DailyThoughtShown).filter(
        DailyThoughtShown.user_id == user.id, DailyThoughtShown.shown_on >= day - timedelta(days=NO_REPEAT_DAYS))}
    t = pick(candidates, recent, user.id, day)
    if t:
        db.add(DailyThoughtShown(user_id=user.id, thought_id=t.id, shown_on=day))
        db.commit()
    return t


def out(db: Session, user, t: Thought, shown_on: date | None = None) -> dict:  # noqa: ANN001
    fav = db.query(ThoughtFavourite).filter_by(user_id=user.id, thought_id=t.id).first() is not None
    return {"id": str(t.id), "text": t.text, "category": t.category, "tone": t.tone, "attribution": t.attribution,
            "author": t.author if t.attribution == "attributed" else None,
            "source": t.source if t.attribution == "attributed" else ORIGINAL_LABEL,
            "language": t.language, "favourite": fav, "shown_on": shown_on.isoformat() if shown_on else None}
