"""Support Circle, My plan for staying well, and weekly reflections.

Support Circle rules: entirely voluntary; the person controls what is shared; message templates are filled in on the
device and opened in the person's own messages app only when they tap. There is deliberately NO endpoint that sends
anything to a contact, and EUNOIA never presents itself as a replacement for people.
"""
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.programmes.models import ProgrammeSessionProgress, UserProgramme
from app.modules.programmes.pathways import PATHWAYS, SESSIONS
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.support_circle.models import MaintenancePlan, SupportContact, WeeklyReflection
from app.modules.users.models import User

router = APIRouter(tags=["support"])

RELATIONSHIPS = {"friend": "Friend", "family": "Family member", "partner": "Partner", "therapist": "Therapist",
                 "counsellor": "Counsellor", "other": "Someone else"}
TEMPLATES = [
    {"key": "checking_in", "title": "Just checking in", "text": "Hi {name}, I've been thinking of you. Fancy catching up soon?"},
    {"key": "hard_day", "title": "Having a hard day", "text": "Hi {name}, I'm having a bit of a hard day. Could we talk "
                                                              "later, if you have time?"},
    {"key": "talk", "title": "Could we talk?", "text": "Hi {name}, there's something on my mind and I'd really value talking "
                                                       "it through with you. When would suit you?"},
    {"key": "company", "title": "I could use some company", "text": "Hi {name}, I could use some company. Would you be up "
                                                                    "for a walk or a coffee this week?"},
    {"key": "share_plan", "title": "Sharing my plan", "text": "Hi {name}, I've made a plan for looking after my wellbeing. "
                                                              "You're one of the people I'd turn to. Here's what helps me: "
                                                              "{plan}"},
]
PLAN_SECTIONS = [
    ("skills", "Skills that help me"), ("exercises", "Exercises I found helpful"),
    ("difficult", "Situations that can be difficult"), ("early_signs", "My early signs"),
    ("coping", "What I'll do when I notice them"), ("people", "People I can talk to"),
    ("professional", "Professional support"), ("goals", "What I'm working towards"),
]


def _country(user: User) -> str | None:
    return user.profile.country if user.profile else None


# Support Circle -------------------------------------------------------------

class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    relationship: Literal["friend", "family", "partner", "therapist", "counsellor", "other"]
    phone: str | None = Field(None, max_length=40)
    email: str | None = Field(None, max_length=120)
    note: str | None = Field(None, max_length=500)
    share: list[Literal["plan", "how_im_doing"]] = Field(default_factory=list)
    in_plan: bool = True


def _contact(c: SupportContact) -> dict:
    return {"id": str(c.id), "name": c.name, "relationship": c.relationship, "relationship_label": RELATIONSHIPS[c.relationship],
            "phone": c.phone, "email": c.email, "note": c.note, "share": c.share or [], "in_plan": c.in_plan}


@router.get("/support-circle")
def circle(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(SupportContact).filter_by(user_id=user.id).order_by(SupportContact.created_at).all()
    return {"contacts": [_contact(c) for c in rows], "relationships": RELATIONSHIPS, "templates": TEMPLATES,
            "promise": "EUNOIA never contacts anyone for you. Messages open in your own messages app, and you decide "
                       "whether to send them.",
            "reminder": "EUNOIA can support you, but it doesn't replace the people in your life or professional care."}


@router.post("/support-circle", status_code=201)
def add_contact(body: ContactIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(SupportContact).filter_by(user_id=user.id).count() >= 12:
        raise HTTPException(422, "Your Support Circle can hold up to 12 people.")
    c = SupportContact(user_id=user.id, **body.model_dump())
    db.add(c)
    db.commit()
    return _contact(c)


@router.put("/support-circle/{contact_id}")
def edit_contact(contact_id: uuid.UUID, body: ContactIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(SupportContact, contact_id)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Not found")
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    db.commit()
    return _contact(c)


@router.delete("/support-circle/{contact_id}")
def remove_contact(contact_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    c = db.get(SupportContact, contact_id)
    if not c or c.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(c)
    db.commit()
    return {"ok": True}


# My plan for staying well ---------------------------------------------------

def _useful_techniques(db: Session, user: User) -> list[str]:
    names = []
    from app.modules.evidence.registry import TECHNIQUES
    for p in db.query(ProgrammeSessionProgress).filter_by(user_id=user.id, status="completed"):
        prog = db.get(UserProgramme, p.programme_id)
        if not prog or not prog.plan.get("pathway") or not (p.answers or {}).get("useful") == 3:
            continue
        try:
            sid = prog.plan["weeks"][p.week - 1]["days"][p.day - 1]["activities"][0]["session_id"]
        except (IndexError, KeyError):
            continue
        n = TECHNIQUES[SESSIONS[sid].technique].name
        if n not in names:
            names.append(n)
    return names


@router.get("/plan")
def get_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.query(MaintenancePlan).filter_by(user_id=user.id).first()
    people = [c.name for c in db.query(SupportContact).filter_by(user_id=user.id, in_plan=True)]
    return {"sections": [{"key": k, "title": t} for k, t in PLAN_SECTIONS], "data": row.data if row else {},
            "updated_at": row.updated_at.isoformat() if row else None,
            "suggestions": {"exercises": _useful_techniques(db, user), "people": people},
            "note": "This is a wellbeing plan in your own words. It isn't a crisis plan: if you might not be safe, use "
                    "'Need a moment' → 'I might not be safe'.",
            "independence": "The aim is for you to be able to keep going without EUNOIA. Your plan is yours."}


class PlanIn(BaseModel):
    data: dict[str, str] = Field(default_factory=dict)


@router.put("/plan")
def save_plan(body: PlanIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    keys = {k for k, _ in PLAN_SECTIONS}
    data = {k: v.strip()[:2000] for k, v in body.data.items() if k in keys and isinstance(v, str)}
    row = db.query(MaintenancePlan).filter_by(user_id=user.id).first()
    if not row:
        row = MaintenancePlan(user_id=user.id, data=data)
        db.add(row)
    row.data = data
    risk = detector.assess_text(" ".join(data.values()) or None)
    safety.record(db, user.id, "maintenance_plan", risk)
    db.commit()
    return {"ok": True, "data": row.data, "safety": safety.build_response(risk, _country(user))}


@router.delete("/plan")
def delete_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(MaintenancePlan).filter_by(user_id=user.id).delete()
    db.commit()
    return {"ok": True}


# Weekly reflections ---------------------------------------------------------

def _refl(r: WeeklyReflection) -> dict:
    p = PATHWAYS.get(r.pathway)
    s = next((x for x in p.sessions if x.week == r.week), None) if p else None
    return {"id": str(r.id), "week": r.week, "pathway": r.pathway, "pathway_name": p.name if p else r.pathway,
            "week_title": s.title if s else None, "summary": r.summary, "answers": r.answers or {}, "skipped": r.skipped,
            "created_at": r.created_at.isoformat()}


@router.get("/reflections/weekly")
def list_reflections(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(WeeklyReflection).filter_by(user_id=user.id).order_by(WeeklyReflection.created_at.desc()).all()
    return [_refl(r) for r in rows]


class SummaryIn(BaseModel):
    summary: str = Field(max_length=5000)


@router.put("/reflections/weekly/{rid}")
def edit_reflection(rid: uuid.UUID, body: SummaryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(WeeklyReflection, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Not found")
    r.summary = body.summary.strip() or None
    risk = detector.assess_text(body.summary)
    safety.record(db, user.id, "weekly_reflection", risk)
    db.commit()
    return {**_refl(r), "safety": safety.build_response(risk, _country(user))}


@router.delete("/reflections/weekly/{rid}")
def delete_reflection(rid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(WeeklyReflection, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(r)
    db.commit()
    return {"ok": True}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    plan = db.query(MaintenancePlan).filter_by(user_id=user_id).first()
    return {"support_circle": [_contact(c) for c in db.query(SupportContact).filter_by(user_id=user_id)],
            "plan": plan.data if plan else None,
            "weekly_reflections": [_refl(r) for r in db.query(WeeklyReflection).filter_by(user_id=user_id)]}
