"""DEVELOPMENT ONLY: record API responses for the demo account into frontend/demo/fixtures.json.

The browser-only demo (frontend/demo) replays these. Run scripts.seed_demo first.
Usage (from backend/):  python -m scripts.record_demo_fixtures
"""
import json
from dataclasses import asdict
from pathlib import Path

from fastapi.testclient import TestClient

from app import models  # noqa: F401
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
]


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

    safety = {lvl: build_response(Assessment(level=lvl, categories=[]), "AE") for lvl in ("check_in", "elevated", "urgent")}
    out = {
        "gets": gets,
        "instruments": {k: asdict(v) for k, v in INSTRUMENTS.items()},
        "reflective": {k: asdict(v) for k, v in REFLECTIVE.items()},
        "safety_check": SAFETY_CHECK, "disclaimer": DISCLAIMER, "safety": safety,
        "detector": {"rules": detector.RULES, "negation": detector.NEGATION.pattern},
    }
    path = Path(__file__).resolve().parents[2] / "frontend" / "demo" / "fixtures.json"
    path.write_text(json.dumps(out, default=str))
    print(f"wrote {path} ({path.stat().st_size // 1024} KB, {len(gets)} responses)")


if __name__ == "__main__":
    main()
