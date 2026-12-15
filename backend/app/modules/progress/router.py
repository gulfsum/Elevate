"""Longitudinal progress. Clearly separates MEASURED data from INTERPRETATION.

No progress percentages are manufactured, and engagement is never presented as recovery.
"""
from datetime import date, timedelta
from statistics import mean

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.modules.assessments.instruments import INSTRUMENTS
from app.modules.assessments.models import AssessmentResult
from app.modules.journaling.models import JournalEntry
from app.modules.mood_tracking.models import MoodEntry
from app.modules.mood_tracking.router import METRICS
from app.modules.programmes.models import ActivityCompletion, Goal, UserProgramme
from app.modules.subscriptions.entitlements import user_limits
from app.modules.users.models import User

router = APIRouter(prefix="/progress", tags=["progress"])

METRIC_LABELS = {"mood": "Mood", "stress": "Stress", "energy": "Energy", "sleep_quality": "Sleep quality",
                 "motivation": "Motivation", "anxiety": "Anxiety"}
HIGHER_IS_BETTER = {"mood": True, "stress": False, "energy": True, "sleep_quality": True, "motivation": True, "anxiety": False}
FLUCTUATION_NOTE = ("Day-to-day and week-to-week changes are normal and don't on their own show improvement or "
                    "deterioration. Patterns over several weeks are more informative.")


def _avg(rows: list[MoodEntry], metric: str) -> float | None:
    vals = [v for r in rows if (v := getattr(r, metric)) is not None]
    return round(mean(vals), 1) if vals else None


def mood_weekly(db: Session, user_id, weeks: int = 12) -> list[dict]:  # noqa: ANN001
    start = date.today() - timedelta(days=date.today().weekday()) - timedelta(weeks=weeks - 1)
    rows = db.query(MoodEntry).filter(MoodEntry.user_id == user_id, MoodEntry.entry_date >= start).all()
    out = []
    for w in range(weeks):
        ws = start + timedelta(weeks=w)
        wrows = [r for r in rows if ws <= r.entry_date < ws + timedelta(days=7)]
        out.append({"week_start": ws.isoformat(), "entries": len(wrows), **{m: _avg(wrows, m) for m in METRICS}})
    return out


def assessment_trends(db: Session, user_id) -> list[dict]:  # noqa: ANN001
    out = []
    for key, inst in INSTRUMENTS.items():
        rows = db.query(AssessmentResult).filter(AssessmentResult.user_id == user_id, AssessmentResult.instrument_key == key,
                                                 AssessmentResult.total.isnot(None)).order_by(AssessmentResult.created_at).all()
        if not rows:
            continue
        points = [{"date": r.created_at.date().isoformat(), "total": r.total, "band": r.band} for r in rows]
        change = None
        if len(rows) >= 2:
            delta = rows[-1].total - rows[0].total
            meaningful = inst.meaningful_change is not None and abs(delta) >= inst.meaningful_change
            higher_is_better = key in ("rses", "who5")
            change = {"from": rows[0].total, "to": rows[-1].total, "delta": delta,
                      "direction": "no_change" if delta == 0 else ("increase" if delta > 0 else "decrease"),
                      "reading": ("Higher scores mean higher self-reported wellbeing/self-esteem." if higher_is_better
                                  else "Lower scores mean fewer self-reported symptoms."),
                      "meets_meaningful_change_threshold": meaningful,
                      "threshold_note": inst.meaningful_change_note}
        out.append({"instrument": key, "name": inst.short_name, "max_score": len(inst.items) * max(o.value for o in inst.options),
                    "points": points, "change": change})
    return out


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    since = date.today() - timedelta(days=27)
    checkin_days = {r.entry_date for r in db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= since)}
    prog = db.query(UserProgramme).filter(UserProgramme.user_id == user.id).order_by(UserProgramme.created_at.desc()).first()
    prog_info = None
    if prog:
        total = sum(len(d["activities"]) for w in prog.plan["weeks"] for d in w["days"])
        done = db.query(ActivityCompletion).filter_by(programme_id=prog.id).count()
        prog_info = {"focus_name": prog.plan["focus_name"], "status": prog.status, "activities_completed": done,
                     "activities_total": total, "current_week": prog.current_week(), "length_weeks": prog.length_weeks}
    goals = db.query(Goal).filter_by(user_id=user.id).all()
    return {
        "measured": {
            "mood_weekly": mood_weekly(db, user.id),
            "assessments": assessment_trends(db, user.id),
            "checkin_days_last_28": len(checkin_days),
            "programme": prog_info,
            "goals": {"active": sum(g.status == "active" for g in goals), "completed": sum(g.status == "done" for g in goals)},
            "journal_entries_last_28": db.query(JournalEntry).filter(JournalEntry.user_id == user.id,
                                                                     JournalEntry.created_at >= since).count(),
        },
        "notes": [FLUCTUATION_NOTE,
                  "Activity counts show engagement, not recovery. Questionnaire scores are the measured indicators of symptoms."],
    }


def _period_report(db: Session, user: User, start: date, end: date, prev_start: date) -> dict:
    cur = db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= start, MoodEntry.entry_date < end).all()
    prev = db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.entry_date >= prev_start, MoodEntry.entry_date < start).all()
    metrics = []
    observations = []
    for m in METRICS:
        a, b = _avg(cur, m), _avg(prev, m)
        delta = round(a - b, 1) if a is not None and b is not None else None
        metrics.append({"metric": m, "label": METRIC_LABELS[m], "average": a, "previous_average": b, "delta": delta})
        if delta is not None and abs(delta) >= 1.5 and len(cur) >= 3 and len(prev) >= 3:
            good = (delta > 0) == HIGHER_IS_BETTER[m]
            observations.append(f"Your average {METRIC_LABELS[m].lower()} was {abs(delta)} points "
                                f"{'higher' if delta > 0 else 'lower'} than the previous period"
                                f"{' — something worth noticing' if good else ' — it may help to reflect on what was different'}.")
    acts = db.query(ActivityCompletion).filter(ActivityCompletion.user_id == user.id,
                                               ActivityCompletion.completed_at >= start, ActivityCompletion.completed_at < end).count()
    journals = db.query(JournalEntry).filter(JournalEntry.user_id == user.id, JournalEntry.created_at >= start,
                                             JournalEntry.created_at < end).count()
    assessments = db.query(AssessmentResult).filter(AssessmentResult.user_id == user.id, AssessmentResult.created_at >= start,
                                                    AssessmentResult.created_at < end).all()
    goals_done = db.query(Goal).filter(Goal.user_id == user.id, Goal.completed_at >= start, Goal.completed_at < end).count()
    if len(cur) < 3:
        observations.append("There were fewer than three check-ins in this period, so averages may not be representative.")
    return {
        "period": {"start": start.isoformat(), "end": (end - timedelta(days=1)).isoformat()},
        "measured": {"checkins": len(cur), "metrics": metrics, "activities_completed": acts, "journal_entries": journals,
                     "goals_completed": goals_done,
                     "assessments": [{"instrument": r.instrument_key, "total": r.total, "band": r.band,
                                      "date": r.created_at.date().isoformat()} for r in assessments]},
        "interpretation": {"source": "rule-based", "label": "Observations generated by simple rules from your measured data",
                           "observations": observations, "caveat": FLUCTUATION_NOTE},
    }


@router.get("/weekly-report")
def weekly_report(weeks_ago: int = 0, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user_limits(db, user.id)["weekly_report"]:
        raise HTTPException(402, "Weekly reports are included in Premium and Elite plans.")
    monday = date.today() - timedelta(days=date.today().weekday()) - timedelta(weeks=max(0, weeks_ago))
    return _period_report(db, user, monday, monday + timedelta(days=7), monday - timedelta(days=7))


@router.get("/monthly-report")
def monthly_report(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user_limits(db, user.id)["monthly_report"]:
        raise HTTPException(402, "Monthly reports are included in the Elite plan.")
    end = date.today() + timedelta(days=1)
    start = end - timedelta(days=30)
    report = _period_report(db, user, start, end, start - timedelta(days=30))
    report["assessment_trends"] = assessment_trends(db, user.id)
    return report
