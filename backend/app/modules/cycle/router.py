"""Women's Wellness (optional). Requires the separate 'cycle_tracking' consent and the feature switched on.

Never shared with advertisers, never used for analytics or model training, never used to interpret mood or
mental health. The person can switch it off, export it, or delete it at any time.
"""
import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.ratelimit import client_ip
from app.modules.cycle import calc
from app.modules.cycle.models import CycleDayLog, CyclePeriod, CycleSettings
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.users.consent import has_consent, set_consent
from app.modules.users.models import User, audit

router = APIRouter(prefix="/wellness/cycle", tags=["womens_wellness"])
SYMPTOMS = ("cramps", "headache", "bloating", "tender_breasts", "back_pain", "acne", "cravings", "nausea", "fatigue", "spotting")
Flow = Literal["spotting", "light", "medium", "heavy"]


def _settings(db: Session, user: User) -> CycleSettings | None:
    return db.get(CycleSettings, user.id)


def _require(db: Session, user: User) -> CycleSettings:
    s = _settings(db, user)
    if not s or not s.enabled or not has_consent(db, user.id, "cycle_tracking"):
        raise HTTPException(403, "Women's Wellness is switched off. You can turn it on in More.")
    return s


def _periods(db: Session, user_id) -> list[CyclePeriod]:  # noqa: ANN001
    return sorted(db.query(CyclePeriod).filter_by(user_id=user_id).all(), key=lambda p: p.start_date)


def _p_out(p: CyclePeriod) -> dict:
    return {"id": str(p.id), "start_date": p.start_date, "end_date": p.end_date, **(p.details or {})}


def _state(db: Session, user: User) -> dict:
    s = _settings(db, user)
    on = bool(s and s.enabled and has_consent(db, user.id, "cycle_tracking"))
    if not on:
        return {"enabled": False, "symptoms": SYMPTOMS, "disclaimer": calc.DISCLAIMER}
    ps = _periods(db, user.id)
    est = calc.estimates([calc.Period(date.fromisoformat(p.start_date), date.fromisoformat(p.end_date) if p.end_date else None) for p in ps],
                         date.today(), s.typical_cycle_length, s.typical_period_length)
    since = date.today() - timedelta(days=60)
    logs = sorted(({"id": str(lg.id), "date": lg.log_date, **lg.details} for lg in db.query(CycleDayLog).filter_by(user_id=user.id)
                   if date.fromisoformat(lg.log_date) >= since), key=lambda x: x["date"], reverse=True)
    return {"enabled": True, "settings": {"typical_cycle_length": s.typical_cycle_length, "typical_period_length": s.typical_period_length},
            "periods": [_p_out(p) for p in reversed(ps)], "estimates": est, "logs": logs, "symptoms": SYMPTOMS,
            "disclaimer": calc.DISCLAIMER}


@router.get("")
def state(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _state(db, user)


class EnableIn(BaseModel):
    consent: bool
    typical_cycle_length: int = Field(28, ge=calc.MIN_CYCLE, le=calc.MAX_CYCLE)
    typical_period_length: int = Field(5, ge=1, le=14)


@router.post("/enable")
def enable(body: EnableIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not body.consent:
        raise HTTPException(422, "Women's Wellness needs your explicit consent to store cycle information.")
    set_consent(db, user.id, "cycle_tracking", True)
    s = _settings(db, user) or CycleSettings(user_id=user.id)
    s.enabled, s.typical_cycle_length, s.typical_period_length = True, body.typical_cycle_length, body.typical_period_length
    db.add(s)
    audit(db, "cycle.enabled", actor_id=user.id, ip=client_ip(request))
    db.commit()
    return _state(db, user)


class DisableIn(BaseModel):
    delete_data: bool = False


@router.post("/disable")
def disable(body: DisableIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _settings(db, user)
    if s:
        s.enabled = False
    set_consent(db, user.id, "cycle_tracking", False)
    if body.delete_data:
        _delete_all(db, user.id)
    audit(db, "cycle.disabled", actor_id=user.id, ip=client_ip(request), deleted=body.delete_data)
    db.commit()
    return _state(db, user)


def _delete_all(db: Session, user_id) -> None:  # noqa: ANN001
    db.query(CycleDayLog).filter_by(user_id=user_id).delete()
    db.query(CyclePeriod).filter_by(user_id=user_id).delete()
    db.query(CycleSettings).filter_by(user_id=user_id).delete()


@router.delete("/data")
def delete_data(request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _delete_all(db, user.id)
    set_consent(db, user.id, "cycle_tracking", False)
    audit(db, "cycle.data_deleted", actor_id=user.id, ip=client_ip(request))
    db.commit()
    return _state(db, user)


class PeriodIn(BaseModel):
    start_date: date
    end_date: date | None = None
    flow: Flow | None = None
    symptoms: list[str] = Field(default_factory=list, max_length=len(SYMPTOMS))
    notes: str | None = Field(None, max_length=2000)

    @model_validator(mode="after")
    def check(self):  # noqa: ANN201
        if self.start_date > date.today():
            raise ValueError("The start date can't be in the future.")
        if self.end_date and not (self.start_date <= self.end_date <= self.start_date + timedelta(days=14)):
            raise ValueError("The end date should be on or within 14 days after the start date.")
        if any(s not in SYMPTOMS for s in self.symptoms):
            raise ValueError("Unknown symptom.")
        return self


def _details(body: BaseModel, *keys: str) -> dict:
    return {k: getattr(body, k) for k in keys}


@router.post("/periods", status_code=201)
def add_period(body: PeriodIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require(db, user)
    if any(p.start_date == body.start_date.isoformat() for p in _periods(db, user.id)):
        raise HTTPException(409, "You've already logged a period starting that day.")
    risk = detector.assess_text(body.notes)
    safety.record(db, user.id, "cycle_note", risk)
    db.add(CyclePeriod(user_id=user.id, start_date=body.start_date.isoformat(), end_date=body.end_date.isoformat() if body.end_date else None,
                       details=_details(body, "flow", "symptoms", "notes")))
    db.commit()
    return {**_state(db, user), "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


def _own_period(db: Session, user: User, pid: uuid.UUID) -> CyclePeriod:
    p = db.get(CyclePeriod, pid)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Not found")
    return p


@router.put("/periods/{pid}")
def update_period(pid: uuid.UUID, body: PeriodIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require(db, user)
    p = _own_period(db, user, pid)
    p.start_date, p.end_date = body.start_date.isoformat(), body.end_date.isoformat() if body.end_date else None
    p.details = _details(body, "flow", "symptoms", "notes")
    db.commit()
    return _state(db, user)


@router.delete("/periods/{pid}")
def delete_period(pid: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _require(db, user)
    db.delete(_own_period(db, user, pid))
    db.commit()
    return _state(db, user)


class DayLogIn(BaseModel):
    log_date: date
    mood: int | None = Field(None, ge=1, le=5)
    energy: int | None = Field(None, ge=1, le=5)
    sleep: int | None = Field(None, ge=1, le=5)
    cramps: int | None = Field(None, ge=0, le=3)
    symptoms: list[str] = Field(default_factory=list, max_length=len(SYMPTOMS))
    notes: str | None = Field(None, max_length=2000)


@router.post("/logs")
def log_day(body: DayLogIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """One log per day: logging the same day again updates it."""
    _require(db, user)
    if body.log_date > date.today():
        raise HTTPException(422, "You can't log a future day.")
    if any(s not in SYMPTOMS for s in body.symptoms):
        raise HTTPException(422, "Unknown symptom.")
    risk = detector.assess_text(body.notes)
    safety.record(db, user.id, "cycle_note", risk)
    d = _details(body, "mood", "energy", "sleep", "cramps", "symptoms", "notes")
    existing = next((lg for lg in db.query(CycleDayLog).filter_by(user_id=user.id) if lg.log_date == body.log_date.isoformat()), None)
    if existing:
        existing.details = d
    else:
        db.add(CycleDayLog(user_id=user.id, log_date=body.log_date.isoformat(), details=d))
    db.commit()
    return {**_state(db, user), "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


def export(db: Session, user_id) -> dict:  # noqa: ANN001
    s = db.get(CycleSettings, user_id)
    return {"enabled": bool(s and s.enabled),
            "settings": {"typical_cycle_length": s.typical_cycle_length, "typical_period_length": s.typical_period_length} if s else None,
            "periods": [_p_out(p) for p in _periods(db, user_id)],
            "day_logs": [{"date": lg.log_date, **lg.details} for lg in db.query(CycleDayLog).filter_by(user_id=user_id)]}
