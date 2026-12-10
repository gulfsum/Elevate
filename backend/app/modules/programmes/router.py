import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import get_current_user
from app.modules.assessments.models import AssessmentResult
from app.modules.programmes import sessions as sess
from app.modules.programmes.content import EX, FOCUS_INFO, FOCUSES, LENGTHS
from app.modules.programmes.generator import build_plan
from app.modules.programmes.models import ActivityCompletion, Goal, ProgrammeSessionProgress, ProgrammeTemplateStatus, UserProgramme
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/programmes", tags=["programmes"])

GOAL_TO_FOCUS = {
    "self_esteem": "self_esteem", "confidence": "self_esteem", "anxiety": "anxiety", "overthinking": "anxiety",
    "social_anxiety": "anxiety", "low_mood": "low_mood", "motivation": "low_mood", "stress": "stress_burnout",
    "burnout": "stress_burnout", "sleep": "stress_burnout", "trauma": "trauma_stabilisation", "feeling_safe": "trauma_stabilisation",
    "relationships": "relationships", "boundaries": "relationships", "trust": "relationships",
    "emotions": "emotional_regulation", "anger": "emotional_regulation", "grief": "emotional_regulation",
}

REFLECTIVE_TO_FOCUS = {"reflect_self_esteem": "self_esteem", "reflect_relationships": "relationships",
                       "reflect_overthinking": "anxiety", "reflect_emotions": "emotional_regulation",
                       "reflect_safety": "trauma_stabilisation"}


def focus_enabled(db: Session, focus: str) -> bool:
    row = db.get(ProgrammeTemplateStatus, focus)
    return row.enabled if row else True


def recommend(db: Session, user: User) -> dict:
    """Transparent, rule-based suggestions. The user always chooses; nothing is auto-assigned."""
    reasons: dict[str, list[str]] = {}
    professional: list[str] = []

    def add(focus: str, why: str) -> None:
        reasons.setdefault(focus, [])
        if why not in reasons[focus]:
            reasons[focus].append(why)

    latest: dict[str, AssessmentResult] = {}
    for r in db.query(AssessmentResult).filter_by(user_id=user.id).order_by(AssessmentResult.created_at.desc()):
        latest.setdefault(r.instrument_key, r)
    if (r := latest.get("phq9")) and r.total is not None:
        if r.total >= 10:
            add("low_mood", f"Your most recent PHQ-9 score was {r.total}.")
        if r.total >= 20 or "safety_item_positive" in r.detail.get("flags", []):
            professional.append("Your PHQ-9 answers suggest speaking with a doctor or mental health professional soon.")
    if (r := latest.get("gad7")) and r.total is not None and r.total >= 10:
        add("anxiety", f"Your most recent GAD-7 score was {r.total}.")
        if r.total >= 15:
            professional.append("Your GAD-7 score suggests a professional assessment could help.")
    if (r := latest.get("pcl5")) and r.total is not None and r.total >= 31:
        add("trauma_stabilisation", "Your PCL-5 answers suggest trauma-related difficulties.")
        professional.append("A professional trauma assessment is recommended. Specialised treatments such as "
                            "trauma-focused CBT and EMDR are delivered by trained clinicians.")
    if (r := latest.get("rses")) and r.total is not None and r.total <= 15:
        add("self_esteem", "Your self-esteem scale answers were in the lower part of the range.")
    for key, focus in REFLECTIVE_TO_FOCUS.items():
        if (r := latest.get(key)) and r.detail.get("patterns_to_explore"):
            add(focus, f"You noted patterns worth exploring in '{r.detail['module'].replace('reflect_', '').replace('_', ' ')}'.")
    p = user.profile
    for g in (p.wellness_goals or []) + (p.current_challenges or []) if p else []:
        if g in GOAL_TO_FOCUS:
            add(GOAL_TO_FOCUS[g], "It matches a goal you chose during onboarding.")
    urgent = safety.has_recent_urgent(db, user.id)
    if urgent:
        professional.insert(0, "You recently told us you might not be safe. Please put getting support from a person "
                               "first. A programme can wait, and can be a gentle addition later.")
    limits = user_limits(db, user.id)
    options = []
    for key, f in FOCUSES.items():
        if not focus_enabled(db, key):
            continue
        options.append({"focus": key, "name": f.name, "description": f.description, "recommended": key in reasons,
                        "reasons": reasons.get(key, []), "professional_note": f.requires_professional_note,
                        "weekly_themes": [t.title for t in f.themes], **FOCUS_INFO.get(key, {})})
    options.sort(key=lambda o: (not o["recommended"], -len(o["reasons"])))
    intensity = (p.programme_intensity if p and p.programme_intensity in ("light", "standard", "intensive") else "standard")
    allowed = [L for L in LENGTHS if L <= limits["programme_max_weeks"]]
    suggested_length = 8 if 8 in allowed else (allowed[-1] if allowed else None)
    return {"options": options, "professional_support": professional, "recent_safety_concern": urgent,
            "suggested_intensity": intensity, "allowed_lengths": allowed, "suggested_length": suggested_length,
            "note": "Suggestions are based on your answers and goals. They are not a diagnosis, and you can choose any focus."}


def _programme_view(db: Session, prog: UserProgramme) -> dict:
    done = db.query(ActivityCompletion).filter_by(programme_id=prog.id).all()
    done_keys = {(c.week, c.day, c.activity_index) for c in done}
    total = sum(len(d["activities"]) for w in prog.plan["weeks"] for d in w["days"])
    plan = prog.plan
    for w in plan["weeks"]:
        for d in w["days"]:
            for i, a in enumerate(d["activities"]):
                a["completed"] = (w["week"], d["day"], i) in done_keys
    return {"id": str(prog.id), "focus": prog.focus, "focus_name": plan["focus_name"], "length_weeks": prog.length_weeks,
            "intensity": prog.intensity, "status": prog.status, "start_date": prog.start_date.isoformat(),
            "current_week": prog.current_week(), "completed_activities": len(done), "total_activities": total,
            "personal_goals": prog.personal_goals, "professional_note": plan.get("professional_note"), "weeks": plan["weeks"]}


def _active(db: Session, user: User) -> UserProgramme | None:
    return db.query(UserProgramme).filter(UserProgramme.user_id == user.id,
                                          UserProgramme.status.in_(["active", "paused"])).first()


@router.get("/recommendations")
def recommendations(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return recommend(db, user)


@router.get("/preview")
def preview(focus: str, length: int = 8, intensity: Literal["light", "standard", "intensive"] = "standard",
            user: User = Depends(get_current_user)):
    try:
        return build_plan(focus, length, intensity)
    except ValueError as e:
        raise HTTPException(422, str(e))


class StartIn(BaseModel):
    focus: str
    length_weeks: int
    intensity: Literal["light", "standard", "intensive"] = "standard"
    personal_goals: str | None = Field(None, max_length=1000)
    acknowledged_professional_support: bool = False


@router.post("", status_code=201)
def start(body: StartIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if body.focus not in FOCUSES or not focus_enabled(db, body.focus):
        raise HTTPException(422, "This programme isn't available.")
    limits = user_limits(db, user.id)
    if body.length_weeks > limits["programme_max_weeks"]:
        raise HTTPException(402, "This programme length is part of a higher plan." if limits["programme_max_weeks"]
                            else "Personalised programmes are included in Premium and Elite plans.")
    if safety.has_recent_urgent(db, user.id) and not body.acknowledged_professional_support:
        raise HTTPException(409, "You recently told us you might not be safe. Please make sure you have support from a "
                                 "person. Confirm to start the programme as an addition to that support.")
    if _active(db, user):
        raise HTTPException(409, "You already have a programme in progress. Stop or complete it first.")
    try:
        plan = build_plan(body.focus, body.length_weeks, body.intensity)
    except ValueError as e:
        raise HTTPException(422, str(e))
    prog = UserProgramme(user_id=user.id, focus=body.focus, length_weeks=body.length_weeks, intensity=body.intensity,
                         plan=plan, start_date=date.today(), personal_goals=body.personal_goals)
    db.add(prog)
    db.commit()
    return _programme_view(db, prog)


@router.get("/current")
def current(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prog = _active(db, user)
    return _programme_view(db, prog) if prog else None


@router.get("/current/today")
def today(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Next incomplete day in the current week (users can work at their own pace)."""
    prog = _active(db, user)
    if not prog:
        return None
    view = _programme_view(db, prog)
    week_no = view["current_week"]
    for w in view["weeks"]:
        if w["week"] < week_no:
            continue
        for d in w["days"]:
            if not all(a["completed"] for a in d["activities"]):
                return {"programme_id": view["id"], "focus_name": view["focus_name"], "week": w["week"], "week_title": w["title"],
                        "objective": w["objective"], "day": d["day"], "activities": d["activities"]}
        if w["week"] == week_no:
            return {"programme_id": view["id"], "focus_name": view["focus_name"], "week": w["week"], "week_title": w["title"],
                    "objective": w["objective"], "day": None, "activities": [], "week_complete": True}
    return {"programme_id": view["id"], "focus_name": view["focus_name"], "programme_complete": True, "activities": []}


class CompleteIn(BaseModel):
    week: int
    day: int
    activity_index: int
    reflection: str | None = Field(None, max_length=5000)
    mood_before: int | None = Field(None, ge=0, le=10)
    mood_after: int | None = Field(None, ge=0, le=10)


def _owned(db: Session, user: User, programme_id: uuid.UUID) -> UserProgramme:
    prog = db.get(UserProgramme, programme_id)
    if not prog or prog.user_id != user.id:
        raise HTTPException(404, "Programme not found")
    return prog


def _check_open(prog: UserProgramme, week: int) -> None:
    if prog.status != "active":
        raise HTTPException(409, "This programme is paused. Resume it from the Program tab to continue.")
    if week > prog.current_week() + 1:
        raise HTTPException(409, "This week hasn't started yet. Take it one step at a time.")


def _record(db: Session, user: User, prog: UserProgramme, week: int, day: int, idx: int, reflection: str | None,
            mood_before: int | None = None, mood_after: int | None = None) -> bool:
    """Adds a completion if it isn't there yet. Returns True if one was added."""
    act = prog.plan["weeks"][week - 1]["days"][day - 1]["activities"][idx]
    if db.query(ActivityCompletion).filter_by(programme_id=prog.id, week=week, day=day, activity_index=idx).first():
        return False
    db.add(ActivityCompletion(user_id=user.id, programme_id=prog.id, week=week, day=day, activity_index=idx, kind=act["kind"],
                              reflection=reflection, mood_before=mood_before, mood_after=mood_after))
    return True


def _finish_if_done(db: Session, prog: UserProgramme) -> None:
    db.flush()
    total = sum(len(d["activities"]) for w in prog.plan["weeks"] for d in w["days"])
    if db.query(ActivityCompletion).filter_by(programme_id=prog.id).count() >= total:
        prog.status = "completed"
        prog.ended_at = utcnow()


@router.post("/{programme_id}/complete")
def complete_activity(programme_id: uuid.UUID, body: CompleteIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prog = _owned(db, user, programme_id)
    try:
        prog.plan["weeks"][body.week - 1]["days"][body.day - 1]["activities"][body.activity_index]
    except (IndexError, KeyError):
        raise HTTPException(422, "Unknown activity")
    _check_open(prog, body.week)
    risk = detector.assess_text(body.reflection)
    if not _record(db, user, prog, body.week, body.day, body.activity_index, body.reflection, body.mood_before, body.mood_after):
        return {"ok": True, "already_completed": True}
    safety.record(db, user.id, "programme_reflection", risk)
    _finish_if_done(db, prog)
    db.commit()
    return {"ok": True, "programme_completed": prog.status == "completed",
            "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


# Sessions (one programme day, played one step per screen) ------------------

def _progress_map(db: Session, prog: UserProgramme) -> dict[tuple[int, int], dict]:
    out = {}
    for p in db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id):
        out[(p.week, p.day)] = {"step": p.step if p.status != "completed" else 0, "status": p.status,
                                "completed_on": p.completed_at.date() if p.completed_at else None}
    # Sessions finished activity-by-activity (before the session player) count too.
    last: dict[tuple[int, int], date] = {}
    for c in db.query(ActivityCompletion).filter_by(programme_id=prog.id):
        k = (c.week, c.day)
        d = c.completed_at.date()
        last[k] = max(last.get(k, d), d)
    for k, d in last.items():
        out.setdefault(k, {"step": 0, "status": "completed", "completed_on": None})
        if out[k]["completed_on"] is None:
            days = prog.plan["weeks"][k[0] - 1]["days"]
            n = len(days[k[1] - 1]["activities"]) if k[1] - 1 < len(days) else 0
            if sum(1 for c in db.query(ActivityCompletion).filter_by(programme_id=prog.id, week=k[0], day=k[1])) >= n:
                out[k]["completed_on"] = d
    return out


def journey_for(db: Session, user: User) -> dict | None:
    prog = _active(db, user)
    if not prog:
        return None
    return sess.journey(_programme_view(db, prog), _progress_map(db, prog))


@router.get("/current/journey")
def current_journey(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    j = journey_for(db, user)
    if j:
        f = FOCUSES[j["focus"]]
        j.update({"description": f.description, **FOCUS_INFO.get(j["focus"], {})})
    return j


def _day(prog: UserProgramme, week: int, day: int) -> tuple[dict, dict]:
    try:
        w = prog.plan["weeks"][week - 1]
        return w, w["days"][day - 1]
    except (IndexError, KeyError):
        raise HTTPException(404, "Session not found")


@router.get("/{programme_id}/sessions/{week}/{day}")
def get_session(programme_id: uuid.UUID, week: int, day: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prog = _owned(db, user, programme_id)
    view = _programme_view(db, prog)
    w, d = _day(prog, week, day)
    done = all(a["completed"] for a in view["weeks"][week - 1]["days"][day - 1]["activities"])
    p = db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id, week=week, day=day).first()
    return {"programme_id": str(prog.id), "week": week, "day": day, "title": sess.session_title(d), "completed": done,
            "locked": week > prog.current_week() + 1, "paused": prog.status != "active",
            "steps": sess.steps(w, d, prog.length_weeks, prog.plan["focus_name"]),
            "progress": {"step": p.step, "answers": p.answers or {}, "status": p.status} if p else {"step": 0, "answers": {}, "status": "new"}}


class ProgressIn(BaseModel):
    step: int = Field(ge=0, le=60)
    answers: dict[str, str | int | None] = Field(default_factory=dict, max_length=40)


def _clean(answers: dict) -> dict:
    return {str(k)[:24]: (v[:5000] if isinstance(v, str) else v) for k, v in answers.items()}


@router.put("/{programme_id}/sessions/{week}/{day}/progress")
def save_progress(programme_id: uuid.UUID, week: int, day: int, body: ProgressIn, db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    prog = _owned(db, user, programme_id)
    _day(prog, week, day)
    _check_open(prog, week)
    p = db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id, week=week, day=day).first()
    if not p:
        p = ProgrammeSessionProgress(user_id=user.id, programme_id=prog.id, week=week, day=day)
        db.add(p)
    p.step, p.answers = body.step, _clean(body.answers)   # a finished session stays finished when revisited
    db.commit()
    return {"ok": True, "step": p.step}


class SessionDoneIn(BaseModel):
    answers: dict[str, str | int | None] = Field(default_factory=dict, max_length=40)


@router.post("/{programme_id}/sessions/{week}/{day}/complete")
def complete_session(programme_id: uuid.UUID, week: int, day: int, body: SessionDoneIn, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    """Marks every activity in the session complete, keeping any answers as reflections."""
    prog = _owned(db, user, programme_id)
    _, d = _day(prog, week, day)
    _check_open(prog, week)
    a = _clean(body.answers)
    text = " ".join(v for v in a.values() if isinstance(v, str))
    risk = detector.assess_text(text or None)
    safety.record(db, user.id, "programme_reflection", risk)
    feel = a.get("feel")
    mood_after = feel if isinstance(feel, int) and 0 <= feel <= 10 else None
    for i in range(len(d["activities"])):
        r = a.get(f"q{i}")
        _record(db, user, prog, week, day, i, r if isinstance(r, str) and r.strip() else None, None, mood_after)
    p = db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id, week=week, day=day).first()
    if not p:
        p = ProgrammeSessionProgress(user_id=user.id, programme_id=prog.id, week=week, day=day)
        db.add(p)
    p.answers, p.status, p.step = a, "completed", 0
    p.completed_at = p.completed_at or utcnow()
    _finish_if_done(db, prog)
    db.commit()
    j = sess.journey(_programme_view(db, prog), _progress_map(db, prog)) if prog.status != "completed" else None
    return {"ok": True, "programme_completed": prog.status == "completed", "journey": j,
            "safety": safety.build_response(risk, user.profile.country if user.profile else None)}


class AdjustIn(BaseModel):
    action: Literal["pause", "resume", "stop", "change_intensity"]
    intensity: Literal["light", "standard", "intensive"] | None = None


@router.post("/{programme_id}/adjust")
def adjust(programme_id: uuid.UUID, body: AdjustIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prog = db.get(UserProgramme, programme_id)
    if not prog or prog.user_id != user.id:
        raise HTTPException(404, "Programme not found")
    if body.action == "pause":
        prog.status = "paused"
    elif body.action == "resume":
        prog.status = "active"
    elif body.action == "stop":
        prog.status = "stopped"
        prog.ended_at = utcnow()
    elif body.action == "change_intensity":
        if not body.intensity:
            raise HTTPException(422, "Choose an intensity")
        # Completed activities keep their (week, day, index); a rebuilt plan may shift later days, which is acceptable.
        prog.intensity = body.intensity
        prog.plan = build_plan(prog.focus, prog.length_weeks, body.intensity)
    db.commit()
    return _programme_view(db, prog)


@router.get("/exercises/{key}")
def exercise(key: str, user: User = Depends(get_current_user)):
    e = EX.get(key)
    if not e:
        raise HTTPException(404, "Exercise not found")
    return {"key": e.key, "title": e.title, "minutes": e.minutes, "instructions": e.instructions,
            "journal_prompt": e.journal_prompt, "intervention": e.intervention}


# Goals --------------------------------------------------------------------

class GoalIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    target_date: date | None = None


def _goal(g: Goal) -> dict:
    return {"id": str(g.id), "title": g.title, "target_date": g.target_date.isoformat() if g.target_date else None,
            "status": g.status, "completed_at": g.completed_at.isoformat() if g.completed_at else None}


@router.get("/goals/all")
def list_goals(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [_goal(g) for g in db.query(Goal).filter_by(user_id=user.id).order_by(Goal.created_at.desc())]


@router.post("/goals/all", status_code=201)
def create_goal(body: GoalIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if db.query(Goal).filter_by(user_id=user.id, status="active").count() >= 20:
        raise HTTPException(409, "You can have up to 20 active goals.")
    g = Goal(user_id=user.id, title=body.title, target_date=body.target_date)
    db.add(g)
    db.commit()
    return _goal(g)


class GoalUpdate(BaseModel):
    status: Literal["active", "done", "dropped"]


@router.patch("/goals/all/{goal_id}")
def update_goal(goal_id: uuid.UUID, body: GoalUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    g = db.get(Goal, goal_id)
    if not g or g.user_id != user.id:
        raise HTTPException(404, "Goal not found")
    g.status = body.status
    g.completed_at = utcnow() if body.status == "done" else None
    db.commit()
    return _goal(g)
