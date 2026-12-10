"""Optional outcomes framework for pathways (see docs/OUTCOMES_FRAMEWORK.md).

- Opt-in only (preferences.outcomes_opt_in). Skipping never affects access.
- Uses only instruments already licensed and governed in EUNOIA's check-ups (PHQ-9, GAD-7, Rosenberg SES).
- Results are shown as information about change over time, never as a diagnosis.
- Engagement (sessions completed, streaks) is reported separately and is never presented as evidence of benefit.
- No efficacy claims are made from these data. An academic evaluation pathway is described in the docs.
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from app.modules.assessments.models import AssessmentResult

# Pathway → instrument. None where no suitable licensed, validated measure is available in EUNOIA (D: PCL-5 is
# intended for clinicians; F: loneliness scales need licence review).
INSTRUMENT = {"finding_yourself": "rses", "finding_calm": "gad7", "finding_way_back": "phq9",
              "understanding_past": None, "letting_go": "gad7", "better_connections": None}
TIMEPOINTS = [("baseline", 0), ("interim", 3), ("completion", 6), ("follow_up", 18)]   # weeks from start
LABEL = {"baseline": "At the start", "interim": "Halfway", "completion": "At the end", "follow_up": "Three months later"}


def schedule(prog, db: Session, user) -> dict:  # noqa: ANN001
    inst = INSTRUMENT.get(prog.focus)
    opted = bool((prog.preferences or {}).get("outcomes_opt_in"))
    out = {"instrument": inst, "opted_in": opted, "timepoints": [],
           "about": "If you'd like, you can take a short, validated questionnaire at a few points to see how things change. "
                    "It's optional, it isn't a diagnosis, and it doesn't affect your access to anything.",
           "engagement_note": "How many sessions you complete shows how you've used EUNOIA. It isn't evidence that the "
                              "programme works, and we never present it that way."}
    if not inst:
        out["about"] = "There's no optional questionnaire for this pathway. Your weekly reflections are a good record of change."
        return out
    results = db.query(AssessmentResult).filter_by(user_id=user.id, instrument_key=inst).order_by(AssessmentResult.created_at).all()
    start = prog.start_date
    for key, wk in TIMEPOINTS:
        due = start + timedelta(weeks=wk)
        window_end = due + timedelta(days=10)
        taken = next((r for r in results if due - timedelta(days=3) <= r.created_at.date() <= window_end), None)
        out["timepoints"].append({"key": key, "label": LABEL[key], "due": due.isoformat(), "taken": bool(taken),
                                  "total": taken.total if taken else None})
    return out
