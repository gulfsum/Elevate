"""DEVELOPMENT ONLY: record API responses for the demo account into frontend/demo/fixtures.json.

The browser-only demo (frontend/demo) replays these. Run scripts.seed_demo first (and again before re-recording: this checks in for today).
Usage (from backend/):  python -m scripts.record_demo_fixtures
"""
import json
from dataclasses import asdict
from pathlib import Path

from fastapi.testclient import TestClient

from app import models  # noqa: F401
from app.core import i18n
from app.main import app
from app.modules.assessments.instruments import INSTRUMENTS
from app.modules.assessments.reflective import REFLECTIVE
from app.modules.assessments.router import SAFETY_CHECK
from app.modules.assessments.scoring import DISCLAIMER
from app.modules.safety import detector
from app.modules.safety.detector import Assessment
from app.modules.safety.service import build_response

H = {"x-elevate-csrf": "1"}
PATHS = [
    "/auth/me", "/users/me", "/subscriptions/plans", "/subscriptions/me", "/subscriptions/billing-history",
    "/assessments/catalog", "/assessments/results", "/companion/status", "/companion/conversations",
    "/journal", "/journal/prompts", "/library/articles", "/library/interventions", "/mood/today", "/mood",
    "/programmes/current", "/programmes/current/today", "/programmes/goals/all", "/programmes/recommendations",
    "/progress/overview", "/progress/weekly-report", "/progress/monthly-report", "/safety/resources",
    "/safety/resources?country=AE",
    # EUNOIA 2.0-2.3
    "/today", "/users/me/preferences", "/thoughts/today", "/thoughts/history", "/thoughts/favourites", "/activities/suggestion",
    "/wellness/cycle", "/soundtrack", "/soundtrack/options", "/soundtrack/today", "/soundtrack/discover", "/soundtrack/saved",
    "/comfort", "/comfort/suggestion", "/letters", "/wrapped", "/twin", "/twin/discover", "/twin/saved", "/twin/requests",
    "/twin/connections", "/twin/blocks",
    # EUNOIA 2.4
    "/programmes/current/journey", "/activities/completed", "/activities/saved", "/journal?favourite=true",
    # EUNOIA 4.0
    "/reflections/weekly", "/inner-map/guide", "/inner-map/entries", "/inner-map/patterns", "/support-circle", "/plan",
    "/moment", "/audio", "/evidence/techniques", "/programmes/current/outcomes",
]
# Recorded again after a one-tap check-in, so the preview can show the "after" state.
AFTER = ["/today", "/soundtrack", "/soundtrack/today", "/comfort/suggestion", "/activities/suggestion", "/mood/today"]


def main() -> None:
    c = TestClient(app, base_url="http://localhost")
    r = c.post("/api/auth/login", json={"email": "demo@elevate.dev", "password": "Calm-Waters-2026"}, headers=H)
    assert r.status_code == 200, r.text
    gets: dict[str, object] = {}

    def rec(p: str) -> object:
        res = c.get("/api" + p)
        gets[p] = {"status": res.status_code, "body": res.json()}
        return res.json()

    for p in PATHS:
        rec(p)
    for e in gets["/journal"]["body"]:
        rec(f"/journal/{e['id']}")
    for a in gets["/library/articles"]["body"]:
        rec(f"/library/articles/{a['slug']}")
    for res in gets["/assessments/results"]["body"]:
        rec(f"/assessments/results/{res['id']}")
    for cv in gets["/companion/conversations"]["body"]:
        rec(f"/companion/conversations/{cv['id']}")

    texts: dict[str, str] = {}
    j = gets["/programmes/current/journey"]["body"]
    for w in j["weeks"]:
        for sn in w["sessions"]:
            rec(f"/programmes/{j['id']}/sessions/{w['week']}/{sn['day']}")
            if sn["day"] == 1:
                rec(f"/programmes/{j['id']}/sessions/{w['week']}/1?variant=short")
                rec(f"/programmes/{j['id']}/sessions/{w['week']}/1?variant=full")
    from app.modules.evidence.registry import TECHNIQUES
    from app.modules.moment.audio import SCRIPTS
    from app.modules.moment.flows import FLOWS
    from app.modules.programmes.pathways import PATHWAYS
    for k in FLOWS:
        rec(f"/moment/{k}")
    for k in SCRIPTS:
        rec(f"/audio/{k}")
    for k in TECHNIQUES:
        rec(f"/evidence/techniques/{k}")
    for k in PATHWAYS:
        rec(f"/evidence/pathways/{k}")
    from datetime import date as _date
    t = _date.today()
    for mo in {t.strftime("%Y-%m"), (t.replace(day=1) - __import__("datetime").timedelta(days=1)).strftime("%Y-%m")}:
        rec(f"/journal/calendar?month={mo}")
    for e in gets["/journal"]["body"]:
        rec(f"/journal?day={e['created_at'][:10]}")
    another, seen = [], [gets["/thoughts/today"]["body"]["id"]]
    for _ in range(8):
        x = c.get("/api/thoughts/another?exclude=" + ",".join(seen)).json()
        seen.append(x["id"])
        another.append(x)
    for mood in gets["/soundtrack"]["body"]["moods"]:
        rec(f"/soundtrack/moods/{mood['key']}")
    for lt in gets["/letters"]["body"]["archive"]:
        rec(f"/letters/{lt['month']}")
        rec(f"/letters/candidates?month={lt['month']}")
        texts[f"/letters/{lt['month']}/export"] = c.get(f"/api/letters/{lt['month']}/export").text
    months = [w["month"] for w in gets["/wrapped"]["body"]["archive"]]
    for mo in months:
        rec(f"/wrapped/{mo}")
    for p in gets["/twin/discover"]["body"].get("profiles", []):
        rec(f"/twin/profiles/{p['id']}")
    for cn in gets["/twin/connections"]["body"]:
        rec(f"/twin/connections/{cn['id']}/messages")

    cards: dict[str, object] = {}
    for mo in months:
        w = gets[f"/wrapped/{mo}"]["body"]
        keys = [x["key"] for x in w["slides"] if x.get("shareable")]
        assert c.put(f"/api/wrapped/{mo}/share", json={"slides": keys}, headers=H).status_code == 200
        for k in keys:
            cards[f"/wrapped/{mo}/card/{k}"] = c.get(f"/api/wrapped/{mo}/card/{k}").json()
        c.put(f"/api/wrapped/{mo}/share", json={"slides": []}, headers=H)

    # Arabic: the app's own text is translated in the browser (src/locales/ar.ts); server-written text is translated by
    # the same dictionaries the API middleware uses, exported below. Daily Thoughts in Arabic are their own content.
    AR = {"accept-language": "ar"}
    ar_today = c.get("/api/thoughts/today", headers=AR).json()
    ar_another, seen = [], [ar_today["id"]]
    for _ in range(8):
        x = c.get("/api/thoughts/another?exclude=" + ",".join(seen), headers=AR).json()
        seen.append(x["id"])
        ar_another.append(x)

    quick, after = {}, {}
    for feeling in ("great", "okay", "not_great", "struggling", "good"):   # re-tapping updates the same check-in
        quick[feeling] = c.post("/api/mood/quick", json={"feeling": feeling, "tags": []}, headers=H).json()
        after[feeling] = {p: c.get("/api" + p).json() for p in AFTER}

    safety = {lvl: build_response(Assessment(level=lvl, categories=[]), "AE") for lvl in ("check_in", "elevated", "urgent")}
    out = {
        "gets": gets, "cards": cards, "texts": texts, "another": another, "quick": quick, "after": after,
        "instruments": {k: asdict(v) for k, v in INSTRUMENTS.items()},
        "reflective": {k: asdict(v) for k, v in REFLECTIVE.items()},
        "safety_check": SAFETY_CHECK, "disclaimer": DISCLAIMER, "safety": safety,
        "detector": {"rules": [[c_, l_, [detector._normalise_ar(p) for p in ps]] for c_, l_, ps in detector.RULES],
                     "negation": detector.NEGATION.pattern},
        "i18n": {"exact": i18n._tables()[0], "paths": [p.removeprefix("/api") for p in i18n.LOCALISED_PATHS],
                 "skip": sorted(i18n.USER_KEYS)},
        "ar": {"thought": ar_today, "another": ar_another},
    }
    path = Path(__file__).resolve().parents[2] / "frontend" / "demo" / "fixtures.json"
    path.write_text(json.dumps(out, default=str))
    print(f"wrote {path} ({path.stat().st_size // 1024} KB, {len(gets)} responses)")


if __name__ == "__main__":
    main()
