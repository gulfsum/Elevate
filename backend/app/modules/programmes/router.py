import uuid
from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_db, utcnow
from app.core.deps import get_current_user
from app.modules.assessments.models import AssessmentResult
from app.modules.evidence import service as content
from app.modules.evidence.registry import TECHNIQUES
from app.modules.programmes import adaptive
from app.modules.programmes import pathways as pw
from app.modules.programmes import sessions as sess
from app.modules.programmes.content import EX, FOCUS_INFO, FOCUSES, LENGTHS
from app.modules.programmes.generator import build_plan
from app.modules.programmes.models import ActivityCompletion, Goal, ProgrammeSessionProgress, ProgrammeTemplateStatus, UserProgramme
from app.modules.safety import detector
from app.modules.safety import service as safety
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/programmes", tags=["programmes"])

# 4.0: new starts are offered the six authored pathways. The seven earlier focus areas stay in code so people who
# started one keep it, with their progress, but they are no longer offered.
GOAL_TO_FOCUS = {
    "self_esteem": "finding_yourself", "confidence": "finding_yourself", "identity": "finding_yourself",
    "anxiety": "finding_calm", "stress": "finding_calm", "burnout": "finding_calm", "social_anxiety": "finding_calm",
    "emotions": "finding_calm", "anger": "finding_calm", "overthinking": "letting_go", "grief": "letting_go",
    "low_mood": "finding_way_back", "motivation": "finding_way_back", "sleep": "finding_way_back",
    "trauma": "understanding_past", "feeling_safe": "understanding_past",
    "relationships": "better_connections", "boundaries": "better_connections", "trust": "better_connections",
    "loneliness": "better_connections",
}

REFLECTIVE_TO_FOCUS = {"reflect_self_esteem": "finding_yourself", "reflect_relationships": "better_connections",
                       "reflect_overthinking": "letting_go", "reflect_emotions": "finding_calm",
                       "reflect_safety": "understanding_past"}
FREE_PATHWAY_WEEKS = 1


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
            add("finding_way_back", f"Your most recent PHQ-9 score was {r.total}.")
        if r.total >= 20 or "safety_item_positive" in r.detail.get("flags", []):
            professional.append("Your PHQ-9 answers suggest speaking with a doctor or mental health professional soon.")
    if (r := latest.get("gad7")) and r.total is not None and r.total >= 10:
        add("finding_calm", f"Your most recent GAD-7 score was {r.total}.")
        if r.total >= 15:
            professional.append("Your GAD-7 score suggests a professional assessment could help.")
    if (r := latest.get("pcl5")) and r.total is not None and r.total >= 31:
        add("understanding_past", "Your PCL-5 answers suggest trauma-related difficulties.")
        professional.append("A professional trauma assessment is recommended. Specialised treatments such as "
                            "trauma-focused CBT and EMDR are delivered by trained clinicians.")
    if (r := latest.get("rses")) and r.total is not None and r.total <= 15:
        add("finding_yourself", "Your self-esteem scale answers were in the lower part of the range.")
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
    for key, pth in pw.PATHWAYS.items():
        available, why = content.pathway_available(db, key)
        if not focus_enabled(db, key):
            continue
        options.append({"focus": key, "name": pth.name, "description": pth.objective, "recommended": key in reasons,
                        "reasons": reasons.get(key, []), "professional_note": pth.professional_note,
                        "weekly_themes": [x.title for x in pth.sessions], "short": pth.short, "for_whom": pth.for_whom,
                        "expect": pth.expect, "kind": pth.boundary, "letter": pth.letter, "pathway": True,
                        "length_weeks": pth.weeks,
                        "available": available, "unavailable_reason": why,
                        "free_weeks": None if limits["programme_max_weeks"] else FREE_PATHWAY_WEEKS})
    options.sort(key=lambda o: (not o["recommended"], -len(o["reasons"])))
    intensity = (p.programme_intensity if p and p.programme_intensity in ("light", "standard", "intensive") else "standard")
    allowed = [6]
    suggested_length = 6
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
            "pathway": bool(plan.get("pathway")), "preferences": prog.preferences or {},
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
    if pw.is_pathway(focus):
        return pw.build_pathway_plan(focus)
    try:
        return build_plan(focus, length, intensity)
    except ValueError as e:
        raise HTTPException(422, str(e))


class StartIn(BaseModel):
    focus: str
    length_weeks: int
    intensity: Literal["light", "standard", "intensive"] = "standard"
    personal_goals: str | None = Field(None, max_length=1000)
    session_length: Literal["standard", "short"] | None = None
    pace: Literal["steady", "gentle"] | None = None
    reduce_body_focus: bool | None = None
    acknowledged_professional_support: bool = False


@router.post("", status_code=201)
def start(body: StartIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pathway = pw.is_pathway(body.focus)
    if (body.focus not in FOCUSES and not pathway) or not focus_enabled(db, body.focus):
        raise HTTPException(422, "This programme isn't available.")
    if pathway:
        ok, why = content.pathway_available(db, body.focus)
        if not ok:
            raise HTTPException(422, why)
    limits = user_limits(db, user.id)
    if not pathway and body.length_weeks > limits["programme_max_weeks"]:
        raise HTTPException(402, "This programme length is part of a higher plan." if limits["programme_max_weeks"]
                            else "Personalised programmes are included in Premium and Elite plans.")
    if safety.has_recent_urgent(db, user.id) and not body.acknowledged_professional_support:
        raise HTTPException(409, "You recently told us you might not be safe. Please make sure you have support from a "
                                 "person. Confirm to start the programme as an addition to that support.")
    if _active(db, user):
        raise HTTPException(409, "You already have a programme in progress. Stop or complete it first.")
    try:
        plan = pw.build_pathway_plan(body.focus) if pathway else build_plan(body.focus, body.length_weeks, body.intensity)
    except ValueError as e:
        raise HTTPException(422, str(e))
    prefs = {k: v for k, v in {"session_length": body.session_length, "pace": body.pace,
                               "reduce_body_focus": body.reduce_body_focus}.items() if v is not None}
    prog = UserProgramme(user_id=user.id, focus=body.focus, length_weeks=plan["length_weeks"], intensity=plan["intensity"],
                         plan=plan, start_date=date.today(), personal_goals=body.personal_goals, preferences=prefs or None)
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


def _max_week(db: Session, user: User, prog: UserProgramme) -> int | None:
    """Free plans get week 1 of a pathway. None means no plan limit."""
    if not prog.plan.get("pathway") or user_limits(db, user.id)["programme_max_weeks"]:
        return None
    return FREE_PATHWAY_WEEKS


def _check_plan(db: Session, user: User, prog: UserProgramme, week: int) -> None:
    mw = _max_week(db, user, prog)
    if mw is not None and week > mw:
        raise HTTPException(402, "The rest of this pathway is included in Premium and Elite. Week 1 is free.")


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
        if k[0] - 1 >= len(prog.plan["weeks"]):
            continue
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
    j = sess.journey(_programme_view(db, prog), _progress_map(db, prog), max_week=_max_week(db, user, prog),
                     withdrawn=content.withdrawn(db) if prog.plan.get("pathway") else frozenset())
    if prog.plan.get("pathway"):
        j["adaptive"] = adapt_for(db, user, prog, j)
        j["preferences"] = prog.preferences or {}
    return j


def _history(db: Session, prog: UserProgramme) -> tuple[list[dict], date | None]:
    rows = (db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id)
            .order_by(ProgrammeSessionProgress.updated_at.desc()).all())
    hist, last = [], None
    for p in rows:
        when = (p.completed_at or p.updated_at)
        last = max(last, when.date()) if last else when.date()
        if p.status != "completed":
            continue
        try:
            a = prog.plan["weeks"][p.week - 1]["days"][p.day - 1]["activities"][0]
        except (IndexError, KeyError):
            continue
        if a.get("kind") not in ("method", "outside"):
            continue
        ans = p.answers or {}
        hist.append({"feel": ans.get("feel"), "useful": ans.get("useful"),
                     "technique": pw.SESSIONS[a["session_id"]].technique, "completed_at": p.completed_at})
    hist.sort(key=lambda h: h["completed_at"] or utcnow(), reverse=True)
    return hist, last


def adapt_for(db: Session, user: User, prog: UserProgramme, j: dict) -> dict:
    from app.modules.mood_tracking.models import MoodEntry

    hist, last = _history(db, prog)
    moods = [m.feeling for m in db.query(MoodEntry).filter_by(user_id=user.id).order_by(MoodEntry.created_at.desc()).limit(1)
             if getattr(m, "feeling", None)]
    nxt = (j.get("next_session") or {})
    tech = None
    if nxt:
        a = prog.plan["weeks"][nxt["week"] - 1]["days"][nxt["day"] - 1]["activities"][0]
        tech = pw.SESSIONS[a["session_id"]].technique if a.get("session_id") else None
    out = adaptive.adapt(prefs=prog.preferences or {}, history=hist, last_active=last or prog.start_date,
                         recent_moods=moods, urgent_recent=safety.has_recent_urgent(db, user.id), next_technique=tech)
    if out["alternative"]:
        out["alternative_name"] = TECHNIQUES[out["alternative"]].name
    return out


@router.get("/current/journey")
def current_journey(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    j = journey_for(db, user)
    if j and pw.is_pathway(j["focus"]):
        p = pw.PATHWAYS[j["focus"]]
        j.update({"description": p.objective, "short": p.short, "for_whom": p.for_whom, "expect": p.expect,
                  "kind": p.boundary, "letter": p.letter})
    elif j:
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
def get_session(programme_id: uuid.UUID, week: int, day: int, variant: Literal["full", "short"] | None = None,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    prog = _owned(db, user, programme_id)
    view = _programme_view(db, prog)
    w, d = _day(prog, week, day)
    done = all(a["completed"] for a in view["weeks"][week - 1]["days"][day - 1]["activities"])
    p = db.query(ProgrammeSessionProgress).filter_by(programme_id=prog.id, week=week, day=day).first()
    if prog.plan.get("pathway"):
        _check_plan(db, user, prog, week)
        act = d["activities"][0]
        if act["session_id"] in content.withdrawn(db):
            raise HTTPException(410, "This session is being revised by our clinical team and isn't available right now.")
        prefs = prog.preferences or {}
        saved = (p.answers or {}).get("_variant") if p else None
        v = variant or saved or ("short" if prefs.get("session_length") == "short" else "full")
        steps = pw.steps_for(act, prefs, v, content.status_of(db, act["session_id"]))
        return {"programme_id": str(prog.id), "week": week, "day": day, "title": sess.session_title(d), "completed": done,
                "locked": week > prog.current_week() + 1, "paused": prog.status != "active", "pathway": True,
                "kind": act["kind"], "variant": v, "steps": steps,
                "progress": {"step": p.step, "answers": p.answers or {}, "status": p.status} if p else {"step": 0, "answers": {}, "status": "new"}}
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
    _check_plan(db, user, prog, week)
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
    _check_plan(db, user, prog, week)
    a = _clean(body.answers)
    text = " ".join(v for v in a.values() if isinstance(v, str))
    risk = detector.assess_text(text or None)
    safety.record(db, user.id, "programme_reflection", risk)
    feel = a.get("feel")
    mood_after = feel if isinstance(feel, int) and 0 <= feel <= 10 else None
    for i in range(len(d["activities"])):
        r = a.get(f"q{i}") or a.get("reflect")
        _record(db, user, prog, week, day, i, r if isinstance(r, str) and r.strip() else None, None, mood_after)
    if prog.plan.get("pathway") and d["activities"][0]["kind"] == "weekly_review":
        from app.modules.support_circle.models import WeeklyReflection
        ans = {k: v for k, v in a.items() if k in ("lead", "learned", "helped", "difficult", "change", "next") and isinstance(v, str)}
        wr = db.query(WeeklyReflection).filter_by(programme_id=prog.id, week=week).first()
        if not wr:
            wr = WeeklyReflection(user_id=user.id, programme_id=prog.id, week=week, pathway=prog.focus)
            db.add(wr)
        wr.answers, wr.summary = ans, pw.build_summary(ans) or None
        wr.skipped = not any(v.strip() for v in ans.values())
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
    action: Literal["pause", "resume", "stop", "change_intensity", "preferences"]
    intensity: Literal["light", "standard", "intensive"] | None = None
    session_length: Literal["standard", "short"] | None = None
    pace: Literal["steady", "gentle"] | None = None
    slow_down: bool | None = None
    reduce_body_focus: bool | None = None
    outcomes_opt_in: bool | None = None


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
    elif body.action == "preferences":
        prefs = dict(prog.preferences or {})
        for k in ("session_length", "pace", "slow_down", "reduce_body_focus", "outcomes_opt_in"):
            v = getattr(body, k)
            if v is not None:
                prefs[k] = v
        prog.preferences = prefs
    elif body.action == "change_intensity":
        if prog.plan.get("pathway"):
            raise HTTPException(422, "Pathways adapt with session length and pace instead.")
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


@router.get("/current/outcomes")
def outcomes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Optional, consented check-ins with validated measures. Never a diagnosis; engagement is never used as evidence."""
    from app.modules.programmes.outcomes import schedule
    prog = _active(db, user)
    if not prog or not prog.plan.get("pathway"):
        return None
    return schedule(prog, db, user)
