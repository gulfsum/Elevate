"""The six EUNOIA pathways, their plans and their session screens.

A pathway plan stores ids only; session text is read from these files at request time, so a revision or withdrawal
applies everywhere at once.
"""
from app.modules.evidence.registry import ORIGIN_LABEL, REVIEW_LABEL, TECHNIQUES
from app.modules.programmes.pathways.a_finding_yourself import PATHWAY as A
from app.modules.programmes.pathways.b_finding_calm import PATHWAY as B
from app.modules.programmes.pathways.c_way_back import PATHWAY as C
from app.modules.programmes.pathways.d_understanding_past import PATHWAY as D
from app.modules.programmes.pathways.e_letting_go import PATHWAY as E
from app.modules.programmes.pathways.f_connections import PATHWAY as F
from app.modules.programmes.pathways.model import AUDIENCE, CONTENT_VERSION, LANGUAGE, METHOD, METHOD_LABEL, Pathway, Session

PATHWAYS: dict[str, Pathway] = {p.key: p for p in (A, B, C, D, E, F)}
SESSIONS: dict[str, Session] = {s.id: s for p in PATHWAYS.values() for s in p.sessions}
PATHWAY_OF: dict[str, str] = {s.id: p.key for p in PATHWAYS.values() for s in p.sessions}

KIND = {"method": "Core session", "outside": "Life outside the screen", "weekly_review": "Weekly reflection"}
REVIEW_QUESTIONS = [
    ("learned", "What did you learn about yourself this week?"),
    ("helped", "What helped, even a little?"),
    ("difficult", "What was difficult?"),
    ("change", "What would you change or try differently?"),
    ("next", "What would you like to focus on next week?"),
]
DRAFT_NOTE = ("Self-guided wellness content written by EUNOIA from published approaches. It isn't therapy or medical "
              "advice, and it doesn't replace a professional.")


def is_pathway(focus: str) -> bool:
    return focus in PATHWAYS


def build_pathway_plan(key: str) -> dict:
    p = PATHWAYS[key]
    weeks = []
    for s in p.sessions:
        weeks.append({
            "week": s.week, "phase": "core", "title": s.title, "objective": s.objective, "session_id": s.id,
            "days": [
                {"day": 1, "activities": [{"kind": "method", "title": s.title, "minutes": s.minutes + 4, "session_id": s.id}]},
                {"day": 2, "activities": [{"kind": "outside", "title": s.outside.title, "minutes": 5, "session_id": s.id}]},
                {"day": 3, "activities": [{"kind": "weekly_review", "title": "Weekly reflection", "minutes": 5, "session_id": s.id}]},
            ],
        })
    return {"focus": key, "focus_name": p.name, "length_weeks": p.weeks, "intensity": "standard", "days_per_week": 3,
            "pathway": True, "content_version": CONTENT_VERSION, "weeks": weeks, "professional_note": p.professional_note}


def technique_chip(tid: str) -> dict:
    t = TECHNIQUES[tid]
    return {"id": t.id, "name": t.name, "approach": t.approach, "origin": t.origin, "origin_label": ORIGIN_LABEL[t.origin],
            "review_label": REVIEW_LABEL[t.review_status]}


def review_meta(s: Session, status: str = "pending_clinical_review") -> dict:
    t = TECHNIQUES[s.technique]
    return {"content_id": s.id, "version": CONTENT_VERSION, "status": status, "status_label": REVIEW_LABEL.get(status, status),
            "language": LANGUAGE, "audience": AUDIENCE, "technique": technique_chip(s.technique),
            "references": t.sources, "note": DRAFT_NOTE if status != "approved" else None}


def summary(s: Session, kind: str) -> str:
    if kind == "outside":
        return s.outside.activity
    if kind == "weekly_review":
        return s.review_lead
    return s.intro


def method_steps(s: Session, pathway: Pathway, variant: str, prefs: dict, status: str) -> list[dict]:
    """Screens for one core session. 'short' keeps only the technique, the practice and the carry-forward."""
    meta = review_meta(s, status)
    body_alt_first = bool(prefs.get("reduce_body_focus")) and bool(s.practice_alt)
    plan_link = s.technique == "maintenance_planning"
    intro = {"type": "intro", "title": s.title, "week": s.week, "week_title": s.title, "length_weeks": pathway.weeks,
             "focus_name": pathway.name, "objective": s.objective, "kind": KIND["method"], "variant": variant,
             "minutes_label": "about 5 minutes" if variant == "short" else f"about {s.minutes + 4} minutes",
             "lead": s.intro, "learn": s.learn, "method": [METHOD_LABEL[m] for m in METHOD], "review": meta,
             "has_short": True,
             "note": "This is a self-guided wellbeing session, not therapy. Skip anything that doesn't feel right, and stop "
                     "whenever you like."}
    learn = {"type": "method", "part": "learn", "label": METHOD_LABEL["learn"], "title": TECHNIQUES[s.technique].name,
             "text": s.how, "technique": technique_chip(s.technique)}
    practice = {"type": "method", "part": "practice", "label": METHOD_LABEL["practice"], "title": "Try it now",
                "minutes": 5 if variant == "short" else s.minutes, "steps": s.short if variant == "short" else s.practice,
                "alternative": s.practice_alt, "alternative_first": body_alt_first, "plan_link": plan_link}
    carry = {"type": "method", "part": "carry_forward", "label": METHOD_LABEL["carry_forward"], "title": s.carry,
             "text": s.closing, "ask_useful": True}
    if variant == "short":
        return [intro, learn, practice, carry, {"type": "reflection", "prompt": "How do you feel after this session?", "optional": True},
                {"type": "complete"}]
    return [
        intro,
        {"type": "method", "part": "understand", "label": METHOD_LABEL["understand"], "title": "What's going on", "text": s.understand},
        {"type": "method", "part": "recognize", "label": METHOD_LABEL["recognize"], "title": "Noticing it in your life",
         "text": s.recognize, "examples": s.examples, "prompt": s.recognize_prompt, "answer_key": "recognize"},
        learn,
        practice,
        {"type": "method", "part": "apply", "label": METHOD_LABEL["apply"], "title": "This week", "text": s.apply,
         "outside": s.outside.title},
        {"type": "method", "part": "reflect", "label": METHOD_LABEL["reflect"], "title": "Reflect", "prompt": s.reflect,
         "answer_key": "reflect"},
        carry,
        {"type": "reflection", "prompt": "How do you feel after this session?", "optional": True},
        {"type": "complete"},
    ]


def outside_steps(s: Session, pathway: Pathway, status: str) -> list[dict]:
    o = s.outside
    return [
        {"type": "intro", "title": o.title, "week": s.week, "week_title": s.title, "length_weeks": pathway.weeks,
         "focus_name": pathway.name, "objective": o.why, "kind": KIND["outside"], "minutes_label": "a few minutes",
         "review": review_meta(s, status), "note": "This one happens away from your phone. It's optional, and any small "
                                                   "version counts."},
        {"type": "outside", "title": o.title, "text": o.activity, "why": o.why},
        {"type": "practice", "activity_index": 0, "title": f"Quick practice: {TECHNIQUES[s.technique].name}", "minutes": 3,
         "instructions": s.short},
        {"type": "question", "activity_index": 0, "title": "Afterwards", "prompt": o.reflect, "optional": True},
        {"type": "reflection", "prompt": "How are you feeling now?", "optional": True},
        {"type": "complete"},
    ]


def review_steps(s: Session, pathway: Pathway, status: str) -> list[dict]:
    steps = [{"type": "intro", "title": "Weekly reflection", "week": s.week, "week_title": s.title,
              "length_weeks": pathway.weeks, "focus_name": pathway.name,
              "objective": "Look back on the week in your own words. Every question is optional, and you can skip the whole "
                           "reflection.", "kind": KIND["weekly_review"], "minutes_label": "about 5 minutes",
              "review": review_meta(s, status), "skippable": True,
              "note": "Your answers become a private summary that only you can see. You can edit or delete it in Progress."},
             {"type": "review", "key": "lead", "title": f"Week {s.week}", "prompt": s.review_lead, "optional": True}]
    steps += [{"type": "review", "key": k, "title": "Your week", "prompt": q, "optional": True} for k, q in REVIEW_QUESTIONS]
    if s.week == pathway.weeks:
        steps.append({"type": "plan_link", "title": "Your plan for staying well",
                      "text": "You've reached the end of this pathway. Your plan brings together what helped, so you can keep "
                              "going in your own way."})
    steps.append({"type": "complete"})
    return steps


def steps_for(activity: dict, prefs: dict, variant: str, status: str) -> list[dict]:
    s = SESSIONS[activity["session_id"]]
    p = PATHWAYS[PATHWAY_OF[s.id]]
    if activity["kind"] == "method":
        return method_steps(s, p, variant, prefs, status)
    if activity["kind"] == "outside":
        return outside_steps(s, p, status)
    return review_steps(s, p, status)


def build_summary(answers: dict) -> str:
    """A private weekly summary in the person's own words. No AI, no interpretation."""
    parts = [("lead", ""), ("learned", "What I learned: "), ("helped", "What helped: "), ("difficult", "What was difficult: "),
             ("change", "What I'd change: "), ("next", "Next week: ")]
    lines = [f"{label}{answers[k].strip()}" for k, label in parts if isinstance(answers.get(k), str) and answers[k].strip()]
    return "\n".join(lines)


def overview(key: str, status_of=lambda cid: "pending_clinical_review") -> dict:  # noqa: ANN001
    """Curriculum overview: objectives, weekly objectives, techniques, references and review metadata."""
    p = PATHWAYS[key]
    return {"key": p.key, "letter": p.letter, "name": p.name, "short": p.short, "objective": p.objective,
            "for_whom": p.for_whom, "expect": p.expect, "boundary": p.boundary, "professional_note": p.professional_note,
            "weeks": [{"week": s.week, "title": s.title, "objective": s.objective, "learn": s.learn,
                       "outside": s.outside.title, "review": review_meta(s, status_of(s.id))} for s in p.sessions],
            "techniques": [technique_chip(t) for t in dict.fromkeys(s.technique for s in p.sessions)],
            "version": CONTENT_VERSION, "status": status_of(f"pathway.{p.key}")}
