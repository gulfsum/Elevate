import pytest

from app.modules.programmes.content import EX, FOCUSES
from app.modules.programmes.generator import build_plan
from tests.conftest import upgrade


@pytest.mark.parametrize("focus", list(FOCUSES))
@pytest.mark.parametrize("length", [4, 8, 12, 24])
def test_plan_structure(focus, length):
    p = build_plan(focus, length, "standard")
    assert len(p["weeks"]) == length
    for w in p["weeks"]:
        assert w["objective"] and len(w["days"]) == 5
        kinds = [a["kind"] for d in w["days"] for a in d["activities"]]
        assert kinds[0] == "learn" and "review" in kinds and "practice" in kinds


def test_every_exercise_references_library_intervention():
    from app.modules.knowledge_base.seed_data import INTERVENTIONS

    slugs = {i["slug"] for i in INTERVENTIONS}
    assert all(e.intervention in slugs for e in EX.values())
    for f in FOCUSES.values():
        for t in f.themes:
            assert all(k in EX for k in t.exercises)


def test_trauma_programme_contains_no_professional_only_techniques():
    from app.modules.knowledge_base.seed_data import INTERVENTIONS

    pro = {i["slug"] for i in INTERVENTIONS if i["requires_professional"]}
    p = build_plan("trauma_stabilisation", 24, "intensive")
    used = {a.get("intervention") for w in p["weeks"] for d in w["days"] for a in d["activities"]}
    assert not used & pro and "graded-approach" not in used
    assert p["professional_note"]


def test_reassessment_scheduled():
    p = build_plan("low_mood", 8, "standard")
    reassess = [(w["week"], a["instrument"]) for w in p["weeks"] for d in w["days"] for a in d["activities"] if a["kind"] == "reassess"]
    assert reassess == [(2, "phq9"), (4, "phq9"), (6, "phq9"), (8, "phq9")]


def test_free_plan_cannot_start_programme(user_client):
    r = user_client.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 4})
    assert r.status_code == 402


def test_recommendations_are_transparent(user_client):
    r = user_client.get("/api/programmes/recommendations").json()
    rec = [o for o in r["options"] if o["recommended"]]
    assert {o["focus"] for o in rec} == {"anxiety", "self_esteem"}  # from onboarding goals
    assert all(o["reasons"] for o in rec) and "not a diagnosis" in r["note"]


def test_premium_start_complete_and_limits(premium_client):
    assert premium_client.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 24}).status_code == 402
    p = premium_client.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 8, "intensity": "light"}).json()
    assert p["length_weeks"] == 8 and p["completed_activities"] == 0
    today = premium_client.get("/api/programmes/current/today").json()
    assert today["week"] == 1 and today["day"] == 1
    r = premium_client.post(f"/api/programmes/{p['id']}/complete", json={"week": 1, "day": 1, "activity_index": 0,
                                                                         "reflection": "noticed worry before meetings"})
    assert r.status_code == 200
    assert premium_client.get("/api/programmes/current/today").json()["day"] == 2
    assert premium_client.post(f"/api/programmes/{p['id']}/complete", json={"week": 5, "day": 1, "activity_index": 0}).status_code == 409
    assert premium_client.post("/api/programmes", json={"focus": "low_mood", "length_weeks": 4}).status_code == 409
    adj = premium_client.post(f"/api/programmes/{p['id']}/adjust", json={"action": "change_intensity", "intensity": "standard"}).json()
    assert adj["intensity"] == "standard"


def test_recent_crisis_requires_acknowledgement(premium_client):
    cid = premium_client.post("/api/companion/conversations").json()["id"]
    premium_client.post(f"/api/companion/conversations/{cid}/messages", json={"content": "I want to die"})
    r = premium_client.get("/api/programmes/recommendations").json()
    assert r["recent_safety_concern"] and r["professional_support"]
    assert premium_client.post("/api/programmes", json={"focus": "low_mood", "length_weeks": 4}).status_code == 409
    assert premium_client.post("/api/programmes", json={"focus": "low_mood", "length_weeks": 4,
                                                       "acknowledged_professional_support": True}).status_code == 201


def test_elite_gets_24_weeks(client):
    from tests.conftest import register

    register(client)
    upgrade(client, "elite", "year")
    assert client.post("/api/programmes", json={"focus": "self_esteem", "length_weeks": 24}).status_code == 201
