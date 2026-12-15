"""A LETTER TO MYSELF — "Look how far you've come."

A private monthly letter, written only from sources the person allowed, minus any entries they excluded.
Consent comes first. Letters are editable, exportable and deletable, and never shared automatically.
"""
import calendar
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.letters import generator
from app.modules.letters.models import MonthlyLetter, MonthlyLetterPermission, MonthlyReflectionSource
from app.modules.users.models import User, audit

router = APIRouter(prefix="/letters", tags=["letters"])
MONTH_RE = r"^\d{4}-(0[1-9]|1[0-2])$"


def last_month(today: date | None = None) -> str:
    t = today or date.today()
    y, m = (t.year, t.month - 1) if t.month > 1 else (t.year - 1, 12)
    return f"{y:04d}-{m:02d}"


def _bounds(month: str) -> tuple[date, date]:
    y, m = map(int, month.split("-"))
    return date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])


def _perm(db: Session, user: User) -> MonthlyLetterPermission | None:
    return db.get(MonthlyLetterPermission, user.id)


def _excluded(db: Session, user_id) -> set[tuple[str, str]]:  # noqa: ANN001
    return {(r.source_type, r.source_id) for r in db.query(MonthlyReflectionSource).filter_by(user_id=user_id, excluded=True)}


def collect(db: Session, user: User, month: str, sources: dict[str, bool], include_excluded: bool = False) -> generator.MonthData:
    """Gather the month's records from allowed sources only. Each item keeps its id so it can be excluded."""
    from app.modules.activities.catalogue import BY_KEY as ACTS
    from app.modules.activities.models import ActivityFeedback
    from app.modules.comfort.models import ComfortItem
    from app.modules.journaling.models import JournalEntry
    from app.modules.mood_tracking.models import MoodEntry
    from app.modules.programmes.models import ActivityCompletion, Goal, UserProgramme

    start, end = _bounds(month)
    ex = set() if include_excluded else _excluded(db, user.id)
    keep = lambda t, i: (t, str(i)) not in ex  # noqa: E731
    in_month = lambda dt: dt is not None and start <= (dt.date() if isinstance(dt, datetime) else dt) <= end  # noqa: E731
    d = generator.MonthData(month=month)
    if sources.get("journal"):
        for j in db.query(JournalEntry).filter_by(user_id=user.id):
            if in_month(j.created_at) and keep("journal", j.id):
                d.journal.append({"id": str(j.id), "date": j.created_at.date().isoformat(), "title": j.title, "kind": j.kind,
                                  "tags": j.tags or [], "excerpt": (j.body or "").split("\n")[0]})
    if sources.get("mood"):
        for m in db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= start, MoodEntry.entry_date <= end):
            if keep("mood", m.id):
                feeling = m.feeling or ("great" if m.mood >= 9 else "good" if m.mood >= 7 else "okay" if m.mood >= 5 else
                                        "not_great" if m.mood >= 3 else "struggling")
                d.mood.append({"id": str(m.id), "date": m.entry_date.isoformat(), "feeling": feeling, "tags": m.feeling_tags or []})
    if sources.get("activities"):
        for a in db.query(ActivityFeedback).filter_by(user_id=user.id, action="completed"):
            if in_month(a.created_at) and keep("activities", a.id) and a.activity_key in ACTS:
                d.activities.append({"id": str(a.id), "date": a.created_at.date().isoformat(), "title": ACTS[a.activity_key].title,
                                     "rating": a.rating})
    if sources.get("goals"):
        for g in db.query(Goal).filter_by(user_id=user.id):
            if not keep("goals", g.id):
                continue
            if g.status == "done" and in_month(g.completed_at):
                d.goals_done.append({"id": str(g.id), "title": g.title})
            elif g.status == "active":
                d.goals_active.append({"id": str(g.id), "title": g.title})
    if sources.get("milestones"):
        progs = {p.id: p for p in db.query(UserProgramme).filter_by(user_id=user.id)}
        done = [c for c in db.query(ActivityCompletion).filter_by(user_id=user.id) if in_month(c.completed_at if hasattr(c, "completed_at") else None)]
        if done and keep("milestones", f"exercises:{month}"):
            d.milestones.append({"id": f"exercises:{month}", "text": f"You completed {generator._n(len(done), 'programme exercise')}."})
        for p in progs.values():
            if p.status == "completed" and in_month(p.ended_at) and keep("milestones", p.id):
                d.milestones.append({"id": str(p.id), "text": f"You finished your {p.length_weeks}-week programme."})
    if sources.get("comfort"):
        for c in db.query(ComfortItem).filter_by(user_id=user.id, private=False):
            if in_month(c.created_at) and keep("comfort", c.id):
                d.comfort.append({"id": str(c.id), "title": c.title})
    return d


def _letter_out(lt: MonthlyLetter, full: bool = True) -> dict:
    base = {"month": lt.month, "title": lt.content.get("title"), "month_label": lt.content.get("month_label"), "style": lt.style,
            "edited": lt.edited, "created_at": lt.created_at.isoformat(), "read": lt.read_at is not None}
    if full:
        base.update({"sections": lt.content.get("sections", []), "intentions": lt.content.get("intentions", []),
                     "about": lt.content.get("about"), "sources_used": lt.sources_used})
    return base


def ready_for(db: Session, user: User) -> dict | None:
    """For Today: only when there is a new letter (or one waiting to be written with consent already given)."""
    p = _perm(db, user)
    if not p or not p.enabled:
        return None
    month = last_month()
    lt = db.query(MonthlyLetter).filter_by(user_id=user.id, month=month).first()
    if lt and lt.read_at:
        return None
    if user.created_at.date() > _bounds(month)[1]:
        return None  # they joined after that month ended
    name = generator.month_label(month).split()[0]
    return {"month": month, "message": f"Your {name} reflection is ready.", "generated": bool(lt)}


@router.get("")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _perm(db, user)
    letters = db.query(MonthlyLetter).filter_by(user_id=user.id).order_by(MonthlyLetter.month.desc()).all()
    return {"permission": {"enabled": bool(p and p.enabled), "sources": (p.sources if p else {k: False for k in generator.SOURCES}),
                           "style": p.style if p else "gentle"},
            "sources": generator.SOURCES, "styles": generator.STYLES, "ready": ready_for(db, user),
            "archive": [_letter_out(lt, full=False) for lt in letters], "suggested_month": last_month()}


class PermissionIn(BaseModel):
    consent: bool
    sources: dict[str, bool]
    style: str = "gentle"


@router.put("/permission")
def set_permission(body: PermissionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.consent:
        raise HTTPException(422, "Your letter needs your permission to read the sources you choose.")
    if body.style not in generator.STYLES or any(k not in generator.SOURCES for k in body.sources):
        raise HTTPException(422, "Unknown style or source.")
    if not any(body.sources.values()):
        raise HTTPException(422, "Choose at least one source, or turn letters off.")
    p = _perm(db, user) or MonthlyLetterPermission(user_id=user.id)
    p.enabled, p.style = True, body.style
    p.sources = {k: bool(body.sources.get(k)) for k in generator.SOURCES}
    p.consented_at = datetime.now(timezone.utc)
    db.add(p)
    audit(db, "letters.permission", actor_id=user.id, sources=[k for k, v in p.sources.items() if v])
    db.commit()
    return {"ok": True}


class RevokeIn(BaseModel):
    delete_letters: bool = False


@router.post("/permission/revoke")
def revoke(body: RevokeIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _perm(db, user)
    if p:
        p.enabled = False
        p.sources = {k: False for k in generator.SOURCES}
    if body.delete_letters:
        db.query(MonthlyLetter).filter_by(user_id=user.id).delete()
        db.query(MonthlyReflectionSource).filter_by(user_id=user.id).delete()
    audit(db, "letters.revoked", actor_id=user.id, deleted=body.delete_letters)
    db.commit()
    return {"ok": True}


@router.get("/candidates")
def candidates(month: str | None = Query(None, pattern=MONTH_RE), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Everything from the allowed sources for a month, with an excluded flag, so the person can leave items out."""
    p = _perm(db, user)
    if not p or not p.enabled:
        raise HTTPException(403, "Give permission first.")
    month = month or last_month()
    d = collect(db, user, month, p.sources, include_excluded=True)
    ex = _excluded(db, user.id)
    def row(t, i, label, when=None):  # noqa: ANN001, ANN202
        return {"source_type": t, "source_id": i, "label": label, "date": when, "excluded": (t, i) in ex}
    items = [row("journal", j["id"], j["title"] or (generator._safe_quote(j["excerpt"], 60) or "A journal entry"), j["date"]) for j in d.journal]
    items += [row("activities", a["id"], a["title"], a["date"]) for a in d.activities]
    items += [row("goals", g["id"], g["title"]) for g in d.goals_done + d.goals_active]
    items += [row("milestones", m["id"], m["text"]) for m in d.milestones]
    items += [row("comfort", c["id"], c["title"]) for c in d.comfort]
    return {"month": month, "items": items, "mood_days": len(d.mood)}


class ExcludeIn(BaseModel):
    source_type: str
    source_id: str = Field(max_length=64)
    excluded: bool


@router.put("/exclusions")
def exclude(body: ExcludeIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.source_type not in generator.SOURCES:
        raise HTTPException(422, "Unknown source.")
    r = db.query(MonthlyReflectionSource).filter_by(user_id=user.id, source_type=body.source_type, source_id=body.source_id).first()
    if body.excluded and not r:
        db.add(MonthlyReflectionSource(user_id=user.id, source_type=body.source_type, source_id=body.source_id, excluded=True))
    elif not body.excluded and r:
        db.delete(r)
    db.commit()
    return {"ok": True}


class GenerateIn(BaseModel):
    month: str | None = Field(None, pattern=MONTH_RE)
    style: str | None = None
    replace_edited: bool = False


@router.post("/generate")
def generate(body: GenerateIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = _perm(db, user)
    if not p or not p.enabled:
        raise HTTPException(403, "Give permission first.")
    month = body.month or last_month()
    if month > date.today().strftime("%Y-%m"):
        raise HTTPException(422, "That month hasn't happened yet.")
    style = body.style or p.style
    if style not in generator.STYLES:
        raise HTTPException(422, "Unknown style.")
    lt = db.query(MonthlyLetter).filter_by(user_id=user.id, month=month).first()
    if lt and lt.edited and not body.replace_edited:
        raise HTTPException(409, "You've edited this letter. Rewriting it would replace your changes.")
    d = collect(db, user, month, p.sources)
    content = generator.build(d, style)
    used = {"journal": len(d.journal), "mood_days": len({m["date"] for m in d.mood}), "activities": len(d.activities),
            "goals": len(d.goals_done) + len(d.goals_active), "milestones": len(d.milestones), "comfort": len(d.comfort)}
    if lt:
        lt.content, lt.style, lt.sources_used, lt.edited, lt.read_at = content, style, used, False, None
    else:
        lt = MonthlyLetter(user_id=user.id, month=month, style=style, content=content, sources_used=used)
        db.add(lt)
    db.commit()
    return _letter_out(lt)


def _get(db: Session, user: User, month: str) -> MonthlyLetter:
    lt = db.query(MonthlyLetter).filter_by(user_id=user.id, month=month).first()
    if not lt:
        raise HTTPException(404, "No letter for that month.")
    return lt


@router.get("/{month}")
def get_letter(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lt = _get(db, user, month)
    if not lt.read_at:
        lt.read_at = datetime.now(timezone.utc)
        db.commit()
    return _letter_out(lt)


class Paragraph(BaseModel):
    text: str = Field(max_length=3000)
    kind: str = "reflection"


class Section(BaseModel):
    key: str = Field(max_length=32)
    heading: str | None = Field(None, max_length=120)
    paragraphs: list[Paragraph] = Field(max_length=20)


class EditIn(BaseModel):
    sections: list[Section] = Field(max_length=12)
    intentions: list[str] = Field(default_factory=list, max_length=3)


@router.put("/{month}")
def edit_letter(month: str, body: EditIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lt = _get(db, user, month)
    # Anything the person edits is theirs: mark changed paragraphs as their own words.
    old = {(s["key"], i): p["text"] for s in lt.content.get("sections", []) for i, p in enumerate(s["paragraphs"])}
    secs = []
    for s in body.sections:
        ps = [{"text": p.text, "kind": p.kind if old.get((s.key, i)) == p.text else "yours"} for i, p in enumerate(s.paragraphs)]
        secs.append({"key": s.key, "heading": s.heading, "paragraphs": ps})
    lt.content = {**lt.content, "sections": secs, "intentions": [x[:200] for x in body.intentions]}
    lt.edited = True
    db.commit()
    return _letter_out(lt)


@router.delete("/{month}")
def delete_letter(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(_get(db, user, month))
    db.commit()
    return {"ok": True}


def as_text(lt: MonthlyLetter) -> str:
    out = [lt.content.get("title", ""), ""]
    for s in lt.content.get("sections", []):
        if s.get("heading"):
            out += [s["heading"].upper(), ""]
        out += [p["text"] for p in s["paragraphs"]] + [""]
    ints = [i for i in lt.content.get("intentions", []) if i.strip()]
    if ints:
        out += ["MY INTENTIONS", ""] + [f"- {i}" for i in ints]
    return "\n".join(out).strip() + "\n"


@router.get("/{month}/export", response_class=PlainTextResponse)
def export_letter(month: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    lt = _get(db, user, month)
    return PlainTextResponse(as_text(lt), headers={"Content-Disposition": f'attachment; filename="eunoia-letter-{month}.txt"'})


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    p = db.get(MonthlyLetterPermission, user_id)
    return {"permission": {"enabled": p.enabled, "sources": p.sources, "style": p.style} if p else None,
            "excluded_entries": [{"source_type": r.source_type, "source_id": r.source_id}
                                 for r in db.query(MonthlyReflectionSource).filter_by(user_id=user_id)],
            "letters": [_letter_out(lt) for lt in db.query(MonthlyLetter).filter_by(user_id=user_id)]}
