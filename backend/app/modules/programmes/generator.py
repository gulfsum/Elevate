"""Builds a concrete programme plan from a focus, length and intensity. Pure and deterministic."""
from app.modules.programmes.content import DEEPENING, EX, FOCUSES, INTENSITY_DAYS, LENGTHS, MAINTENANCE, Theme


STABILISATION_ONLY = {"trauma_stabilisation"}
EXPOSURE_LIKE = {"graded-approach"}
STABILISATION_SWAP = "safe_place_list"


def week_themes(focus_key: str, length: int) -> list[tuple[Theme, str]]:
    f = FOCUSES[focus_key]
    core = f.themes
    if length == 4:
        return [(t, "core") for t in core[:4]]
    if length == 8:
        return [(t, "core") for t in core[:8]]
    if length == 12:
        return [(t, "core") for t in core] + [(t, "deepening") for t in DEEPENING]
    if length == 24:
        maint = [(MAINTENANCE[i % len(MAINTENANCE)], "maintenance") for i in range(12)]
        return [(t, "core") for t in core] + [(t, "deepening") for t in DEEPENING] + maint
    raise ValueError("Unsupported length")


def _activity(kind: str, title: str, minutes: int, **extra) -> dict:
    return {"kind": kind, "title": title, "minutes": minutes, **extra}


def _exercise_activity(key: str) -> dict:
    e = EX[key]
    return _activity("practice", e.title, e.minutes, exercise=e.key, intervention=e.intervention,
                     instructions=e.instructions, journal_prompt=e.journal_prompt)


def build_plan(focus_key: str, length: int, intensity: str) -> dict:
    if focus_key not in FOCUSES:
        raise ValueError("Unknown focus")
    if length not in LENGTHS:
        raise ValueError("Unsupported length")
    days_per_week = INTENSITY_DAYS[intensity]
    f = FOCUSES[focus_key]
    weeks = []
    for idx, (theme, phase) in enumerate(week_themes(focus_key, length), start=1):
        learn = _activity("learn", f"Learn: {theme.title}", 10, text=theme.learn, article=theme.article, prompt=theme.reflection)
        reflect = _activity("reflect", "Guided reflection", 10, prompt=theme.reflection)
        keys = list(theme.exercises)
        if focus_key in STABILISATION_ONLY:
            # No approach/exposure-style tasks for trauma-affected users: these can become exposure to reminders.
            keys = [STABILISATION_SWAP if EX[k].intervention in EXPOSURE_LIKE else k for k in keys]
        practices = [_exercise_activity(k) for k in keys]
        review = _activity("review", "Weekly review", 10,
                           prompt="Look back at this week. What did you try? What helped? What would you like to adjust?")
        if days_per_week == 3:
            days_acts = [[learn], [practices[0]], [practices[1], review]]
        elif days_per_week == 5:
            days_acts = [[learn], [practices[0]], [reflect], [practices[1]], [practices[2], review]]
        else:
            again = practices[0] | {"title": practices[0]["title"] + " (again)"}
            days_acts = [[learn], [practices[0]], [reflect], [practices[1]], [practices[2]], [again], [review]]
        for instrument, every in f.reassess:
            if idx % every == 0:
                days_acts[-1].append(_activity("reassess", "Check in with a questionnaire", 5, instrument=instrument))
        days = [{"day": d, "activities": acts} for d, acts in enumerate(days_acts, start=1)]
        weeks.append({"week": idx, "phase": phase, "title": theme.title, "objective": theme.objective, "days": days})
    return {"focus": focus_key, "focus_name": f.name, "length_weeks": length, "intensity": intensity,
            "days_per_week": days_per_week, "weeks": weeks, "professional_note": f.requires_professional_note}
