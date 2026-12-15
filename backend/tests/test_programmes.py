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
    assert {o["focus"] for o in rec} == {"finding_calm", "finding_yourself"}  # from onboarding goals (anxiety, self_esteem)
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


# EUNOIA 2.4: Program tab, session player, Home card ----------------------

def test_library_explains_each_programme(user_client):
    opts = user_client.get("/api/programmes/recommendations").json()["options"]
    for o in opts:
        assert o["for_whom"] and o["expect"] and o["kind"] and o["weekly_themes"]
    assert {o["focus"] for o in opts} == {"finding_yourself", "finding_calm", "finding_way_back", "understanding_past",
                                          "letting_go", "better_connections"}   # 4.0: only the six pathways are offered
    trauma = next(o for o in opts if o["focus"] == "understanding_past")
    assert "professional" in trauma["kind"] and "not trauma therapy" in trauma["kind"]


def test_home_card_without_programme(user_client):
    assert user_client.get("/api/today").json()["programme"] == {"state": "none"}
    assert user_client.get("/api/programmes/current/journey").json() is None


def test_session_flow_pause_resume_complete(premium_client):
    c = premium_client
    p = c.post("/api/programmes", json={"focus": "self_esteem", "length_weeks": 8, "intensity": "light"}).json()
    j = c.get("/api/programmes/current/journey").json()
    assert j["completed_sessions"] == 0 and j["total_sessions"] == 24 and j["percent"] == 0
    n = j["next_session"]
    assert (n["week"], n["day"], n["status"]) == (1, 1, "available")
    assert j["weeks"][0]["state"] == "current" and j["weeks"][3]["sessions"][0]["status"] == "locked"
    home = c.get("/api/today").json()["programme"]
    assert home["state"] == "next" and home["session"]["title"] == n["title"]

    s = c.get(f"/api/programmes/{p['id']}/sessions/1/1").json()
    kinds = [x["type"] for x in s["steps"]]
    assert kinds[0] == "intro" and kinds[-2:] == ["reflection", "complete"] and "self-guided" in s["steps"][0]["note"]
    assert s["progress"]["step"] == 0

    # Pause part-way, come back later: the step and answers are still there.
    assert c.put(f"/api/programmes/{p['id']}/sessions/1/1/progress", json={"step": 2, "answers": {"q0": "a thought"}}).status_code == 200
    again = c.get(f"/api/programmes/{p['id']}/sessions/1/1").json()["progress"]
    assert again["step"] == 2 and again["answers"] == {"q0": "a thought"}
    assert c.get("/api/programmes/current/journey").json()["next_session"]["status"] == "in_progress"

    r = c.post(f"/api/programmes/{p['id']}/sessions/1/1/complete", json={"answers": {"q0": "a thought", "feel": 7}}).json()
    assert r["ok"] and r["journey"]["completed_sessions"] == 1 and r["journey"]["done_today"]
    assert (r["journey"]["next_session"]["week"], r["journey"]["next_session"]["day"]) == (1, 2)
    assert c.get("/api/programmes/current").json()["weeks"][0]["days"][0]["activities"][0]["completed"]
    assert c.get("/api/today").json()["programme"]["state"] == "done_today"
    # Completing again is harmless, and a finished session can be revisited.
    assert c.post(f"/api/programmes/{p['id']}/sessions/1/1/complete", json={}).json()["journey"]["completed_sessions"] == 1
    assert c.get(f"/api/programmes/{p['id']}/sessions/1/1").json()["completed"] is True


def test_sessions_are_private_and_respect_locks(premium_client):
    from tests.conftest import make_client, register
    p = premium_client.post("/api/programmes", json={"focus": "anxiety", "length_weeks": 8, "intensity": "light"}).json()
    assert premium_client.post(f"/api/programmes/{p['id']}/sessions/5/1/complete", json={}).status_code == 409
    assert premium_client.put(f"/api/programmes/{p['id']}/sessions/9/1/progress", json={"step": 1}).status_code == 404
    premium_client.post(f"/api/programmes/{p['id']}/adjust", json={"action": "pause"})
    assert premium_client.post(f"/api/programmes/{p['id']}/sessions/1/1/complete", json={}).status_code == 409
    assert premium_client.get("/api/today").json()["programme"]["state"] == "paused"
    other = make_client()
    register(other, email="someone-else@example.com")
    assert other.get(f"/api/programmes/{p['id']}/sessions/1/1").status_code == 404
    assert other.put(f"/api/programmes/{p['id']}/sessions/1/1/progress", json={"step": 1}).status_code == 404


def test_journal_favourites_and_calendar(user_client):
    e = user_client.post("/api/journal", json={"body": "A quiet morning."}).json()["entry"]
    assert e["favourite"] is False
    assert user_client.patch(f"/api/journal/{e['id']}/favourite", json={"favourite": True}).json()["favourite"]
    assert [x["id"] for x in user_client.get("/api/journal?favourite=true").json()] == [e["id"]]
    day = e["created_at"][:10]
    cal = user_client.get(f"/api/journal/calendar?month={day[:7]}").json()
    assert cal["days"] == {day: 1}
    assert len(user_client.get(f"/api/journal?day={day}").json()) == 1
