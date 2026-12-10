"""Programme sessions: one programme day is one session, played one step per screen.

Pure helpers (no database) so the journey summary and the session steps are easy to test.
"""
from datetime import date

KIND_LABEL = {"learn": "Short lesson", "practice": "Practice", "reflect": "Guided reflection",
              "review": "Weekly review", "reassess": "Check-in", "method": "Core session",
              "outside": "Life outside the screen", "weekly_review": "Weekly reflection"}
WELLBEING_NOTE = ("This is a self-guided wellbeing session, not therapy or treatment. Go at your own pace, skip anything "
                  "that doesn't feel right, and pause whenever you like.")


def session_title(day: dict) -> str:
    main = next((a for a in day["activities"] if a["kind"] != "reassess"), day["activities"][0])
    return main["title"].removeprefix("Learn: ")


def session_kind(day: dict) -> str:
    main = next((a for a in day["activities"] if a["kind"] != "reassess"), day["activities"][0])
    return KIND_LABEL.get(main["kind"], "Session")


def session_minutes(day: dict) -> int:
    return sum(int(a.get("minutes") or 0) for a in day["activities"])


def minutes_label(m: int) -> str:
    return f"{m} minutes" if m <= 5 else f"{m}–{m + 5} minutes"


def session_summary(day: dict) -> str:
    main = next((a for a in day["activities"] if a["kind"] != "reassess"), day["activities"][0])
    if main.get("session_id"):
        from app.modules.programmes.pathways import SESSIONS, summary
        return summary(SESSIONS[main["session_id"]], main["kind"])
    if main["kind"] == "learn":
        return main.get("text") or ""
    if main["kind"] == "practice":
        return (main.get("instructions") or [""])[0]
    return main.get("prompt") or ""


def journey(view: dict, progress: dict[tuple[int, int], dict], today: date | None = None, max_week: int | None = None,
            withdrawn: set[str] | frozenset = frozenset()) -> dict:
    """Overview for the Program tab and the Home card.

    view: the programme view (weeks with per-activity `completed` flags); progress: {(week, day): {...}} saved positions
    with `completed_on` (date of the last completion in that session, if complete).
    """
    today = today or date.today()
    current = view["current_week"]
    weeks, total, done, nxt = [], 0, 0, None
    done_today = any(p.get("completed_on") == today for p in progress.values())
    for w in view["weeks"]:
        sessions = []
        for d in w["days"]:
            total += 1
            complete = all(a.get("completed") for a in d["activities"])
            saved = progress.get((w["week"], d["day"]))
            if complete:
                status = "done"
                done += 1
            elif max_week is not None and w["week"] > max_week:
                status = "upgrade"           # part of a paid plan; week 1 of every pathway is free
            elif any(a.get("session_id") in withdrawn for a in d["activities"]):
                status = "revising"          # withdrawn by clinical governance; never served
            elif w["week"] > current + 1:
                status = "locked"            # opens later; the backend also refuses completions this far ahead
            elif saved and saved.get("step"):
                status = "in_progress"
            else:
                status = "available"
            mins = session_minutes(d)
            label = f"about {mins} minutes" if d["activities"][0].get("session_id") else minutes_label(mins)
            s = {"week": w["week"], "day": d["day"], "title": session_title(d), "type": session_kind(d),
                 "minutes": mins, "minutes_label": label, "status": status}
            if nxt is None and status in ("available", "in_progress"):
                nxt = {**s, "summary": session_summary(d), "week_title": w["title"], "objective": w["objective"]}
                s["next"] = True
            sessions.append(s)
        learn = next((a.get("text") for d in w["days"] for a in d["activities"] if a["kind"] == "learn"), None)
        if learn is None and w.get("session_id"):
            from app.modules.programmes.pathways import SESSIONS
            learn = SESSIONS[w["session_id"]].intro
        weeks.append({"week": w["week"], "title": w["title"], "objective": w["objective"], "intro": learn, "phase": w.get("phase"),
                      "sessions": sessions, "done": sum(s["status"] == "done" for s in sessions),
                      "state": ("done" if all(s["status"] == "done" for s in sessions) else
                                "current" if w["week"] == (nxt or {}).get("week") else
                                "upgrade" if max_week is not None and w["week"] > max_week else
                                "locked" if w["week"] > current + 1 else "upcoming")})
    return {"id": view["id"], "focus": view["focus"], "title": view["focus_name"], "length_weeks": view["length_weeks"],
            "current_week": (nxt or {}).get("week", current), "status": view["status"], "intensity": view["intensity"],
            "completed_sessions": done, "total_sessions": total, "remaining_sessions": total - done,
            "percent": round(100 * done / total) if total else 0, "next_session": nxt, "done_today": done_today,
            "pathway": bool(view.get("pathway")), "plan_limited": max_week is not None,
            "professional_note": view.get("professional_note"), "personal_goals": view.get("personal_goals"), "weeks": weeks}


def steps(week: dict, day: dict, length_weeks: int, focus_name: str) -> list[dict]:
    """One main task per screen. Questions are always optional."""
    out: list[dict] = [{"type": "intro", "title": session_title(day), "week": week["week"], "week_title": week["title"],
                        "length_weeks": length_weeks, "focus_name": focus_name, "objective": week["objective"],
                        "minutes_label": minutes_label(session_minutes(day)), "kind": session_kind(day), "note": WELLBEING_NOTE}]
    for i, a in enumerate(day["activities"]):
        k = a["kind"]
        if k == "learn":
            out.append({"type": "learn", "activity_index": i, "title": a["title"].removeprefix("Learn: "), "text": a.get("text"),
                        "article": a.get("article")})
            if a.get("prompt"):
                out.append({"type": "question", "activity_index": i, "title": "Reflect", "prompt": a["prompt"], "optional": True})
        elif k == "practice":
            out.append({"type": "practice", "activity_index": i, "title": a["title"], "minutes": a.get("minutes"),
                        "instructions": a.get("instructions") or [], "exercise": a.get("exercise")})
            if a.get("journal_prompt"):
                out.append({"type": "question", "activity_index": i, "prompt": a["journal_prompt"], "optional": True})
        elif k in ("reflect", "review"):
            out.append({"type": "question", "activity_index": i, "title": a["title"], "prompt": a.get("prompt"), "optional": True})
        elif k == "reassess":
            out.append({"type": "checkin", "activity_index": i, "instrument": a.get("instrument"), "optional": True,
                        "text": "If you'd like, take a short questionnaire to see how things are changing. You can skip this."})
    out.append({"type": "reflection", "prompt": "How do you feel after this session?", "optional": True})
    out.append({"type": "complete"})
    return out
