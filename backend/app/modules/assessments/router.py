import uuid
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import get_current_user
from app.modules.assessments import scoring
from app.modules.assessments.instruments import INSTRUMENTS, Instrument
from app.modules.assessments.models import AssessmentResult, AssessmentSession, InstrumentStatus
from app.modules.assessments.reflective import REFLECTIVE, ReflectiveModule
from app.modules.safety import service as safety
from app.modules.safety.detector import Assessment
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/assessments", tags=["assessments"])

SAFETY_CHECK = {
    "question": "Thank you for answering honestly. Before we continue: are you safe right now?",
    "options": [
        {"value": "safe", "label": "Yes, I'm safe right now"},
        {"value": "not_sure", "label": "I'm not sure"},
        {"value": "not_safe", "label": "No, I don't feel safe"},
    ],
    "note": "This follow-up is a safety check written for Project Elevate, not part of the PHQ-9.",
}


def get_definition(key: str) -> Instrument | ReflectiveModule:
    d = INSTRUMENTS.get(key) or REFLECTIVE.get(key)
    if not d:
        raise HTTPException(404, "Unknown assessment")
    return d


def is_enabled(db: Session, key: str) -> bool:
    d = get_definition(key)
    row = db.get(InstrumentStatus, key)
    if row is not None:
        return row.enabled
    if isinstance(d, Instrument):
        return d.default_enabled and d.licence_status == "cleared"
    return True


def plan_allows(limits: dict, key: str) -> bool:
    if key in REFLECTIVE:
        return bool(limits.get("reflective_modules"))
    return key in limits.get("instruments", set())


def _item_list(d: Instrument | ReflectiveModule):
    return d.items


def _session_view(s: AssessmentSession, d: Instrument | ReflectiveModule) -> dict:
    items = _item_list(d)
    total = len(items)
    view = {
        "id": str(s.id), "instrument_key": s.instrument_key, "name": d.name, "status": s.status,
        "position": s.position, "total": total, "validated": isinstance(d, Instrument),
        "instructions": d.instructions if isinstance(d, Instrument) else d.description,
        "timeframe": d.timeframe if isinstance(d, Instrument) else None,
        "options": [{"label": o.label, "value": o.value} for o in d.options],
        "question": None, "can_complete": s.position >= total,
    }
    if s.status == "paused_for_safety":
        view["safety_check"] = SAFETY_CHECK
    elif s.position < total:
        it = items[s.position]
        view["question"] = {"key": it.key, "text": it.text, "number": s.position + 1,
                            "current_answer": (s.answers or {}).get(it.key)}
    return view


def _own_session(db: Session, user: User, session_id: uuid.UUID) -> AssessmentSession:
    s = db.get(AssessmentSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Assessment not found")
    return s


@router.get("/catalog")
def catalog(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    limits = user_limits(db, user.id)
    latest = {}
    for r in db.query(AssessmentResult).filter_by(user_id=user.id).order_by(AssessmentResult.created_at.desc()):
        latest.setdefault(r.instrument_key, r)
    in_progress = {s.instrument_key: str(s.id) for s in db.query(AssessmentSession).filter(
        AssessmentSession.user_id == user.id, AssessmentSession.status.in_(["in_progress", "paused_for_safety"]))}
    out = []
    for key, d in list(INSTRUMENTS.items()) + list(REFLECTIVE.items()):
        validated = isinstance(d, Instrument)
        last = latest.get(key)
        reassess_days = d.reassess_days if validated else 30
        out.append({
            "key": key, "name": d.name, "short_name": d.short_name if validated else d.name,
            "category": d.category, "validated": validated, "item_count": len(d.items),
            "description": d.intended_use if validated else d.description,
            "enabled": is_enabled(db, key), "included_in_plan": plan_allows(limits, key),
            "opt_in_warning": d.opt_in_warning if validated else None,
            "licence_status": d.licence_status if validated else "original_content",
            "last_completed_at": last.created_at.isoformat() if last else None,
            "reassessment_due": bool(last and utcnow() - last.created_at > timedelta(days=reassess_days)),
            "in_progress_session_id": in_progress.get(key),
        })
    return out


@router.get("/instruments/{key}")
def instrument_detail(key: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = get_definition(key)
    if isinstance(d, Instrument):
        return {"key": key, "name": d.name, "validated": True, "citation": d.citation, "licence": d.licence,
                "intended_use": d.intended_use, "limitations": d.limitations, "timeframe": d.timeframe,
                "meaningful_change_note": d.meaningful_change_note}
    return {"key": key, "name": d.name, "validated": False, "description": d.description,
            "limitations": "Reflective prompts written for Project Elevate. Not validated, not scored, not diagnostic."}


class StartIn(BaseModel):
    instrument_key: str
    acknowledged_opt_in: bool = False


@router.post("/sessions")
def start(body: StartIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = get_definition(body.instrument_key)
    if not is_enabled(db, body.instrument_key):
        raise HTTPException(403, "This assessment is currently unavailable.")
    if not plan_allows(user_limits(db, user.id), body.instrument_key):
        raise HTTPException(402, "This assessment is part of a paid plan.")
    if isinstance(d, Instrument) and d.opt_in_warning and not body.acknowledged_opt_in:
        raise HTTPException(409, d.opt_in_warning)
    existing = db.query(AssessmentSession).filter(
        AssessmentSession.user_id == user.id, AssessmentSession.instrument_key == body.instrument_key,
        AssessmentSession.status.in_(["in_progress", "paused_for_safety"])).first()
    if existing:
        return _session_view(existing, d)  # resume
    s = AssessmentSession(user_id=user.id, instrument_key=body.instrument_key, instrument_version=d.version,
                          kind="validated" if isinstance(d, Instrument) else "reflective", answers={})
    db.add(s)
    db.commit()
    return _session_view(s, d)


@router.get("/sessions/{session_id}")
def get_session(session_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    return _session_view(s, get_definition(s.instrument_key))


class AnswerIn(BaseModel):
    item_key: str
    value: int | None  # None = skipped


@router.post("/sessions/{session_id}/answer")
def answer(session_id: uuid.UUID, body: AnswerIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    d = get_definition(s.instrument_key)
    if s.status != "in_progress":
        raise HTTPException(409, "This assessment isn't accepting answers right now.")
    items = _item_list(d)
    if s.position >= len(items) or items[s.position].key != body.item_key:
        raise HTTPException(409, "Please answer the current question.")
    if body.value is not None and body.value not in {o.value for o in d.options}:
        raise HTTPException(422, "Invalid answer")
    answers = dict(s.answers or {})
    answers[body.item_key] = body.value
    s.answers = answers
    s.position += 1
    item = items[s.position - 1]
    safety_payload = None
    if getattr(item, "safety_item", False) and (body.value or 0) > 0:
        # Adaptive safety protocol: pause the questionnaire and check on the person first.
        s.status = "paused_for_safety"
        a = Assessment(level="elevated", categories=["suicide_screen_positive"])
        safety.record(db, user.id, "assessment", a)
        safety_payload = safety.build_response(a, user.profile.country if user.profile else None)
    db.commit()
    view = _session_view(s, d)
    view["safety"] = safety_payload
    return view


class SafetyCheckIn(BaseModel):
    response: Literal["safe", "not_sure", "not_safe"]


@router.post("/sessions/{session_id}/safety-check")
def safety_check(session_id: uuid.UUID, body: SafetyCheckIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    if s.status != "paused_for_safety":
        raise HTTPException(409, "No safety check pending.")
    level = "elevated" if body.response == "safe" else "urgent"
    a = Assessment(level=level, categories=["suicide_screen_positive", f"safety_check_{body.response}"])
    safety.record(db, user.id, "assessment", a)
    s.status = "in_progress"  # the person may continue; resources stay visible on the client
    db.commit()
    view = _session_view(s, get_definition(s.instrument_key))
    view["safety"] = safety.build_response(a, user.profile.country if user.profile else None)
    return view


@router.post("/sessions/{session_id}/back")
def back(session_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    if s.status != "in_progress":
        raise HTTPException(409, "Can't go back right now.")
    s.position = max(0, s.position - 1)
    db.commit()
    return _session_view(s, get_definition(s.instrument_key))


def _suggest_next(key: str, result: dict) -> list[str]:
    total = result.get("total")
    out = []
    if key == "phq9" and total is not None and total >= 10:
        out += ["reflect_emotions", "gad7"]
    if key == "gad7" and total is not None and total >= 10:
        out += ["reflect_overthinking"]
    if key == "rses":
        out += ["reflect_self_esteem"]
    if key == "pcl5":
        out += ["reflect_safety"]
    return out


@router.post("/sessions/{session_id}/complete")
def complete(session_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    d = get_definition(s.instrument_key)
    if s.status != "in_progress" or s.position < len(d.items):
        raise HTTPException(409, "Please finish or skip the remaining questions first.")
    result = scoring.score_instrument(d, s.answers) if isinstance(d, Instrument) else scoring.score_reflective(d, s.answers)
    result["suggested_next"] = _suggest_next(s.instrument_key, result)
    if isinstance(d, Instrument):
        result["citation"] = d.citation
        result["limitations"] = d.limitations
    s.status = "completed"
    s.completed_at = utcnow()
    r = AssessmentResult(user_id=user.id, session_id=s.id, instrument_key=s.instrument_key,
                         total=result.get("total"), band=result.get("band"), detail=result)
    db.add(r)
    db.commit()
    return {"result_id": str(r.id), **result, "next_steps": next_steps(result)}


def next_steps(result: dict) -> list[str]:
    steps = []
    if "safety_item_positive" in result.get("flags", []):
        steps.append("You mentioned thoughts of being better off dead or hurting yourself. Please consider talking to a "
                     "doctor, counsellor or crisis line soon. Support options are always available from the Help button.")
    if result.get("recommend_professional"):
        steps.append("Your answers suggest it could really help to talk with a qualified mental health professional, "
                     "who can do a full assessment.")
    if result.get("validated") and result.get("total") is not None:
        steps.append("You can retake this check every couple of weeks to see how things change over time.")
    if not result.get("validated"):
        steps.append("Themes marked here can be good starting points for a programme, journaling or a conversation with "
                     "a professional.")
    steps.append("Choose a programme focus that fits your goals. You stay in control of what you work on.")
    return steps


@router.post("/sessions/{session_id}/abandon")
def abandon(session_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _own_session(db, user, session_id)
    if s.status == "completed":
        raise HTTPException(409, "Already completed")
    s.status = "abandoned"
    s.answers = {}  # data minimisation: discard partial answers
    db.commit()
    return {"ok": True}


@router.get("/results")
def results(instrument_key: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(AssessmentResult).filter_by(user_id=user.id)
    if instrument_key:
        q = q.filter_by(instrument_key=instrument_key)
    return [{"id": str(r.id), "instrument_key": r.instrument_key, "name": get_definition(r.instrument_key).name,
             "total": r.total, "band": r.band, "validated": r.instrument_key in INSTRUMENTS,
             "created_at": r.created_at.isoformat()} for r in q.order_by(AssessmentResult.created_at.desc())]


@router.get("/results/{result_id}")
def result_detail(result_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.get(AssessmentResult, result_id)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Result not found")
    return {"id": str(r.id), "created_at": r.created_at.isoformat(), "name": get_definition(r.instrument_key).name,
            **r.detail, "next_steps": next_steps(r.detail)}
